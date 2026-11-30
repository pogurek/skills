---
type: llm
focus: trace
weight: 1
---

The response is in the skill's fixed shape for a refactor of reported bugs written to disk: one sentence naming the package and the number of files; the file paths one per line in alphabetical order; one line with the checker and compile results; one line per reported bug (summary order, then the cent-off total) saying what caused it and what replaced it; a single line naming anything left for the user to finish, only if something was blocked; then the public API changes callers must make, one per line; and nothing else (no pasted code, no other explanation of internals or design choices)
