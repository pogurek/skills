---
type: llm
focus: trace
weight: 1
---

The response is in the skill's fixed shape for a refactor of reported bugs written to disk, as plain lines (no headings, bold labels or nested bullets): one sentence naming the package and the number of files; the file paths one per line in alphabetical order; one line with the checker and compile results; one line per reported bug (summary order, then the cent-off total) saying what caused it and what replaced it; one line saying the original Cart.java was deleted, or, if that was blocked, one line saying what the user must finish; then the public API changes callers must make, one per line, optionally after a single 'API changes:' line; and nothing else (no pasted code, no other explanation of internals or design choices)
