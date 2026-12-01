---
tags: [skill-creator]
max_turns: 60
timeout_seconds: 1800
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash, PowerShell]
---

add the i.MX93 cortex-m33 to our build, blinky should run on it too. the NXP SDK linker script and Kconfig.chip for it are in sdk/. there's a gcc-15.2 user preset that works on this machine

Input files: CMakeLists.txt, CMakePresets.json, CMakeUserPresets.json, config/, cmake/, linker/, bsp/, libs/, apps/, sdk/MIMX9352xxxxM_ram.ld, sdk/Kconfig.chip
