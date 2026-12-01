---
tags: [skill-creator]
max_turns: 60
timeout_seconds: 1800
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash, PowerShell]
---

we're bringing up the FRDM-MCXN947 next to the MCXA156. add the MCXN947 to the build, both cortex-m33 cores, flash and ram builds for each. the NXP SDK linker scripts and the Kconfig.chip of both cores are in sdk/. blinky should build for all of it. the gcc-15.2 user preset works on this machine

Input files: CMakeLists.txt, CMakePresets.json, CMakeUserPresets.json, config/, cmake/, linker/, bsp/, libs/, apps/, sdk/MCXN947_cm33_core0_flash.ld, sdk/MCXN947_cm33_core0_ram.ld, sdk/MCXN947_cm33_core1_flash.ld, sdk/MCXN947_cm33_core1_ram.ld, sdk/cm33_core0_Kconfig.chip, sdk/cm33_core1_Kconfig.chip
