---
type: llm
focus: trace
weight: 1
---

parseExpr's switch has no default, lists LEFT_PAREN, QUOTE, BOOLEAN, INTEGER, STRING, SYMBOL, then `case RIGHT_PAREN, END -> throw unexpected(token);`, and parseQuoted sits directly before parseInteger
