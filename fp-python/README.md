# fp-python: Claude Code skill

Functional, deterministic Python on Astral's toolchain: uv for environments and
dependencies, ruff for formatting and linting, ty for types, and pydantic at the
boundaries. Pure core, imperative shell, immutable data, effects passed in
explicitly, deterministic ordering and serialization, exceptions for errors.

## Install

Project (shared with the team through git):

    mkdir -p .claude/skills && cp -r fp-python .claude/skills/

Personal (all your projects):

    mkdir -p ~/.claude/skills && cp -r fp-python ~/.claude/skills/

Then in each project:

1. Merge `templates/pyproject.tool.toml` into `pyproject.toml`
   (`[tool.fp-python]`, `[tool.ruff]`, `[tool.ty]`, `[tool.pytest]`).
2. `uv add --dev ruff ty pytest hypothesis`, plus `uv add pydantic pydantic-settings`.
3. Recommended: merge `hooks/settings.example.json` into `.claude/settings.json`.
   After every Edit/Write of a `.py` file, the hook runs ruff format, ruff check --fix,
   ty, and the fp-python linter, and feeds remaining problems back to Claude.
   For a personal install, point the command at
   `~/.claude/skills/fp-python/scripts/hook_check.py`.

## Tools

    uv run .claude/skills/fp-python/scripts/check_fp.py src            # fp/determinism lint
    uv run .claude/skills/fp-python/scripts/check_fp.py --list-rules
    uv run .claude/skills/fp-python/scripts/check_determinism.py --runs 3 --output out/ -- uv run python -m app

The scripts have no third-party dependencies (Python 3.11+). Run them in CI next to
`ruff format --check`, `ruff check`, `ty check` and `pytest`. See `references/tooling.md`.

## Layout

    SKILL.md                      rules + workflow (loaded when the skill triggers)
    references/tooling.md         uv / ruff / ty commands, project setup, CI, hook
    references/pydantic.md        frozen models, validators, unions, serialization, settings
    references/patterns.md        before/after refactors, core/shell layout
    references/determinism.md     every source of nondeterminism + fix
    references/errors.md          exception design
    references/performance.md     when copying or validation is too slow
    templates/pyproject.tool.toml tool config to merge into pyproject.toml
    scripts/check_fp.py           AST linter (17 rules, reads [tool.fp-python])
    scripts/check_determinism.py  multi-run PYTHONHASHSEED comparison
    scripts/hook_check.py         PostToolUse hook: ruff + ty + check_fp
    hooks/settings.example.json   hook config
