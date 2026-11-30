---
type: llm
focus: trace
weight: 1
---

Returning a book the member has not borrowed throws IllegalStateException with the message template "member must have a loan for " + key, found with the index-loop idiom from the reference (copy, find first match, remove, return; throw after the loop)
