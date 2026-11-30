---
type: llm
focus: trace
weight: 1
---

deposit and withdraw do not check the amount's currency themselves (no "amount currency must be" check); currency agreement is enforced only once, by Money.add and Money.subtract
