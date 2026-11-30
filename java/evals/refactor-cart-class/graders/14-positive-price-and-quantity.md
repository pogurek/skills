---
type: llm
focus: trace
weight: 1
---

addLine rejects a non-positive quantity and a non-positive price with IllegalArgumentException("quantity must be positive") and IllegalArgumentException("price must be positive") right after the null checks and before the state check, and CartLine's compact constructor checks the same two rules with the same messages
