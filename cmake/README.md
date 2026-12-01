# cmake

A Claude Code skill for embedded C99/C11 firmware built with CMake 4.5+, for many devices,
cores and compilers at once (NXP MCXA, MCXN and i.MX9x Cortex-M cores; GNU Arm GCC, IAR; Green
Hills planned).

- **The `emb` framework** (`assets/project/cmake/emb/`) is pure CMake: no Python, no west.
- **One build tree per compiler.** Every core, placement and build type is a target in it.
  Sources compile once per distinct flag set: once per ABI key for portable code, once per core
  for device code.
- **Data in JSON, logic in CMake:**
  - `config/project.json` holds the flag layers, build types and the app matrix;
  - `config/devices/*.json` hold cores and memory maps traced to the vendor SDK.
- **Linker scripts are generated.** Templates are filled by CMake substitution, so each memory
  range has a single source.
- **Every step is validated:** exact `[emb:Ennn]` errors with file, JSON path and "did you mean".
- **Logs at several verbosities**, plus JSON Lines, a `targets.json` describing the whole
  matrix, and optional build instrumentation.
- **Review mode:** `scripts/check_project.cmake` checks any CMake project against the rules.
- **Provenance:** every borrowed pattern names its origin (pico-sdk, Zephyr, CMSIS-Toolbox, NXP
  SDK, CMake); see `references/sources.md`.

## Install

    mkdir -p ~/.claude/skills && cp -r cmake ~/.claude/skills/

Requirements: CMake ≥ 4.5 and Ninja. For each compiler, set an environment variable
`EMB_TOOLCHAIN_<ID>_<VERSION>` (e.g. `EMB_TOOLCHAIN_GCC_11_4`) to its `bin` directory.

## Status

GNU Arm GCC is tested end to end. The IAR module is written but not yet run against an IAR
installation. GHS is an empty template (toolchain file, compiler module, linker templates,
presets): its toolchain-level configuration and flags are still to be added (`references/compilers.md`).

## Self-test

    cmake -DPROJECT=<copy of assets/project> -DPRESET=<preset> -P tests/negative.cmake

This runs 35 deliberately broken configurations, each of which must fail with its exact error
code.
