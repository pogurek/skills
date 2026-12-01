# python

A Claude Code skill for functional, deterministic Python on Astral's toolchain.

- **All Python runs through [uv](https://docs.astral.sh/uv/)**: never pip, never a
  system interpreter. Scripts carry their dependencies inline (PEP 723).
  Projects use `pyproject.toml` + `uv.lock`. Both run with `uv run`.
- **[ruff](https://docs.astral.sh/ruff/)** formats and lints,
  **[ty](https://docs.astral.sh/ty/)** checks types.
- **pydantic** at the boundaries, frozen models and dataclasses inside.
- Pure core, imperative shell, immutable data, effects (clock, randomness, settings)
  passed in explicitly, deterministic ordering and serialization, exceptions for errors.
- Enforced by a linter (`check_fp.py`, 18 rules ruff and ty don't cover), a determinism
  checker, and an optional edit hook.

## Install

From a clone of this repo, for one project (shared through that project's git):

    mkdir -p .claude/skills && cp -r python .claude/skills/

or for all your projects:

    mkdir -p ~/.claude/skills && cp -r python ~/.claude/skills/

Then, in a project:

1. Merge `templates/pyproject.tool.toml` into `pyproject.toml`
   (`[tool.fp]`, `[tool.ruff]`, `[tool.ty]`, `[tool.pytest]`).
2. `uv add --dev ruff ty pytest hypothesis`, and `uv add pydantic pydantic-settings` as needed.
   Other pre-approved libraries (typer, httpx, rich, structlog, polars, tenacity, whenever,
   and the dev tools) are listed in `SKILL.md`, section 2.
3. Recommended: merge `hooks/settings.example.json` into `.claude/settings.json`.
   After every Edit/Write of a `.py` file, the hook runs ruff format, ruff check --fix,
   ty and the fp linter, and feeds remaining problems back to Claude. For a personal install,
   point the command at `~/.claude/skills/python/scripts/hook_check.py`.

Standalone scripts need no setup beyond uv itself. The hook detects the `# /// script`
block and uses `uvx` plus the script's own environment.

## Tools

The skill's own tools are uv scripts (stdlib only, Python 3.15+):

    uv run .claude/skills/python/scripts/check_fp.py src                  # fp/determinism lint
    uv run .claude/skills/python/scripts/check_fp.py --list-rules
    uv run .claude/skills/python/scripts/check_determinism.py --runs 3 --output out/ -- uv run python -m app

Run them in CI next to `ruff format --check`, `ruff check`, `ty check` and `pytest`.
See `references/tooling.md`.

## Layout

    SKILL.md                      rules + workflow (loaded when the skill triggers)
    references/tooling.md         uv: interpreters, scripts vs projects, ruff/ty, CI, hook
    references/pydantic.md        frozen models, validators, unions, serialization, settings
    references/patterns.md        before/after refactors, core/shell layout
    references/determinism.md     every source of nondeterminism + fix
    references/errors.md          exception design
    references/performance.md     when copying or validation is too slow
    templates/pyproject.tool.toml tool config to merge into pyproject.toml
    templates/ruff.toml           ruff config for standalone scripts (pass with --config)
    scripts/check_fp.py           AST linter (reads [tool.fp])
    scripts/check_determinism.py  multi-run PYTHONHASHSEED comparison
    scripts/hook_check.py         PostToolUse hook: ruff + ty + check_fp
    hooks/settings.example.json   hook config
