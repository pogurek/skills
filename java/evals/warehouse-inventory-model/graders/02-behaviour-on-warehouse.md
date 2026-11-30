---
type: llm
focus: trace
weight: 1
---

Receiving and shipping are public methods of Warehouse (named after the prompt's verbs, e.g. receive and ship) returning a new Warehouse; StockItem holds only validation (and derived queries if any) and the warehouse builds replaced items with StockItem's canonical constructor
