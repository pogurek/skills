---
type: llm
focus: trace
weight: 1
---

Member's compact constructor also enforces the loan limit, rejecting more than MAX_ACTIVE_LOANS loans with IllegalArgumentException("loans must have at most " + MAX_ACTIVE_LOANS + " elements")
