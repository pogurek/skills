---
tags: [skill-creator]
max_turns: 60
timeout_seconds: 1800
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash, PowerShell]
---

can you review our cmake setup? it's for an MCXN947 board (core0 only so far) built with arm gcc. builds work but we now need core1 and IAR too and every change hurts. don't change anything yet, just tell me what's wrong and in which order to fix it

Input files: CMakeLists.txt, cmake/arm-gcc.cmake, cmake/helpers.cmake, board/MCXN947_cm33_core0_flash.ld, src/main.c, src/sensor.c, src/sensor.h
