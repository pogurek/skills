---
tags: [skill-creator]
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Write a Java domain model for a small library. A member has a member id, a name and loans. A book has an ISBN, a title and authors. A member joins the library with no loans. A member can borrow a book on a date if they have fewer than 3 active loans; a loan is due 21 days after the date it was borrowed. A member can return a book. A loan is overdue on a date after its due date.
