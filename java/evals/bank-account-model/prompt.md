---
tags: [skill-creator]
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Model a bank account in Java. It has an IBAN, an owner name, a balance in a currency and a status (active, frozen, closed). An account is opened with a zero balance. Money can be deposited and withdrawn while the account is active, and the balance can never go negative. An active account can be frozen and a frozen account unfrozen. An active account with a zero balance can be closed.
