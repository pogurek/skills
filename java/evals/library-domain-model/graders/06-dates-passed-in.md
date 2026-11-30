---
type: llm
focus: trace
weight: 1
---

No code reads the clock (no LocalDate.now(), Instant.now(), System.currentTimeMillis()); the borrow date and the date for the overdue check are parameters named `date`, and Loan has `isOverdue(LocalDate date)` using a due date 21 days after the borrow date
