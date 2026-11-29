# Tooling: uv, ruff, ty

Always go through uv. It pins the interpreter, resolves and locks dependencies, and runs
tools inside the project environment. Reproducible environments are the first layer of
determinism.

## New project

```bash
uv init --package myapp        # src/ layout, build backend, entry point
cd myapp
uv python pin 3.13             # writes .python-version
uv add pydantic pydantic-settings
uv add --dev ruff ty pytest hypothesis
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
| Standalone script with deps | `uv add --script s.py httpx`, then `uv run s.py` |

Never use `pip install`, `source .venv/bin/activate`, or a bare `python` / `pytest`. Always
`uv run ...`, so the locked environment is the one that runs.

## ruff

- `ruff format` is the only formatter. Don't hand-format code or argue about style.
- The template rule set is strict on purpose: bugbear, pylint, DTZ (tz-aware datetimes),
  T20 (no print outside the shell), BLE (no blind except outside the shell), FBT
  (keyword-only booleans), ANN (full annotations so ty can do its job).
- Suppress with a reason: `x = foo()  # noqa: PLW2901 - rebinding is intentional here`.
- Keep `per-file-ignores` for the shell in sync with `[tool.fp-python].shell`.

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
- run: uv run .claude/skills/fp-python/scripts/check_fp.py src
- run: uv run pytest
```

## Claude Code hook

Merge `hooks/settings.example.json` into `.claude/settings.json`. After every
Edit/Write of a `.py` file, the hook runs ruff format, ruff check --fix, ty, and check_fp on
that file and reports remaining problems back to Claude. `FP_HOOK_SKIP=ty` (comma-separated:
format, ruff, ty, fp) skips steps.

The hook **rewrites the file** (format and safe fixes). That's expected. Re-read the file
before editing it again.
