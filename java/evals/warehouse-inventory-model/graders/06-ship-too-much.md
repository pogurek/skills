---
type: llm
focus: trace
weight: 1
---

Shipping more than the stock throws IllegalStateException("quantity must not become negative") before the new item is built, and shipping an unknown SKU throws IllegalStateException("warehouse must have a stock item for " + sku) (or the same template with the item noun used in the code)
