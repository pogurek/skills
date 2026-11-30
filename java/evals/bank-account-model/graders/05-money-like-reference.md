---
type: llm
focus: trace
weight: 1
---

Money is `record Money(BigDecimal amount, Currency currency)` normalising scale to the currency's fraction digits like the reference, and has only the members this model uses (for example add, subtract, isNegative or isZero, zero), not a general-purpose money library
