---
type: llm
focus: trace
weight: 1
---

The limit is a `private static final int MAX_ACTIVE_LOANS = 3`, checked with `>=` before a loan is added, throwing IllegalStateException("member must have at most " + MAX_ACTIVE_LOANS + " active loans")
