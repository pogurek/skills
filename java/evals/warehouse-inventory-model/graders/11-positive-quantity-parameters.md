---
type: llm
focus: trace
weight: 1
---

receive and ship reject a non-positive quantity parameter with IllegalArgumentException("quantity must be positive") right after the null checks and before any other rule, and no other unrequested validation (SKU format, trimming, overflow guards) appears
