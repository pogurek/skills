---
type: llm
focus: trace
weight: 1
---

removeLine of a SKU that is not in the cart throws IllegalStateException("cart must have a line for " + sku) (the skill's item-not-found template), and the response lists this as an API change because the original remove silently did nothing
