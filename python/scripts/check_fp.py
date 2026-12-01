#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.15"
# ///
"""check_fp.py - stdlib-only AST linter for functional, deterministic Python.

Usage:
    check_fp.py [--ignore RULES] [--select RULES] [--exclude GLOB ...] PATH ...
    check_fp.py --list-rules

Exit codes: 0 clean, 1 violations found, 2 usage or parse error.

Suppress one line:   x = time.time()  # fp: allow[DT002] reason why
Mark a shell module: a "# fp: shell" comment on its own line within the first 10
                     lines, or list it in [tool.fp].shell in pyproject.toml
                     (exempts DT002, DT003, DT009, FP009).
Mark a shell function (scripts, where core and shell share a file): a trailing
                     "# fp: shell" comment on its def line. main() and the
                     `if __name__ == "__main__":` block are shell automatically.

Config (pyproject.toml, found by walking up from each file):
    [tool.fp]
    shell = ["**/shell/**", "**/__main__.py"]   # globs, relative to pyproject dir
    exclude = ["tests/**"]
    ignore = ["FP007"]
    allowed-bases = ["FrozenModel"]          # extra FP007-allowed (and frozen) bases
"""
from __future__ import annotations

import argparse
import ast
import fnmatch
import io
import re
import sys
import tokenize
import tomllib
from dataclasses import dataclass
from pathlib import Path
from collections.abc import Iterable, Iterator, Sequence

RULES: dict[str, str] = {
    "FP000": "suppression comment without a reason",
    "FP001": "global/nonlocal statement; pass state explicitly",
    "FP002": "mutable default argument; use None or an immutable value",
    "FP003": "mutation of function argument; copy it locally first",
    "FP004": "attribute mutation outside __init__/__post_init__; use dataclasses.replace",
    "FP005": "mutable module/class-level state; use tuple/frozenset/MappingProxyType",
    "FP006": "record type not frozen (@dataclass(frozen=True) / pydantic ConfigDict(frozen=True))",
    "FP007": "class inheritance; use composition or a tagged union",
    "FP008": "mutable field type in a class; use tuple/frozenset/Mapping",
    "FP009": "I/O in the core; do it in the shell (main, a shell module, or a def marked "
             "'# fp: shell') and pass the data in",
    "DT001": "unseeded or global randomness; pass a seeded random.Random",
    "DT002": "wall-clock read; pass `now` in from the shell",
    "DT003": "nondeterministic id/entropy source; derive ids or pass them in",
    "DT004": "filesystem listing not wrapped in sorted()",
    "DT005": "iteration over a set without sorted()",
    "DT006": "hash()/id() is not stable across runs; use hashlib/zlib",
    "DT007": "completion-order concurrency; use map() to keep input order",
    "DT009": "environment access; read it in the shell and pass a Config",
}
SHELL_EXEMPT = frozenset({"DT002", "DT003", "DT009", "FP009"})

MUTATORS = frozenset({
    "append", "extend", "insert", "remove", "pop", "clear", "sort", "reverse",
    "update", "setdefault", "popitem", "add", "discard",
    "difference_update", "intersection_update", "symmetric_difference_update",
    "appendleft", "extendleft", "popleft", "rotate",
    "__setitem__", "__delitem__", "__setattr__",
})
MUTABLE_FACTORIES = frozenset({
    "list", "dict", "set", "bytearray", "defaultdict", "OrderedDict", "Counter",
    "deque", "collections.defaultdict", "collections.OrderedDict",
    "collections.Counter", "collections.deque",
})
INIT_METHODS = frozenset({"__init__", "__post_init__", "__new__", "__set_name__",
                          "__setstate__", "__init_subclass__"})
ALLOWED_BASES = frozenset({
    "object", "Exception", "BaseException", "Warning", "Protocol", "NamedTuple",
    "TypedDict", "Generic", "Enum", "IntEnum", "StrEnum", "Flag", "IntFlag",
    "str", "int", "float", "bytes",  # value mixins, e.g. class Color(str, Enum)
})
ORDER_FREE_CONSUMERS = frozenset({"sorted", "min", "max", "any", "all", "len",
                                  "set", "frozenset"})
MUTABLE_ANNOTATION = re.compile(
    r"^(typing\.|collections\.abc\.|collections\.)?"
    r"(list|dict|set|bytearray|List|Dict|Set|DefaultDict|defaultdict|deque|Deque|"
    r"Counter|OrderedDict|MutableMapping|MutableSequence|MutableSet)\b"
)
EXEMPT_CLASS_ATTRS = frozenset({"__slots__", "__match_args__", "__all__", "model_config"})
MODEL_BASES = frozenset({"BaseModel", "RootModel"})
SETTINGS_BASES = frozenset({"BaseSettings"})
DATACLASS_DECORATORS = frozenset({"dataclasses.dataclass", "dataclass",
                                  "pydantic.dataclasses.dataclass"})
CONFIG_FACTORIES = frozenset({"pydantic.ConfigDict", "ConfigDict", "dict",
                              "pydantic_settings.SettingsConfigDict", "SettingsConfigDict"})
SET_ANNOTATION = re.compile(
    r"^(typing\.|collections\.abc\.|abc\.)?"
    r"(set|frozenset|Set|FrozenSet|AbstractSet|MutableSet)\b"
)

RANDOM_SEEDED_CTORS = frozenset({"random.Random"})
NUMPY_SEEDED_CTORS = frozenset({
    "numpy.random.default_rng", "numpy.random.Generator", "numpy.random.PCG64",
    "numpy.random.PCG64DXSM", "numpy.random.Philox", "numpy.random.SFC64",
    "numpy.random.MT19937", "numpy.random.SeedSequence",
})
CLOCK_CALLS = frozenset({
    "time.time", "time.time_ns", "time.monotonic", "time.monotonic_ns",
    "time.perf_counter", "time.perf_counter_ns", "time.process_time",
    "time.localtime", "time.gmtime", "time.ctime", "time.asctime", "time.strftime",
    "datetime.datetime.now", "datetime.datetime.utcnow", "datetime.datetime.today",
    "datetime.date.today",
})
ENTROPY_CALLS = frozenset({"uuid.uuid1", "uuid.uuid4", "os.urandom", "os.getrandom",
                           "random.SystemRandom"})
LISTING_CALLS = frozenset({"os.listdir", "os.scandir", "glob.glob", "glob.iglob"})
LISTING_METHODS = frozenset({"iterdir", "glob", "rglob"})
UNORDERED_CALLS = frozenset({"as_completed", "imap_unordered"})
ENV_NAMES = frozenset({"os.environ", "os.environb", "os.getenv", "os.getenvb",
                       "os.putenv", "os.unsetenv"})

IO_CALLS = frozenset({
    "open", "print", "input", "io.open",
    "os.listdir", "os.scandir", "os.walk", "os.remove", "os.unlink", "os.mkdir",
    "os.makedirs", "os.rename", "os.replace", "os.stat", "os.system", "os.popen",
    "os.path.exists", "os.path.isfile", "os.path.isdir", "os.path.getsize",
    "os.path.getmtime", "glob.glob", "glob.iglob",
    "json.load", "json.dump", "pickle.load", "pickle.dump", "tomllib.load",
    # csv.reader/writer are not listed: they only wrap a file-like object, and csv has no
    # string API, so pure code uses them over io.StringIO. The open() that feeds them is
    # what does I/O, and it is flagged on its own.
    "sqlite3.connect", "socket.socket", "socket.create_connection",
})
IO_PREFIXES = ("sys.stdout.", "sys.stderr.", "sys.stdin.", "subprocess.", "shutil.",
               "urllib.request.", "requests.", "httpx.", "aiohttp.")
IO_METHODS = frozenset({
    "read_text", "write_text", "read_bytes", "write_bytes", "open", "iterdir", "rglob",
    "mkdir", "rmdir", "unlink", "touch", "exists", "is_file", "is_dir", "stat",
})

ALLOW_RE = re.compile(r"#\s*fp:\s*allow\[([A-Z0-9_,\s]+)\]\s*(.*)$")
SHELL_RE = re.compile(r"#\s*fp:\s*shell\b")


@dataclass(frozen=True, slots=True, order=True)
class Violation:
    path: str
    line: int
    col: int
    rule: str
    message: str

    def format(self) -> str:
        return f"{self.path}:{self.line}:{self.col}: {self.rule} {self.message}"


@dataclass(frozen=True, slots=True)
class Directives:
    is_shell: bool
    allows: dict[int, frozenset[str]]  # line -> rules
    bad_allows: tuple[int, ...]  # lines with allow but no reason
    shell_fn_lines: frozenset[int] = frozenset()  # lines with a trailing "# fp: shell"


def parse_directives(source: str) -> Directives:
    allows: dict[int, frozenset[str]] = {}
    bad: list[int] = []
    shell_fn_lines: set[int] = set()
    is_shell = False
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(source).readline))
    except (tokenize.TokenError, IndentationError, SyntaxError):
        tokens = []
    for tok in tokens:
        if tok.type != tokenize.COMMENT:
            continue
        line = tok.start[0]
        if SHELL_RE.search(tok.string):
            standalone = tok.line[: tok.start[1]].strip() == ""
            if standalone and line <= 10:
                is_shell = True
            elif not standalone:
                shell_fn_lines.add(line)
        m = ALLOW_RE.search(tok.string)
        if m:
            rules = frozenset(r.strip() for r in m.group(1).split(",") if r.strip())
            allows[line] = rules
            if not m.group(2).strip():
                bad.append(line)
    return Directives(is_shell, allows, tuple(bad), frozenset(shell_fn_lines))


@dataclass(frozen=True, slots=True)
class Config:
    root: Path | None = None
    shell: tuple[str, ...] = ()
    exclude: tuple[str, ...] = ()
    ignore: frozenset[str] = frozenset()
    allowed_bases: frozenset[str] = frozenset()

    def rel(self, path: Path) -> str:
        p = path.resolve()
        if self.root is not None and p.is_relative_to(self.root):
            return p.relative_to(self.root).as_posix()
        return p.as_posix()

    def matches(self, path: Path, patterns: Sequence[str]) -> bool:
        """Glob match on the path relative to the pyproject dir. `**/` may match
        nothing, so '**/shell/**' matches both 'shell/x.py' and 'src/a/shell/x.py'."""
        rel = self.rel(path)
        for pat in patterns:
            variants = {pat, pat.replace("**/", "", 1)} if pat.startswith("**/") else {pat}
            if any(fnmatch.fnmatch(rel, v.replace("**", "*")) for v in variants):
                return True
        return False


_CONFIG_CACHE: dict[Path, Config] = {}


def load_config(path: Path) -> Config:
    """Config from the nearest pyproject.toml above path ([tool.fp])."""
    start = path.resolve()
    start = start if start.is_dir() else start.parent
    for d in (start, *start.parents):
        if d in _CONFIG_CACHE:
            return _CONFIG_CACHE[d]
        pp = d / "pyproject.toml"
        if pp.is_file():
            try:
                data = tomllib.loads(pp.read_text(encoding="utf-8"))
            except (tomllib.TOMLDecodeError, UnicodeDecodeError):
                data = {}
            t = data.get("tool", {}).get("fp", {})
            cfg = Config(
                root=d,
                shell=tuple(t.get("shell", ())),
                exclude=tuple(t.get("exclude", ())),
                ignore=frozenset(r.upper() for r in t.get("ignore", ())),
                allowed_bases=frozenset(t.get("allowed-bases", ())),
            )
            _CONFIG_CACHE[d] = cfg
            return cfg
    return Config()


# --------------------------------------------------------------------- helpers

def dotted(node: ast.AST) -> str | None:
    """Return 'a.b.c' for Name/Attribute chains, else None."""
    parts: list[str] = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
        return ".".join(reversed(parts))
    return None


def root_name(node: ast.AST) -> str | None:
    """Root Name of an Attribute/Subscript chain: a.b[0].c -> 'a'."""
    while isinstance(node, (ast.Attribute, ast.Subscript, ast.Starred)):
        node = node.value
    return node.id if isinstance(node, ast.Name) else None


def walk_local(node: ast.AST) -> Iterator[ast.AST]:
    """Walk a function body without descending into nested defs/classes/lambdas."""
    stack = list(ast.iter_child_nodes(node))
    while stack:
        n = stack.pop()
        yield n
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            continue
        stack.extend(ast.iter_child_nodes(n))


def assigned_names(target: ast.AST) -> Iterator[str]:
    if isinstance(target, ast.Name):
        yield target.id
    elif isinstance(target, (ast.Tuple, ast.List)):
        for elt in target.elts:
            yield from assigned_names(elt)
    elif isinstance(target, ast.Starred):
        yield from assigned_names(target.value)


@dataclass(slots=True)
class Scope:
    func: str | None  # function name, None for module/class body
    in_class: bool
    params: set[str]
    set_names: set[str]


# --------------------------------------------------------------------- checker

class Checker(ast.NodeVisitor):
    def __init__(self, path: str, directives: Directives,
                 allowed_bases: frozenset[str] = frozenset()) -> None:
        self.path = path
        self.d = directives
        self.allowed_bases = allowed_bases
        self.local_models: dict[str, bool] = {}  # class name -> frozen
        self.violations: list[Violation] = []
        self.aliases: dict[str, str] = {}
        self.parents: dict[ast.AST, ast.AST] = {}
        self.scopes: list[Scope] = [Scope(None, False, set(), set())]
        self.shell_depth = 0  # > 0 inside main(), a '# fp: shell' def, or the __main__ block

    # -- reporting
    def report(self, node: ast.AST, rule: str, detail: str = "") -> None:
        if (self.d.is_shell or self.shell_depth > 0) and rule in SHELL_EXEMPT:
            return
        line = getattr(node, "lineno", 1)
        # a suppression anywhere on the enclosing simple statement counts, so
        # comments survive ruff format re-wrapping the line
        stmt = node
        while stmt in self.parents and not isinstance(stmt, ast.stmt):
            stmt = self.parents[stmt]
        first = getattr(stmt, "lineno", line)
        last = getattr(stmt, "end_lineno", line) or line
        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.If,
                             ast.For, ast.AsyncFor, ast.While, ast.With, ast.AsyncWith, ast.Try)):
            first, last = line, getattr(node, "end_lineno", line) or line
        for ln in range(first, last + 1):
            if rule in self.d.allows.get(ln, frozenset()):
                return
        msg = RULES[rule] + (f" ({detail})" if detail else "")
        self.violations.append(
            Violation(self.path, line, getattr(node, "col_offset", 0) + 1, rule, msg))

    # -- name resolution
    def qualify(self, node: ast.AST) -> str | None:
        name = dotted(node)
        if name is None:
            return None
        head, _, rest = name.partition(".")
        base = self.aliases.get(head, head)
        return f"{base}.{rest}" if rest else base

    @property
    def scope(self) -> Scope:
        return self.scopes[-1]

    def run(self, tree: ast.Module) -> list[Violation]:
        for parent in ast.walk(tree):
            for child in ast.iter_child_nodes(parent):
                self.parents[child] = parent
        self.collect_imports(tree)
        self.visit(tree)
        for line in self.d.bad_allows:
            self.violations.append(Violation(self.path, line, 1, "FP000", RULES["FP000"]))
        return sorted(self.violations)

    def collect_imports(self, tree: ast.Module) -> None:
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for a in node.names:
                    if a.asname:
                        self.aliases[a.asname] = a.name
                    else:
                        head = a.name.split(".")[0]
                        self.aliases.setdefault(head, head)
            elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                for a in node.names:
                    if a.name != "*":
                        self.aliases[a.asname or a.name] = f"{node.module}.{a.name}"

    # -- set detection
    def is_set_annotation(self, ann: ast.AST | None) -> bool:
        if ann is None:
            return False
        text = ast.unparse(ann).strip("'\"")
        return bool(SET_ANNOTATION.match(text))

    def is_set_expr(self, node: ast.AST) -> bool:
        if isinstance(node, (ast.Set, ast.SetComp)):
            return True
        if isinstance(node, ast.Call):
            q = self.qualify(node.func)
            if q in ("set", "frozenset"):
                return True
            if isinstance(node.func, ast.Attribute) and node.func.attr in (
                    "union", "intersection", "difference", "symmetric_difference"):
                return self.is_set_expr(node.func.value)
            return False
        if isinstance(node, ast.Name):
            return any(node.id in s.set_names for s in reversed(self.scopes))
        if isinstance(node, ast.BinOp) and isinstance(
                node.op, (ast.BitOr, ast.BitAnd, ast.Sub, ast.BitXor)):
            return self.is_set_expr(node.left) or self.is_set_expr(node.right)
        return False

    def is_consumed_by(self, node: ast.AST, consumers: frozenset[str]) -> bool:
        """True if node is the first arg of e.g. sorted(), directly or as the
        iterable of a comprehension that is: sorted(f for f in os.listdir(d))."""
        parent = self.parents.get(node)
        if isinstance(parent, ast.comprehension) and parent.iter is node:
            comp = self.parents.get(parent)
            if isinstance(comp, (ast.GeneratorExp, ast.ListComp)) and comp.generators[0] is parent:
                return self.is_consumed_by(comp, consumers)
            return isinstance(comp, ast.SetComp) and consumers is ORDER_FREE_CONSUMERS
        return (isinstance(parent, ast.Call) and self.qualify(parent.func) in consumers
                and bool(parent.args) and parent.args[0] is node)

    def check_set_iter(self, it: ast.AST) -> None:
        if self.is_set_expr(it) and not self.is_consumed_by(it, ORDER_FREE_CONSUMERS):
            self.report(it, "DT005")

    # -- visitors: scopes
    def visit_FunctionDef(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        for d in node.args.defaults + [d for d in node.args.kw_defaults if d is not None]:
            if self.is_mutable_value(d):
                self.report(d, "FP002")
        all_args = node.args.posonlyargs + node.args.args + node.args.kwonlyargs
        if node.args.vararg:
            all_args.append(node.args.vararg)
        if node.args.kwarg:
            all_args.append(node.args.kwarg)
        params = {a.arg for a in all_args} - {"self", "cls"}
        set_names = {a.arg for a in all_args if self.is_set_annotation(a.annotation)}
        # a parameter rebound locally (items = list(items)) is a local copy
        for n in walk_local(node):
            if isinstance(n, ast.Assign):
                for t in n.targets:
                    params -= set(assigned_names(t))
            elif isinstance(n, (ast.AnnAssign, ast.AugAssign)) and isinstance(n.target, ast.Name):
                if not isinstance(n, ast.AugAssign):
                    params.discard(n.target.id)
            elif isinstance(n, (ast.For, ast.AsyncFor, ast.With, ast.AsyncWith)):
                targets = [n.target] if isinstance(n, (ast.For, ast.AsyncFor)) else [
                    i.optional_vars for i in n.items if i.optional_vars is not None]
                for t in targets:
                    params -= set(assigned_names(t))
        in_class = isinstance(self.parents.get(node), ast.ClassDef)
        header = range(min([node.lineno] + [d.lineno for d in node.decorator_list]),
                       node.body[0].lineno)
        is_shell_fn = (node.name == "main" and not in_class) or any(
            ln in self.d.shell_fn_lines for ln in header)
        self.shell_depth += is_shell_fn
        self.scopes.append(Scope(node.name, in_class, params, set_names))
        self.generic_visit(node)
        self.scopes.pop()
        self.shell_depth -= is_shell_fn

    def visit_If(self, node: ast.If) -> None:
        t = node.test
        is_main_block = (
            isinstance(t, ast.Compare) and isinstance(t.left, ast.Name)
            and t.left.id == "__name__" and len(t.comparators) == 1
            and isinstance(t.comparators[0], ast.Constant)
            and t.comparators[0].value == "__main__")
        self.shell_depth += is_main_block
        self.generic_visit(node)
        self.shell_depth -= is_main_block

    visit_AsyncFunctionDef = visit_FunctionDef  # type: ignore[assignment]

    def visit_Lambda(self, node: ast.Lambda) -> None:
        for d in node.args.defaults:
            if self.is_mutable_value(d):
                self.report(d, "FP002")
        self.generic_visit(node)

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        is_exception = any((dotted(b) or "").split(".")[-1].endswith(("Error", "Exception", "Warning"))
                           or (dotted(b) or "").split(".")[-1] in ("Exception", "BaseException")
                           for b in node.bases)
        for stmt in node.body:
            if isinstance(stmt, ast.AnnAssign) and MUTABLE_ANNOTATION.match(
                    ast.unparse(stmt.annotation).strip("'\"")):
                self.report(stmt, "FP008", ast.unparse(stmt.target))
            value = getattr(stmt, "value", None)
            if isinstance(value, ast.Call) and self.qualify(value.func) in (
                    "dataclasses.field", "field"):
                for k in value.keywords:
                    if k.arg == "default_factory" and self.qualify(k.value) in MUTABLE_FACTORIES:
                        self.report(stmt, "FP005", f"default_factory={ast.unparse(k.value)}")
        base_shorts = []
        for base in node.bases:
            name = dotted(base.value if isinstance(base, ast.Subscript) else base)
            short = (name or "").split(".")[-1]
            base_shorts.append(short)
            if not (short in ALLOWED_BASES or short in MODEL_BASES or short in SETTINGS_BASES
                    or short in self.local_models or short in self.allowed_bases
                    or short.endswith(("Error", "Exception", "Warning"))):
                self.report(base, "FP007", f"base {name or ast.unparse(base)}")
        is_settings = any(b in SETTINGS_BASES for b in base_shorts)
        is_model = is_settings or any(
            b in MODEL_BASES or b in self.local_models for b in base_shorts)
        if is_model:
            frozen = (self.has_frozen_config(node)
                      or any(self.local_models.get(b, False) for b in base_shorts)
                      or any(b in self.allowed_bases for b in base_shorts))
            self.local_models[node.name] = frozen
            if not frozen:
                self.report(node, "FP006", f"pydantic model {node.name}")
            if is_settings and not self.d.is_shell:
                self.report(node, "DT009", f"BaseSettings {node.name} belongs in a shell module")
        for dec in node.decorator_list:
            target = dec.func if isinstance(dec, ast.Call) else dec
            if self.qualify(target) in DATACLASS_DECORATORS:
                frozen = isinstance(dec, ast.Call) and any(
                    k.arg == "frozen" and isinstance(k.value, ast.Constant) and k.value.value is True
                    for k in dec.keywords)
                if not frozen and not is_exception:
                    self.report(dec, "FP006")
        for stmt in node.body:
            self.check_state_assign(stmt, where="class")
        self.scopes.append(Scope(None, True, set(), set()))
        self.generic_visit(node)
        self.scopes.pop()

    def has_frozen_config(self, node: ast.ClassDef) -> bool:
        def frozen_kw(keywords: list[ast.keyword]) -> bool:
            return any(k.arg == "frozen" and isinstance(k.value, ast.Constant)
                       and k.value.value is True for k in keywords)
        if frozen_kw(node.keywords):
            return True
        for stmt in node.body:
            value = stmt.value if isinstance(stmt, (ast.Assign, ast.AnnAssign)) else None
            names = ([n for t in stmt.targets for n in assigned_names(t)]
                     if isinstance(stmt, ast.Assign)
                     else list(assigned_names(stmt.target)) if isinstance(stmt, ast.AnnAssign)
                     else [])
            if "model_config" not in names or value is None:
                continue
            if isinstance(value, ast.Call) and self.qualify(value.func) in CONFIG_FACTORIES:
                return frozen_kw(value.keywords)
            if isinstance(value, ast.Dict):
                return any(isinstance(k, ast.Constant) and k.value == "frozen"
                           and isinstance(v, ast.Constant) and v.value is True
                           for k, v in zip(value.keys, value.values, strict=True))
        return False

    def visit_Module(self, node: ast.Module) -> None:
        for stmt in node.body:
            self.check_state_assign(stmt, where="module")
        self.generic_visit(node)

    # -- module/class state
    def is_mutable_value(self, node: ast.AST) -> bool:
        if isinstance(node, (ast.List, ast.Dict, ast.Set, ast.ListComp, ast.DictComp, ast.SetComp)):
            return True
        if isinstance(node, ast.Call):
            return self.qualify(node.func) in MUTABLE_FACTORIES
        return False

    def check_state_assign(self, stmt: ast.stmt, where: str) -> None:
        if isinstance(stmt, ast.Assign):
            names = [n for t in stmt.targets for n in assigned_names(t)]
            value = stmt.value
        elif isinstance(stmt, ast.AnnAssign) and stmt.value is not None:
            names = list(assigned_names(stmt.target))
            value = stmt.value
            if self.is_set_annotation(stmt.annotation):
                self.scope.set_names.update(names)
        else:
            return
        if self.is_set_expr(value):
            self.scope.set_names.update(names)
        if names and all(n in EXEMPT_CLASS_ATTRS for n in names):
            return
        if self.is_mutable_value(value):
            self.report(stmt, "FP005", f"{where}-level {', '.join(names)}")

    # -- statements
    def visit_Global(self, node: ast.Global) -> None:
        self.report(node, "FP001")

    def visit_Nonlocal(self, node: ast.Nonlocal) -> None:
        self.report(node, "FP001")

    def check_target(self, target: ast.AST, node: ast.AST) -> None:
        if isinstance(target, (ast.Tuple, ast.List)):
            for elt in target.elts:
                self.check_target(elt, node)
            return
        if isinstance(target, ast.Starred):
            target = target.value
        if not isinstance(target, (ast.Attribute, ast.Subscript)):
            return
        root = root_name(target)
        sc = self.scope
        if root in ("self", "cls") and sc.func is not None:
            if sc.func not in INIT_METHODS:
                self.report(node, "FP004", ast.unparse(target))
        elif root is not None and root in sc.params:
            self.report(node, "FP003", ast.unparse(target))

    def visit_Assign(self, node: ast.Assign) -> None:
        for t in node.targets:
            self.check_target(t, node)
            if self.scope.func is not None and self.is_set_expr(node.value):
                self.scope.set_names.update(assigned_names(t))
        self.generic_visit(node)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
        if node.value is not None:
            self.check_target(node.target, node)
        if self.scope.func is not None and isinstance(node.target, ast.Name) and (
                self.is_set_annotation(node.annotation)
                or (node.value is not None and self.is_set_expr(node.value))):
            self.scope.set_names.add(node.target.id)
        self.generic_visit(node)

    def visit_AugAssign(self, node: ast.AugAssign) -> None:
        self.check_target(node.target, node)
        self.generic_visit(node)

    def visit_Delete(self, node: ast.Delete) -> None:
        for t in node.targets:
            self.check_target(t, node)
        self.generic_visit(node)

    def visit_For(self, node: ast.For | ast.AsyncFor) -> None:
        self.check_set_iter(node.iter)
        self.generic_visit(node)

    visit_AsyncFor = visit_For  # type: ignore[assignment]

    def visit_comprehension(self, node: ast.comprehension) -> None:
        self.check_set_iter(node.iter)
        self.generic_visit(node)

    def visit_Attribute(self, node: ast.Attribute) -> None:
        q = self.qualify(node)
        if q in ENV_NAMES:
            self.report(node, "DT009", q)
        self.generic_visit(node)

    def visit_Name(self, node: ast.Name) -> None:
        q = self.aliases.get(node.id)
        if q in ENV_NAMES and isinstance(node.ctx, ast.Load):
            self.report(node, "DT009", q)

    # -- calls
    def visit_Call(self, node: ast.Call) -> None:
        q = self.qualify(node.func) or ""
        func = node.func
        has_args = bool(node.args or node.keywords)

        # FP003 / FP004: mutator methods
        if isinstance(func, ast.Attribute) and func.attr in MUTATORS:
            root = root_name(func.value)
            sc = self.scope
            if root in ("self", "cls") and sc.func is not None and sc.func not in INIT_METHODS \
                    and isinstance(func.value, (ast.Attribute, ast.Subscript)):
                self.report(node, "FP004", ast.unparse(func))
            elif root is not None and root in sc.params:
                self.report(node, "FP003", ast.unparse(func))
        if q in ("object.__setattr__", "setattr") and node.args and self.scope.func is not None \
                and self.scope.func not in INIT_METHODS:
            r = root_name(node.args[0])
            if r in ("self", "cls") or r in self.scope.params:
                self.report(node, "FP004", q)

        # DT001 randomness
        if q.startswith("random.") and q not in ENTROPY_CALLS:
            if q not in RANDOM_SEEDED_CTORS or not has_args:
                self.report(node, "DT001", q)
        elif q.startswith("numpy.random."):
            if q not in NUMPY_SEEDED_CTORS or not has_args:
                self.report(node, "DT001", q)

        # DT002 / DT003
        if q in CLOCK_CALLS:
            if not (q in ("time.localtime", "time.gmtime", "time.ctime") and has_args) \
                    and not (q == "time.strftime" and len(node.args) >= 2):
                self.report(node, "DT002", q)
        if q in ENTROPY_CALLS or q.startswith("secrets."):
            self.report(node, "DT003", q)

        # default_factory=datetime.now / uuid4 (pydantic Field, dataclasses.field)
        for k in node.keywords:
            if k.arg == "default_factory":
                fq = self.qualify(k.value) or ""
                if fq in CLOCK_CALLS:
                    self.report(k.value, "DT002", f"default_factory={fq}")
                elif fq in ENTROPY_CALLS:
                    self.report(k.value, "DT003", f"default_factory={fq}")

        # DT004 listings
        is_listing = q in LISTING_CALLS or (
            isinstance(func, ast.Attribute) and func.attr in LISTING_METHODS
            and not q.startswith(("glob.", "fnmatch.", "re.")))
        if is_listing and not self.is_consumed_by(node, frozenset({"sorted"})):
            name = q or (func.attr if isinstance(func, ast.Attribute) else "")
            self.report(node, "DT004", name)

        # DT005: materializing a set into an ordered container
        if q in ("list", "tuple", "enumerate", "iter", "next", "zip", "map", "filter") and node.args:
            for a in node.args:
                self.check_set_iter(a)
        if isinstance(func, ast.Attribute) and func.attr in ("join", "extend", "writelines") and node.args:
            self.check_set_iter(node.args[0])

        # FP009 I/O outside the shell
        if q in IO_CALLS or q.startswith(IO_PREFIXES):
            self.report(node, "FP009", q)
        elif isinstance(func, ast.Attribute) and func.attr in IO_METHODS and not q.startswith(
                ("os.path.", "glob.", "fnmatch.", "re.", "zipfile.", "tarfile.")):
            self.report(node, "FP009", f".{func.attr}()")

        # DT006
        if q in ("hash", "id") and len(node.args) == 1 and self.scope.func != "__hash__":
            self.report(node, "DT006", q)

        # DT007
        short = q.split(".")[-1] if q else (func.attr if isinstance(func, ast.Attribute) else "")
        if short in UNORDERED_CALLS:
            self.report(node, "DT007", short)

        self.generic_visit(node)


# --------------------------------------------------------------------- driver

def check_source(source: str, path: str = "<string>", config: Config | None = None,
                 ) -> list[Violation]:
    cfg = config or Config()
    d = parse_directives(source)
    if not d.is_shell and cfg.shell and path != "<string>" and cfg.matches(Path(path), cfg.shell):
        d = Directives(True, d.allows, d.bad_allows, d.shell_fn_lines)
    tree = ast.parse(source, filename=path)
    found = Checker(path, d, cfg.allowed_bases).run(tree)
    return [v for v in found if v.rule not in cfg.ignore]


def check_file(path: Path) -> list[Violation] | None:
    """Check one file using its pyproject config. None if the file is excluded."""
    cfg = load_config(path)
    if cfg.exclude and cfg.matches(path, cfg.exclude):
        return None
    return check_source(path.read_text(encoding="utf-8"), path.as_posix(), cfg)


SKIP_DIRS = frozenset({".git", ".hg", ".venv", "venv", "env", "__pycache__", "build",
                       "dist", "node_modules", ".mypy_cache", ".pytest_cache", ".tox"})


def iter_files(paths: Iterable[str], excludes: Sequence[str]) -> Iterator[Path]:
    for raw in paths:
        p = Path(raw)
        candidates = [p] if p.is_file() else sorted(
            f for f in p.rglob("*.py") if not SKIP_DIRS.intersection(f.parts))
        for f in candidates:
            posix = f.as_posix()
            if not any(fnmatch.fnmatch(posix, pat) for pat in excludes):
                yield f


def parse_rules(text: str | None) -> frozenset[str]:
    return frozenset(r.strip().upper() for r in (text or "").split(",") if r.strip())


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="*")
    ap.add_argument("--ignore", help="comma-separated rules to skip")
    ap.add_argument("--select", help="comma-separated rules to run (default: all)")
    ap.add_argument("--exclude", action="append", default=[], help="glob on posix path; repeatable")
    ap.add_argument("--list-rules", action="store_true")
    args = ap.parse_args(argv)

    if args.list_rules:
        for code, msg in sorted(RULES.items()):
            print(f"{code}  {msg}")
        return 0
    if not args.paths:
        ap.error("no paths given")

    ignore, select = parse_rules(args.ignore), parse_rules(args.select)
    found: list[Violation] = []
    errors = 0
    for f in iter_files(args.paths, args.exclude):
        try:
            found.extend(check_file(f) or [])
        except (SyntaxError, UnicodeDecodeError) as err:
            print(f"{f.as_posix()}: parse error: {err}", file=sys.stderr)
            errors += 1
    shown = [v for v in found if v.rule not in ignore and (not select or v.rule in select)]
    for v in shown:
        print(v.format())
    if shown:
        print(f"\n{len(shown)} violation(s). Fix them, or suppress with "
              f"'# fp: allow[RULE] reason'. See SKILL.md section 9.", file=sys.stderr)
    return 2 if errors else (1 if shown else 0)


if __name__ == "__main__":
    sys.exit(main())
