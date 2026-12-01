# skills

My personal set of [Claude Code](https://code.claude.com/docs) skills: the coding
standards and workflows I want Claude to follow in my projects. They're opinionated and
tuned to how I work. You're welcome to use or adapt them.

## Skills

| Skill | What it does |
|---|---|
| [cmake](cmake/) | Embedded C99/C11 firmware on CMake 4.5+ for many devices × cores × compilers: one build tree per compiler, everything else a target, flag layers and memory maps as validated JSON, linker scripts from templates, exact `[emb:Ennn]` errors and JSON logs, a review checker. Pure CMake, no Python. |
| [java](java/) | Canonical Java 26+: the same prompt yields the same code every time (files, names, member order, idioms, formatting). Records, sealed interfaces, no streams/lambdas/`var`, fixed validation messages; reference templates for domain models and S-expression parsers, enforced by a checker script. |
| [python](python/) | Functional, deterministic Python. All Python, scripts and projects, runs through Astral uv, never pip or a system interpreter. ruff + ty for static analysis, pydantic at the boundaries. Pure core / imperative shell and immutable data, enforced by a linter and an edit hook. |

## Using a skill

Each skill is a folder with a `SKILL.md`. Copy it into a project, or into your user
skills directory:

```bash
git clone https://github.com/pogurek/skills.git
```

```bash
mkdir -p .claude/skills && cp -r skills/python .claude/skills/
```

```bash
mkdir -p ~/.claude/skills && cp -r skills/python ~/.claude/skills/
```

Claude loads a skill automatically when a task matches its description. Each skill's own
README covers any extra setup (config templates, hooks).

## License

[MIT](LICENSE)
