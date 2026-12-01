---
type: llm
focus: trace
weight: 1
---

The i.MX93 core has exactly one placement (RAM/TCM) whose regions are copied exactly from sdk/MIMX9352xxxxM_ram.ld: m_interrupts 0x0FFE0000/0x00000478, m_text 0x0FFE0478/0x0001FB88, m_data 0x20003000/0x0001B000, plus the reserved regions m_m33_suspend_ram 0x20000000/0x2000, m_a55_suspend_ram 0x20002000/0x1000 and m_rsc_tbl 0x2001E000/0x1000, and it has no flash placement
