#!/usr/bin/env -S uv run --script
# fp: shell
# /// script
# requires-python = ">=3.15"
# ///
"""hook_check.py - Claude Code PostToolUse hook for the python skill.

For each edited .py file:
  1. ruff format         (auto-fixes formatting)
  2. ruff check --fix    (auto-fixes what is safe, reports the rest)
  3. ty check            (types)
  4. check_fp            (functional/determinism rules)

Project files (a pyproject.toml above them): ruff and ty run through `uv run`,
so the project's locked versions are used.
Scripts (PEP 723 `# /// script` block) and loose files: ruff and ty run through
`uvx`; for scripts, ty is pointed at the script's own environment
(`uv sync --script` + `uv python find --script`) so inline dependencies resolve.
If a tool is not available it is skipped with a note.
Any remaining problem is printed to stderr with exit code 2, which feeds it
back to Claude to fix.

Environment (optional):
    FP_HOOK_SKIP   comma-separated steps to skip: format,ruff,ty,fp
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_fp import check_file, load_config  # noqa: E402  # ty: ignore[import-not-found] - sibling script on sys.path

TIMEOUT_S = 120
SCRIPT_BLOCK = re.compile(r"^# /// script\s*$", re.MULTILINE)


def run(cmd: list[str], cwd: Path) -> tuple[int, str] | None:
    """Run a command; None when uv or the tool is unavailable."""
    if shutil.which(cmd[0]) is None:
        return None
    try:
        proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                              timeout=TIMEOUT_S, check=False)
    except subprocess.TimeoutExpired:
        return 1, f"{' '.join(cmd[:3])} timed out after {TIMEOUT_S}s"
    out = "\n".join(line for line in (proc.stdout + proc.stderr).strip().splitlines()
                    if "UV_NATIVE_TLS" not in line)
    if proc.returncode != 0 and ("Failed to spawn" in out or "No such file" in out):
        return None
    return proc.returncode, out


def tool_cmd(tool: str, *, in_project: bool) -> list[str]:
    return ["uv", "run", "--quiet", tool] if in_project else ["uvx", "--quiet", tool]


def ty_cmd(path: Path, *, in_project: bool, is_script: bool, cwd: Path) -> list[str]:
    base = [*tool_cmd("ty", in_project=in_project), "check", "--output-format", "concise"]
    if is_script:
        run(["uv", "sync", "--quiet", "--script", str(path)], cwd)
        found = run(["uv", "python", "find", "--script", str(path)], cwd)
        if found is not None and found[0] == 0 and found[1]:
            base += ["--python", found[1].splitlines()[-1].strip()]
    return [*base, str(path)]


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
    try:
        is_script = bool(SCRIPT_BLOCK.search(path.read_text(encoding="utf-8")))
    except UnicodeDecodeError:
        is_script = False
    in_project = cfg.root is not None and not is_script
    skip = {s.strip() for s in os.environ.get("FP_HOOK_SKIP", "").split(",") if s.strip()}
    problems: list[str] = []
    notes: list[str] = []

    if "format" not in skip:
        r = run([*tool_cmd("ruff", in_project=in_project), "format", str(path)], cwd)
        if r is None:
            notes.append("ruff not available (uv add --dev ruff)")
        elif r[0] != 0:
            problems.append(f"ruff format failed:\n{r[1]}")
    if "ruff" not in skip:
        r = run([*tool_cmd("ruff", in_project=in_project), "check", "--fix",
                 "--output-format", "concise", str(path)], cwd)
        if r is not None and r[0] != 0:
            problems.append(f"ruff:\n{r[1]}")
    if "ty" not in skip:
        r = run(ty_cmd(path, in_project=in_project, is_script=is_script, cwd=cwd), cwd)
        if r is None:
            notes.append("ty not available (uv add --dev ty)")
        elif r[0] != 0:
            problems.append(f"ty:\n{r[1]}")
    if "fp" not in skip:
        try:
            violations = check_file(path) or []
        except (SyntaxError, UnicodeDecodeError) as err:
            violations = []
            problems.append(f"fp: could not parse: {err}")
        if violations:
            problems.append("fp:\n" + "\n".join(v.format() for v in violations))

    if not problems:
        return 0
    print(f"Checks failed for {path.as_posix()}:\n", file=sys.stderr)
    print("\n\n".join(problems), file=sys.stderr)
    if notes:
        print("\nnote: " + "; ".join(notes), file=sys.stderr)
    print("\nFix these per the python skill. Justified fp exceptions: "
          "'# fp: allow[RULE] reason'.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
