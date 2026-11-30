---
tags: [skill-creator]
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Model a product inventory in Java. A warehouse has a warehouse id and stock items; a stock item has a SKU and a quantity that is never negative. Goods are received by the warehouse (a SKU and a quantity) and shipped from it. A warehouse holds at most 100 different SKUs. Shipping more than is in stock is an error.
