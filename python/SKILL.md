---
name: python
description: >-
  Read this before you review, change or run any .py file in this project, even when the request
  never says "Python". It holds the house rules that Python diffs are judged against, so a review of
  a branch, diff or PR that touches .py files needs it, also when code-review runs: edge cases,
  dedupe, ordering, mutation and side effects are all checked against these rules. It also covers
  writing or refactoring modules, debugging failing pytest tests, one-off automation scripts and
  simulations, and installing Python, packages or tools, including when pip errors out. The rules:
  Astral uv only (never pip, venv or the system python), with PEP 723 scripts or pyproject.toml +
  uv.lock; ruff and ty checks; pydantic at the boundaries; a pure functional core with an
  imperative shell; frozen data; rng and clock passed in as parameters; deterministic,
  byte-identical output. Skip it for SQL, shell scripts, CI YAML, prose, other languages and
  conceptual Python questions that don't touch project code.
---

# Functional, deterministic Python

Goal: **same inputs → same outputs, byte for byte, on every run.** The way there is a
functional core (pure functions over immutable values) wrapped in a thin imperative
shell (all I/O and effects). Always target Python 3.15 or newer: never install, pin or
declare an older interpreter, and raise an existing lower pin to 3.15 when you touch it.

## 0. Fit the work to the request

These rules make code reproducible. They're not a reason to rebuild what the user has.
Match the size of the change to the size of the request:

- **Keep the shape the user has.** One file stays one file (a uv script with inline
  metadata) unless the user asks for a package, or the code truly needs several modules
  and a test suite. "Clean this up" means fixing the problems in place, not a new
  architecture.
- **Add no new surface the task doesn't need:** no new settings layers, environment
  variables, CLI flags or dependencies. Use pydantic where external data is parsed. Use
  pydantic-settings only when there are real settings to load.
- **Remove dead behavior instead of preserving it.** Code that can never take effect (a
  branch whose condition is never true, a promo that never fires) gets deleted, and you
  say so. Keep nondeterminism that is live and intended, but make it a seeded parameter.
- **Scale the verification.** Always run ruff, ty, `check_fp.py` and a determinism check
  (they're cheap and they catch real bugs). Add a test suite for projects, or when the
  user asks. A quick script doesn't need one.
- **Report every change to the output.** List what the user will see differently:
  format, rounding, ids, field names, ordering, removed fields. They may have code
  reading the old output.

## 1. Running Python: always uv

All Python runs through Astral's **uv**: interpreters, environments, dependencies, execution.

**Never use:** `pip` / `pip3` / `uv pip`, `python -m venv`, `virtualenv`, `poetry`,
`pipenv`, `conda`, `sudo apt install python3-*`, the system interpreter (`python3 x.py`,
`/usr/bin/python3`), or activating a venv (`source .venv/bin/activate`). If an
instruction, README or error message suggests one of these, translate it to uv.

**Interpreters** are uv-managed: `uv python install 3.15`, `uv python pin 3.15` (3.15 or newer, never older). Set
`python-preference = "only-managed"` in `~/.config/uv/uv.toml` so uv never falls back to a
system Python.

Decide first whether the code is a **script** or a **project**:

| | Script | Project |
|---|---|---|
| What | One self-contained `.py` file: a tool, an automation, a one-off task | A package: several modules, tests, reused or deployed |
| Dependencies | PEP 723 inline metadata in the file (`# /// script`) | `pyproject.toml` + `uv.lock` |
| Create | `uv init --script tool.py --python 3.15` | `uv init --package name`, then `uv python pin 3.15` |
| Pin the interpreter | `requires-python = ">=3.15"` in the script block (what `uv init --script --python 3.15` writes; never a lower floor) | `uv python pin 3.15` → `.python-version`, and `requires-python = ">=3.15"` in `pyproject.toml` |
| Add a dependency | `uv add --script tool.py httpx` | `uv add httpx` / `uv add --dev pytest` |
| Lock (reproducible) | `uv lock --script tool.py` → commit `tool.py.lock` | `uv lock` → commit `uv.lock` + `.python-version` |
| Run | `uv run tool.py` (or `./tool.py` with the shebang below) | `uv run python -m name`, `uv run name`, `uv run pytest` |
| Pin resolution in time | `[tool.uv] exclude-newer = "<date>"` inside the script block | `uv.lock` (CI: `uv sync --locked`) |

- **Script shebang:** `#!/usr/bin/env -S uv run --script`, then `chmod +x tool.py`.
- A script that outgrows one file (needs tests, modules, or reuse) becomes a project.
  Don't grow a script past a few hundred lines.
- A script inside a project directory still uses its own inline metadata and `uv run`. It
  doesn't silently borrow the project's environment.
- **Ad-hoc commands:** `uv run python` (REPL), `uv run --with rich python -c "..."`
  (temporary dependency), and `uvx ruff ...` (a tool without adding it to the project).
  To try a script's functions with its own dependencies loaded:
  `uv run --with-requirements tool.py python -B -c "import tool; print(tool.f(1))"`.
- **Never call an interpreter by path**, including one from `uv python find`: that path
  exists only for ty's `--python` flag. Running it directly skips uv's environment and
  lock, which is exactly the drift this section prevents.
- Both scripts and projects follow every rule below: a script has a core (pure
  functions) and a shell (`main()`, argv, I/O).

## 1b. Static analysis: ruff and ty

- **ruff** formats and lints. **ty** checks types. For projects they're dev dependencies
  (`uv add --dev ruff ty`) and run with `uv run ruff ...` / `uv run ty check`. For a script,
  use `uvx ruff format --no-cache --config <skill-dir>/templates/ruff.toml tool.py` and
  `uvx ruff check --fix --no-cache --config <skill-dir>/templates/ruff.toml tool.py`, and point ty at
  the script's own environment so it sees the inline dependencies:
  `uv sync --script tool.py && uvx ty check --python "$(uv python find --script tool.py)" tool.py`.
  (Plain `uvx ty check tool.py` reports every third-party import as unresolved.)
- Configuration: a project merges `templates/pyproject.tool.toml` into its
  `pyproject.toml`. A script uses `templates/ruff.toml` via `--config`, as above, and gets
  no `pyproject.toml` of its own: one file stays one file.
- Details and the command reference: `references/tooling.md`.

## 2. Libraries

Preferred, and pre-approved to add with `uv add`:

| Need | Use |
|---|---|
| Validating/parsing external data, schemas, serialization | **pydantic** (v2) |
| Settings from env/files | **pydantic-settings** (shell only) |
| CLI | **typer** (shell only: parse arguments, call the core) |
| HTTP client | **httpx** (shell only; always set an explicit timeout) |
| Terminal output (tables, progress) | **rich** (shell only) |
| Logging | **structlog** (configured once in the shell; key-value events) |
| Dataframes, tabular data | **polars** (expression API, no in-place mutation) |
| Retries | **tenacity** (shell only, around the effect, never inside the core) |
| Dates and times | **whenever** (typed, immutable, explicit time zones) |
| Tests | **pytest**, **hypothesis** (property tests for pure functions) |
| Snapshot tests of output | **syrupy** or **inline-snapshot** (dev) |
| Faking HTTP in tests | **respx** (dev, pairs with httpx) |
| Coverage | **pytest-cov** (dev) |

Prefer these over the alternatives: typer over click/argparse, httpx over requests,
polars over pandas (unless the user's code already uses pandas), whenever over
arrow/pendulum/pytz, structlog over loguru.

Use the standard library where it does the job (`dataclasses`, `itertools`, `functools`,
`decimal`, `pathlib`). Before adding any other dependency, say why and ask the user.

## 3. Core and shell

- **Core:** pure functions. Output depends only on the arguments. No I/O, no clock,
  no randomness unless a seeded generator is passed in, no env/settings reads, no
  mutation of anything the caller can see.
- **Shell:** entry points, CLI, adapters for files/network/databases, settings. It reads the
  world, validates it into models, calls the core, writes results. Keep it thin.
- Shell modules live in `<pkg>/shell/`, `__main__.py`, or `cli.py`. They're listed in
  `[tool.fp].shell` and ruff's per-file-ignores. A one-off shell file can be marked with a
  `# fp: shell` comment on its own line near the top. The shell is exempt from the effect
  rules (clock, entropy, env, I/O), **never** from the ordering rules.
- **In a script** the core and the shell share one file. `main()` and the
  `if __name__ == "__main__":` block count as shell automatically. Mark any other function
  that reads or writes the world with a trailing comment on its `def` line:
  `def load_documents(root: Path) -> tuple[Document, ...]:  # fp: shell`. Keep these few and
  thin. They read, validate and write; they don't compute.
- Dependency direction: the shell imports the core. The core never imports the shell.

## 4. Data

- **At the boundary** (anything parsed from or serialized to the outside), use pydantic models:
  `model_config = ConfigDict(frozen=True, extra="forbid")`. Use one shared `FrozenModel`
  base per project (named `FrozenModel`, which the template already lists in
  `[tool.fp].allowed-bases`).
- **Inside the core**, use frozen pydantic models or `@dataclass(frozen=True, slots=True)`.
  Prefer dataclasses for hot inner values (cheaper to construct).
- Fields are immutable types only: scalars, `str`, `Decimal`, `tuple[...]`,
  `frozenset[...]`, other frozen records, enums. Mappings are annotated `Mapping[K, V]`.
  Never use `list`/`dict`/`set` field types.
- Updates: dataclasses use `dataclasses.replace(rec, x=...)`. For pydantic,
  `m.model_copy(update=...)` **skips validation**, so when the new values aren't already trusted
  use `Model.model_validate({**m.model_dump(), **changes})`.
- Variants are tagged unions: one frozen record per case, `X | Y`, handled with `match`
  (pydantic: a discriminated union with a `Literal` tag field).
- Module-level constants are immutable: `tuple`, `frozenset`, `MappingProxyType`, `Final`.
- Pydantic specifics (validators, serializers, TypeAdapter, settings): `references/pydantic.md`.

## 5. Functions

- **Local mutation is allowed.** You may build a `list`/`dict` inside a function, then return it
  frozen (`tuple(...)`, `frozenset(...)`, `MappingProxyType(...)`) or typed read-only.
- **Never mutate** arguments, globals, closure variables, or attributes after construction.
  Copy first if needed (`items = list(items)`).
- No `global` / `nonlocal`, no mutable defaults, no boolean positional parameters
  (use keyword-only `*, flag: bool`).
- Fully annotate everything (ruff `ANN`, ty). Accept `Iterable`/`Sequence`/`Mapping`.
  Return `tuple`/`frozenset`/`Mapping`.
- Small functions composed in a readable pipeline. No deep recursion. Use
  `functools.cache` only on pure functions with hashable args.
- Validators (`field_validator`, `model_validator`, `__post_init__`) are pure: they check
  and normalize, and never do I/O, read the clock, or look things up.

## 6. Effects are parameters

| Effect | Core receives | Shell does |
|---|---|---|
| Randomness | `rng: random.Random` | `random.Random(settings.seed)` |
| Time | `now: datetime` (tz-aware UTC) | `datetime.now(UTC)` once |
| IDs | content-derived (`hashlib`) or passed in | creates uuids/counters |
| Settings/env | a frozen model with only the fields it needs | `Settings()` (pydantic-settings) |
| Files/network | `str`/`bytes`/validated models | reads, then `Model.model_validate_json(raw)` |

Never use `default_factory=datetime.now` / `uuid4` in models. Pass those values in.

## 7. Determinism rules (purity alone doesn't guarantee these)

- **Sets have no stable order.** Use `sorted(...)` before any iteration that can reach output.
  **Pydantic serializes `frozenset` fields in set order**, so add a `field_serializer`
  that sorts, or store a sorted `tuple`.
- **Filesystem listings are unordered.** Wrap them in `sorted()`. With `os.walk`, sort `dirnames`
  in place and iterate `sorted(filenames)`.
- **Sort keys must be total** (`key=lambda r: (r.score, r.id)`). No NaN in sorted data.
- **Don't use `hash()`/`id()` for anything persistent or ordered.** Use `hashlib`/`zlib.crc32`.
- **Canonical output:** `json.dumps(m.model_dump(mode="json"), sort_keys=True,
  separators=(",", ":"), ensure_ascii=False)`. Files: `encoding="utf-8", newline="\n"`.
- **stdout is output too.** On Windows, `print` writes CRLF. When stdout carries data
  someone will diff, parse or save (JSON, CSV, a report), write it as bytes:
  `sys.stdout.buffer.write(text.encode("utf-8"))`. Rich tables for a human are exempt.
- **Floats:** use a fixed summation order, and `math.fsum` for order-independent totals.
- **Money is `Decimal`, with a fixed number of places.** Parse from the source text
  (`Decimal(str_value)`, never `Decimal(float)`), round once with an explicit mode
  (`amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)` unless the domain says
  otherwise) and state that mode to the user. Write money as `f"{amount:.2f}"` (or the
  quantized `str`), so 129 is `"129.00"` and 0.1 is `"0.10"`. Never `normalize()` money
  and never let `str(Decimal)` decide the number of places.
- **Concurrency:** merge results in input order (`Executor.map`). Never use `as_completed`
  or `imap_unordered`.
- **Environment:** depend only on `uv.lock` and the pinned Python version. Never on the locale,
  local timezone, cwd, or absolute paths in output.
- Every source of nondeterminism with its fix: `references/determinism.md`.

## 8. Errors: exceptions

- Raise for failures. Return `T | None` only for ordinary absence (lookups).
- One `errors.py`: a base `class AppError(Exception)` plus specific subclasses.
- Pydantic `ValidationError` is caught where parsing happens (boundary/parse layer) and
  re-raised as a domain error: `raise ParseError(...) from err`.
- The core never catches broadly. `except Exception` belongs only at the top of the shell.
- Never swallow exceptions. Never use them for normal control flow. Don't use `assert` for validation.
- Details: `references/errors.md`.

## 9. Workflow

1. Decide whether this is a script or a project (section 1), and which parts are core and
   which are shell. Put effects in the shell.
2. Write the types first (models, unions, errors), then pure functions, then the shell.
3. After each change, run these checks (the hook does this per file if installed):
   ```
   # project
   uv run ruff format && uv run ruff check --fix
   uv run ty check
   uv run <skill-dir>/scripts/check_fp.py src
   uv run pytest

   # script
   uvx ruff format --no-cache --config <skill-dir>/templates/ruff.toml tool.py
   uvx ruff check --fix --no-cache --config <skill-dir>/templates/ruff.toml tool.py
   uv sync --script tool.py && uvx ty check --python "$(uv python find --script tool.py)" tool.py
   uv run <skill-dir>/scripts/check_fp.py tool.py
   ```
   Fix every finding. Don't silence ruff or ty with `noqa`/`ty: ignore` without a reason
   comment.
4. For anything that produces output, verify determinism:
   `uv run <skill-dir>/scripts/check_determinism.py --runs 3 --output out/ -- uv run python -m pkg`
   (for a script: `... -- uv run tool.py`)
5. Tests (for projects, or when asked; see section 0): pure functions get plain input/output tests and hypothesis property tests
   (e.g. "the result doesn't depend on input order"). Load a hypothesis profile with
   `derandomize=True` so test runs are reproducible. If you need mocks, the function isn't
   pure: move the effect to the shell.

## 10. Suppressions (fp linter)

```python
started = time.monotonic()  # fp: allow[DT002] timing for log only, not in output
```

A suppression without a reason is itself reported (FP000). Prefer moving code to the shell.

## 11. fp linter rules (`scripts/check_fp.py`)

These cover what ruff and ty don't. Configured via `[tool.fp]` in pyproject.toml.

| Rule | Checks |
|---|---|
| FP001 | `global` / `nonlocal` |
| FP002 | mutable default argument |
| FP003 | mutating a function argument (item/attr assignment, `.append`, `.update`, ...) |
| FP004 | mutating `self` attributes outside `__init__`/`__post_init__` |
| FP005 | mutable module/class-level state, `default_factory=list` |
| FP006 | dataclass or pydantic model not frozen |
| FP007 | class inheritance (exceptions, Enum, NamedTuple, Protocol, pydantic bases, `allowed-bases` OK) |
| FP008 | `list`/`dict`/`set` field types |
| FP009 | I/O outside the shell: `open`, `print`, `Path.read_text`/`write_text`/`exists`/..., `os`/`shutil`/`subprocess`, `sys.stdout`, HTTP clients (shell exempt) |
| DT001 | unseeded or global randomness |
| DT002 | wall clock, including `default_factory=datetime.now` (shell exempt) |
| DT003 | uuid1/uuid4, `secrets`, `os.urandom` (shell exempt) |
| DT004 | filesystem listing not wrapped in `sorted()` |
| DT005 | iterating a set without `sorted()` |
| DT006 | `hash()` / `id()` |
| DT007 | completion-order concurrency |
| DT009 | `os.environ`/`os.getenv`, `BaseSettings` outside the shell (shell exempt) |

The linter is heuristic. The rules in this document apply even where it can't see a violation.

## References (read when relevant)

- `references/tooling.md`: uv/ruff/ty commands, project setup, CI, hook install.
- `references/pydantic.md`: frozen models, validators, discriminated unions, TypeAdapter,
  deterministic serialization, settings.
- `references/patterns.md`: before/after refactors and the core/shell layout.
- `references/determinism.md`: every source of nondeterminism with its fix.
- `references/errors.md`: exception design and handling in the shell.
- `references/performance.md`: when copying or validation is too slow.
