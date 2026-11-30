---
type: llm
focus: trace
weight: 1
---

Cart is an immutable record with its id first; addLine, removeLine (or the equivalents) and checkout return new instances; the status is a sealed interface CartStatus with the records CheckedOut(LocalDate checkedOutOn) and Open(), not an enum plus a separate date that is empty for open carts
