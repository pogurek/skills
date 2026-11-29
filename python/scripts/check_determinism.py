#!/usr/bin/env -S uv run --script
# fp: shell
# /// script
# requires-python = ">=3.11"
# ///
"""check_determinism.py - run a command several times and compare outputs.

Each run gets a different PYTHONHASHSEED (1, 2, 3, ...), which exposes set
iteration order and hash() leaks. Compares exit code, stdout, and the SHA-256
of every --output file (directories are hashed recursively, in sorted order).

Usage:
    check_determinism.py [--runs N] [--output PATH ...] [--stderr] -- CMD [ARGS...]

Exit codes: 0 identical, 1 differences found, 2 usage error.
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from collections.abc import Mapping, Sequence


@dataclass(frozen=True, slots=True)
class RunResult:
    seed: int
    returncode: int
    stdout: bytes
    stderr: bytes
    files: Mapping[str, str]  # relative path -> sha256


def hash_outputs(paths: Sequence[str]) -> dict[str, str]:
    digests: dict[str, str] = {}
    for raw in paths:
        p = Path(raw)
        if p.is_dir():
            files = sorted(f for f in p.rglob("*") if f.is_file())
        elif p.is_file():
            files = [p]
        else:
            digests[p.as_posix()] = "<missing>"
            continue
        for f in files:
            digests[f.as_posix()] = hashlib.sha256(f.read_bytes()).hexdigest()
    return digests


def run_once(cmd: Sequence[str], seed: int, outputs: Sequence[str]) -> RunResult:
    env = dict(os.environ, PYTHONHASHSEED=str(seed))
    proc = subprocess.run(cmd, env=env, capture_output=True, check=False)
    return RunResult(seed, proc.returncode, proc.stdout, proc.stderr, hash_outputs(outputs))


def show_diff(label: str, a: bytes, b: bytes, seed_a: int, seed_b: int) -> None:
    lines_a = a.decode("utf-8", "replace").splitlines(keepends=True)
    lines_b = b.decode("utf-8", "replace").splitlines(keepends=True)
    diff = list(difflib.unified_diff(lines_a, lines_b, f"{label} (seed {seed_a})",
                                     f"{label} (seed {seed_b})", n=1))
    sys.stdout.writelines(diff[:40])
    if len(diff) > 40:
        print(f"... {len(diff) - 40} more diff lines")


def compare(base: RunResult, other: RunResult, check_stderr: bool) -> bool:
    same = True
    if base.returncode != other.returncode:
        print(f"exit code differs: {base.returncode} (seed {base.seed}) vs "
              f"{other.returncode} (seed {other.seed})")
        same = False
    if base.stdout != other.stdout:
        print("stdout differs:")
        show_diff("stdout", base.stdout, other.stdout, base.seed, other.seed)
        same = False
    if check_stderr and base.stderr != other.stderr:
        print("stderr differs:")
        show_diff("stderr", base.stderr, other.stderr, base.seed, other.seed)
        same = False
    for name in sorted(set(base.files) | set(other.files)):
        a, b = base.files.get(name, "<missing>"), other.files.get(name, "<missing>")
        if a != b:
            print(f"output differs: {name} (seed {base.seed}: {a[:12]}, seed {other.seed}: {b[:12]})")
            same = False
    return same


def main(argv: Sequence[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--" not in argv:
        print(__doc__, file=sys.stderr)
        return 2
    split = argv.index("--")
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--output", action="append", default=[])
    ap.add_argument("--stderr", action="store_true", help="also compare stderr")
    args = ap.parse_args(argv[:split])
    cmd = argv[split + 1:]
    if not cmd or args.runs < 2:
        print("need a command and --runs >= 2", file=sys.stderr)
        return 2

    results = tuple(run_once(cmd, seed, args.output) for seed in range(1, args.runs + 1))
    ok = all([compare(results[0], r, args.stderr) for r in results[1:]])
    n_files = len(results[0].files)
    if ok:
        print(f"deterministic: {args.runs} runs, stdout + {n_files} output file(s) identical")
        return 0
    print("\nNONDETERMINISTIC. Usual causes: set iteration, unsorted directory listing, "
          "unseeded random, wall clock. See references/determinism.md")
    return 1


if __name__ == "__main__":
    sys.exit(main())
