---
tags: [skill-creator]
max_turns: 60
timeout_seconds: 1800
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash, PowerShell]
---

new firmware repo for our sensor node, set up the cmake build in ./firmware. targets are MCXA153 and MCXN947 (both cm33 cores). compilers: arm gcc 11.4 and IAR 9.70. two apps: `sensor` runs on everything, `updater` only on MCXN947 core0 and only as a flash build. just placeholder main.c files for now. fyi on this laptop I only have arm gcc 15.2 installed (scoop, C:/Users/pogur/scoop/apps/gcc-arm-none-eabi/current/bin), no IAR
