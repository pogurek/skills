---
type: llm
focus: trace
weight: 1
---

The bare RuntimeExceptions are replaced by the skill's templates: addLine, removeLine and checkout all call a private requireOpen() (checked with instanceof) that throws IllegalStateException("cart must be open but was " + status), so a checked-out cart cannot be checked out again; an empty checkout throws IllegalStateException("cart must have at least one line"); and a price in another currency throws IllegalArgumentException("price currency must be " + currency)
