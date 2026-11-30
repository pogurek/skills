---
type: llm
focus: trace
weight: 1
---

Wrong-state calls go through a private requireStatus(...) that throws IllegalStateException("bank account must be " + expected + " but was " + status)
