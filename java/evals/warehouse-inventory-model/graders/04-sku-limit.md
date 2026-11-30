---
type: llm
focus: trace
weight: 1
---

The limit is `private static final int MAX_SKUS = 100` (the word "different" dropped), enforced when a new SKU is received with `>=` and IllegalStateException("warehouse must have at most " + MAX_SKUS + " SKUs") (or " skus"), and as a size invariant in the compact constructor with IllegalArgumentException("items must have at most " + MAX_SKUS + " elements")
