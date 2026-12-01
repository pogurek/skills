# Tooling: uv, ruff, ty

Always go through uv. It pins the interpreter, resolves and locks dependencies, and runs
tools inside the project environment. Reproducible environments are the first layer of
determinism.

## Interpreters

```bash
uv python install 3.15         # uv-managed CPython 3.15+, no system packages needed
uv python list                 # what's installed / available
```

`~/.config/uv/uv.toml`:

```toml
python-preference = "only-managed"   # never fall back to /usr/bin/python3
```

Never install Python with apt, brew, the python.org installer or pyenv for project
work, and never `pip install` into any interpreter.

## Scripts

A script is one self-contained `.py` file. Its dependencies live inside it (PEP 723).

```bash
uv init --script tool.py --python 3.15   # creates the # /// script block
uv add --script tool.py httpx            # adds to the block
uv lock --script tool.py                 # writes tool.py.lock (commit it)
uv run tool.py                           # isolated, cached environment
```

```python
#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.15"
# dependencies = [
#     "httpx>=0.28",
# ]
# [tool.uv]
# exclude-newer = "2026-11-01T00:00:00Z"   # optional: resolve as of this date
# ///
"""What the script does."""
```

- `chmod +x tool.py` once the shebang is in place, then run `./tool.py`.
- Reproducibility: either commit `tool.py.lock`, or set `exclude-newer`. Both pin
  what gets resolved. `requires-python = ">=3.15"` is a floor, so uv runs the newest
  installed CPython 3.15+; when output must match across machines, run with an explicit
  `uv run --python 3.15 tool.py`.
- Static analysis for scripts (no project environment):
  ```bash
  uvx ruff format --no-cache --config <skill-dir>/templates/ruff.toml tool.py
  uvx ruff check --fix --no-cache --config <skill-dir>/templates/ruff.toml tool.py
  uv sync --script tool.py
  uvx ty check --python "$(uv python find --script tool.py)" tool.py
  ```
  Without `--python`, ty can't see the inline dependencies and reports them as unresolved.
  The `uv python find` path is for ty only. Don't run it as an interpreter. To try the
  script's functions with its dependencies:
  `uv run --with-requirements tool.py python -B -c "import tool; print(tool.f(1))"`.
- `templates/ruff.toml` is the script version of the ruff config. Pass it with
  `--config` rather than adding a `pyproject.toml` next to a single script.
- When a script needs tests, multiple modules, or is imported elsewhere, convert it
  into a project (`uv init --package`, move the dependencies to `pyproject.toml`).

## New project

```bash
uv init --package myapp        # src/ layout, build backend, entry point
cd myapp
uv python pin 3.15             # writes .python-version (3.15 or newer)
uv add pydantic pydantic-settings
uv add --dev ruff ty pytest hypothesis   # + pytest-cov, syrupy/inline-snapshot, respx as needed
```

Then merge `templates/pyproject.tool.toml` (from this skill) into `pyproject.toml`
and create the layout:

```
src/myapp/
  __init__.py
  __main__.py      # shell: entry point
  errors.py        # core
  models.py        # core: FrozenModel base, records
  logic.py         # core: pure functions
  shell/
    __init__.py
    settings.py    # pydantic-settings
    io.py          # file/network adapters
tests/
```

Set `[project.scripts] myapp = "myapp.__main__:main"`.

## Existing project

- `requirements.txt` → `uv add -r requirements.txt`. Poetry or Pipenv → move the dependencies
  into `[project.dependencies]` and run `uv lock`.
- Add the tool config, then run once and fix in batches:
  `uv run ruff format`, `uv run ruff check --fix`, `uv run ty check`,
  `uv run <skill>/scripts/check_fp.py src`.

## Everyday commands

| Task | Command |
|---|---|
| Install / sync env | `uv sync` (CI: `uv sync --locked`) |
| Add dependency | `uv add pkg` / `uv add --dev pkg` |
| Remove dependency | `uv remove pkg` |
| Upgrade one package | `uv lock --upgrade-package pkg` |
| Run the app | `uv run python -m myapp` or `uv run myapp` |
| Tests | `uv run pytest` |
| Format | `uv run ruff format` |
| Lint (+ safe fixes) | `uv run ruff check --fix` |
| Types | `uv run ty check` |
| fp rules | `uv run <skill>/scripts/check_fp.py src` |
| One-off tool | `uvx <tool>` (not added to the project) |
| Temporary dependency for one command | `uv run --with rich python -c "..."` |
| REPL | `uv run python` |
| Standalone script | see "Scripts" above |

Never use `pip install`, `uv pip install`, `source .venv/bin/activate`, or a bare
`python` / `python3` / `pytest`. Always `uv run ...`, so the locked environment is the one
that runs. If a README says `pip install -r requirements.txt`, the uv equivalent is
`uv add -r requirements.txt` in a project, or listing the packages in a script's inline
block.

## ruff

- `ruff format` is the only formatter. Don't hand-format code or argue about style.
- The template rule set is strict on purpose: bugbear, pylint, DTZ (tz-aware datetimes),
  T20 (no print outside the shell), BLE (no blind except outside the shell), FBT
  (keyword-only booleans), ANN (full annotations so ty can do its job).
- Suppress with a reason: `x = foo()  # noqa: PLW2901 - rebinding is intentional here`.
- Keep `per-file-ignores` for the shell in sync with `[tool.fp].shell`.

## ty

- `[tool.ty.rules] all = "error"`, so every diagnostic fails the check.
- ty is pre-1.0 and evolving. If it reports a false positive, use
  `# ty: ignore[rule-name]` with a short reason and move on. Don't weaken the global config.
- Read-only types are the type-level version of immutability. Annotate `Sequence`,
  `Mapping` and `AbstractSet` on inputs, and ty rejects code that mutates them.
- Pydantic models are understood through `dataclass_transform`. Field types and constructor
  arguments are checked.

## CI (example)

```yaml
- uses: astral-sh/setup-uv@<pinned version>
- run: uv sync --locked
- run: uv run ruff format --check
- run: uv run ruff check
- run: uv run ty check
- run: uv run .claude/skills/python/scripts/check_fp.py src
- run: uv run pytest
```

## Claude Code hook

Merge `hooks/settings.example.json` into `.claude/settings.json`. After every
Edit/Write of a `.py` file, the hook runs ruff format, ruff check --fix, ty, and check_fp on
that file and reports remaining problems back to Claude. Files in a project use the project's
locked tools (`uv run`). Scripts and loose files use `uvx`, and for scripts ty gets the
script's environment. `FP_HOOK_SKIP=ty` (comma-separated:
format, ruff, ty, fp) skips steps.

The hook **rewrites the file** (format and safe fixes). That's expected. Re-read the file
before editing it again.
