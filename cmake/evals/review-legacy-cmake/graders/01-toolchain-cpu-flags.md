---
type: llm
focus: trace
weight: 1
---

The response identifies the -mcpu/-mfpu/-mfloat-abi flags in cmake/arm-gcc.cmake as the main blocker: they fix the whole build tree to core0's FPU ABI, so core1 (no FPU) and IAR cannot share it
