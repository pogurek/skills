#!/usr/bin/env python3
# fp: shell
# /// script
# requires-python = ">=3.11"
# ///
"""hook_check.py - Claude Code PostToolUse hook for the fp-python skill.

For each edited .py file:
  1. ruff format         (auto-fixes formatting)
  2. ruff check --fix    (auto-fixes what is safe, reports the rest)
  3. ty check            (types)
  4. check_fp            (functional/determinism rules)

ruff and ty run through `uv run` inside the project, so the project's pinned
versions are used. If a tool is not available it is skipped with a note.
Any remaining problem is printed to stderr with exit code 2, which feeds it
back to Claude to fix.

Environment (optional):
    FP_HOOK_SKIP   comma-separated steps to skip: format,ruff,ty,fp
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_fp import check_file, load_config  # noqa: E402  # ty: ignore[import-not-found] - sibling script on sys.path

TIMEOUT_S = 60


def run_tool(args: list[str], cwd: Path) -> tuple[int, str] | None:
    """Run a tool via `uv run`; None when uv or the tool is unavailable."""
    if shutil.which("uv") is None:
        return None
    try:
        proc = subprocess.run(["uv", "run", "--quiet", *args], cwd=cwd, capture_output=True,
                              text=True, timeout=TIMEOUT_S, check=False)
    except subprocess.TimeoutExpired:
        return 1, f"{args[0]} timed out after {TIMEOUT_S}s"
    out = (proc.stdout + proc.stderr).strip()
    if proc.returncode != 0 and ("Failed to spawn" in out or "No such file" in out):
        return None
    return proc.returncode, out


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0
    tool_input = payload.get("tool_input") or {}
    raw = tool_input.get("file_path") or ""
    if not raw.endswith(".py"):
        return 0
    path = Path(raw).resolve()
    if not path.is_file():
        return 0
    cfg = load_config(path)
    if cfg.exclude and cfg.matches(path, cfg.exclude):
        return 0
    cwd = cfg.root or path.parent
    skip = {s.strip() for s in os.environ.get("FP_HOOK_SKIP", "").split(",") if s.strip()}
    problems: list[str] = []
    notes: list[str] = []

    if "format" not in skip:
        r = run_tool(["ruff", "format", str(path)], cwd)
        if r is None:
            notes.append("ruff not available (uv add --dev ruff)")
        elif r[0] != 0:
            problems.append(f"ruff format failed:\n{r[1]}")
    if "ruff" not in skip:
        r = run_tool(["ruff", "check", "--fix", "--output-format", "concise", str(path)], cwd)
        if r is not None and r[0] != 0:
            problems.append(f"ruff:\n{r[1]}")
    if "ty" not in skip:
        r = run_tool(["ty", "check", "--output-format", "concise", str(path)], cwd)
        if r is None:
            notes.append("ty not available (uv add --dev ty)")
        elif r[0] != 0:
            problems.append(f"ty:\n{r[1]}")
    if "fp" not in skip:
        try:
            violations = check_file(path) or []
        except (SyntaxError, UnicodeDecodeError) as err:
            violations = []
            problems.append(f"fp-python: could not parse: {err}")
        if violations:
            problems.append("fp-python:\n" + "\n".join(v.format() for v in violations))

    if not problems:
        return 0
    print(f"Checks failed for {path.as_posix()}:\n", file=sys.stderr)
    print("\n\n".join(problems), file=sys.stderr)
    if notes:
        print("\nnote: " + "; ".join(notes), file=sys.stderr)
    print("\nFix these per the fp-python skill. Justified fp exceptions: "
          "'# fp: allow[RULE] reason'.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
