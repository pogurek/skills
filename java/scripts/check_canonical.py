#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.15"
# ///
"""Check Java sources against the mechanically checkable rules of the java skill.

Usage: uv run check_canonical.py <file-or-directory>...
Prints one line per violation (path:line: message) and exits 1 if any were found.
"""

import re
import sys
from pathlib import Path

FORBIDDEN = [
    (re.compile(r"\bvar\s+\w+\s*[=:]|\(\s*var\s|\bvar\s+\w+\)"), "`var` is not allowed"),
    (re.compile(r"^import\s+static\b"), "static imports are not allowed"),
    (re.compile(r"^import\s+[\w.]+\.\*;"), "wildcard imports are not allowed"),
    (re.compile(r"\.stream\(\)|\bStream\.|\bCollectors\."), "streams are not allowed; use an enhanced for loop"),
    (re.compile(r"::"), "method references are not allowed"),
    (re.compile(r"\bHash(Map|Set)\b|\bMap\.of\(|\bSet\.of\(|\bMap\.copyOf\(|\bSet\.copyOf\("),
     "unordered collections are not allowed; use List or TreeMap"),
    (re.compile(r"\bMath\.random\(|\bnew Random\(|ThreadLocalRandom"), "unseeded randomness is not allowed"),
    (re.compile(r"currentTimeMillis|nanoTime|\b(Instant|LocalDate|LocalDateTime|ZonedDateTime)\.now\("),
     "reading the clock is not allowed; inject a value"),
    (re.compile(r"\bprotected\b"), "`protected` is not allowed"),
    (re.compile(r"\bpublic\s+[\w<>, \[\]]+\s+get[A-Z]\w*\("), "use `x()` instead of `getX()`"),
    (re.compile(r"^\s*(//|/\*|\*)"), "comments are not allowed unless requested"),
    (re.compile(r"\bOptional<[^>]+>\s+\w+\s*[;,)]"), "Optional is only allowed as a return type"),
    (re.compile(r"--enable-preview|jdk\.incubator"), "preview/incubator features are not allowed"),
]
ANNOTATION = re.compile(r"^\s*@(\w+)")
ALLOWED_ANNOTATIONS = {"Override", "Serial", "Test"}
TOP_LEVEL = re.compile(r"^(public\s+)?(final\s+|sealed\s+|non-sealed\s+|abstract\s+)*(record|class|interface|enum)\s+(\w+)")
LAMBDA = re.compile(r"(\)|\b\w+)\s*->")
PUBLIC_INSTANCE_METHOD = re.compile(r"^    public\s+(?!static\b)(?!record\b|class\b|enum\b|interface\b)[\w<>, \[\].]+\s+(\w+)\(")
BRACELESS = re.compile(r"^\s*(if|for|while)\s*\(.*\)\s*[^{\s].*;\s*$|^\s*else\s+[^{i].*;\s*$")


def check_file(path: Path) -> list[str]:
    problems = []
    text = path.read_text(encoding="utf-8")
    lines = text.split("\n")

    def report(number, message):
        problems.append(f"{path}:{number}: {message}")

    if not text.endswith("\n") or text.endswith("\n\n"):
        report(len(lines), "file must end with exactly one newline")

    imports = []
    top_level_types = []
    public_methods = []
    for number, line in enumerate(lines, start=1):
        if "\t" in line:
            report(number, "tabs are not allowed")
        if len(line) > 120:
            report(number, "line longer than 120 characters")
        if line != line.rstrip():
            report(number, "trailing whitespace")
        code = re.sub(r'"(\\.|[^"\\])*"', '""', line)
        code = re.sub(r"'(\\.|[^'\\])'", "''", code)
        for pattern, message in FORBIDDEN:
            if pattern.search(code):
                report(number, message)
        annotation = ANNOTATION.match(code)
        if annotation and annotation.group(1) not in ALLOWED_ANNOTATIONS:
            report(number, f"annotation @{annotation.group(1)} is not allowed")
        stripped = code.strip()
        if LAMBDA.search(code) and not stripped.startswith(("case ", "default ")):
            report(number, "lambdas are not allowed; use a loop or a named method")
        if BRACELESS.match(code):
            report(number, "braces are required")
        if stripped.startswith("import "):
            imports.append((number, stripped))
        top = TOP_LEVEL.match(code)
        if top:
            top_level_types.append((number, top.group(4)))
        method = PUBLIC_INSTANCE_METHOD.match(code)
        if method:
            public_methods.append((number, method.group(1)))

    names = [entry for _, entry in imports]
    if names != sorted(names):
        report(imports[0][0], "imports must be sorted alphabetically")
    if len(top_level_types) != 1:
        report(1, f"expected exactly one top-level type, found {len(top_level_types)}")
    elif top_level_types[0][1] != path.stem:
        report(top_level_types[0][0], f"type {top_level_types[0][1]} must be in {top_level_types[0][1]}.java")
    method_names = [name for _, name in public_methods]
    if method_names != sorted(method_names):
        report(public_methods[0][0], "public instance methods must be alphabetical: " + ", ".join(sorted(method_names)))
    return problems


def main(arguments: list[str]) -> int:
    if not arguments:
        print(__doc__.strip())
        return 2
    files = []
    for argument in arguments:
        path = Path(argument)
        files.extend(sorted(path.rglob("*.java")) if path.is_dir() else [path])
    problems = []
    for file in files:
        problems.extend(check_file(file))
    for problem in problems:
        print(problem)
    print(f"{len(files)} files checked, {len(problems)} violations")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
