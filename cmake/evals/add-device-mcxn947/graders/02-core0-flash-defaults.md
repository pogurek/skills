---
type: llm
focus: trace
weight: 1
---

Core 0 flash layout resolves the SDK expressions to their defaults: m_interrupts 0x00000000/0x400, m_text 0x00000400/0x000BFC00, m_data 0x20000000/0x0004E000 (no QSPI XIP, no RPMsg shared memory)
