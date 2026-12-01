---
name: cmake
description: Build embedded C99/C11 firmware with CMake 4.5+ for many devices, cores and compilers at once (NXP MCXA, MCXN, i.MX9x Cortex-M cores; GNU Arm GCC, IAR, Green Hills), using the bundled `emb` framework, in which configuration is JSON data, every flag goes through a layered target, linker scripts come from templates with one memory map per core, every step is validated with an exact error code, and logs are JSON. Use this skill whenever the user wants to create, extend, restructure, debug or review a CMake build for microcontroller or embedded firmware, including adding a device, core, compiler, linker script, build type, memory placement or library, setting up CMakePresets.json or toolchain files, layering compiler flags, cross-compiling for Cortex-M, or migrating a legacy embedded CMakeLists.txt, even if they do not say "skill", "emb" or "framework".
---

# Embedded CMake (CMake 4.5+, C99/C11, many devices × many compilers)

This skill builds and maintains firmware builds on the `emb` framework in `assets/project/`, a
working, tested project. Copy its structure and conventions; don't invent new ones. A fixed
layout is what makes a large combination matrix reviewable.

It has three modes. Identify which applies before writing anything:

| The user wants to… | Mode |
|---|---|
| start a new firmware build, or a project with no CMake yet | **scaffold** |
| add a device, core, placement, compiler, build type, library or app to an `emb` project | **extend** |
| check, fix or migrate an existing CMake build (`emb` or not) | **review** |

## The model: what is a target

The matrix is application × device-core × compiler × build type × placement. Each dimension maps
to the cheapest CMake construct that can hold it:

| Dimension | Changes | CMake construct |
|---|---|---|
| Compiler + version (gcc-11.4, iar-9.50, …) | the compiler | **build tree**: one configure preset each |
| Build type (Debug, Release) | flags only | **configuration** (Ninja Multi-Config) |
| ABI (cpu + fpu + dsp [+ trustzone for IAR]) | object code | **ABI-layer library instance** `<lib>_<abi-key>` |
| Device-core (`mcxn947_cm33c0`) | defines, startup, drivers | **device-layer library instance** `<lib>_<core-id>`, app objects `<app>_<core-id>` |
| Placement (flash, ram, …) | link only | **executable** `<app>_<core-id>_<placement>` |

The rule behind the table: **compile each source once per distinct set of flags it receives**.
Portable code (`LAYER abi`) is shared by every core with the same ABI key; for example
`cm33_dsp_fpv5sp` covers MCXA156, MCXN947 core 0 and i.MX93. Device code (`LAYER device`) is
compiled once per core. App sources are compiled once per core and linked once per placement. A
large matrix is fine: it becomes targets, not build trees. Group targets `all_<app>`,
`all_<core-id>` and `all_<placement>` build slices of it.

Target names are fixed: `<lib>_<abi-key>`, `<lib>_<core-id>`, `<app>_<core-id>_<placement>`.
Every part is joined with `_`, and `<core-id>` is `<device>_<core>`. Device, core and placement
names use only lower-case letters and digits, so `<device>_<core>_<placement>` always splits back
uniquely. Library and app names may contain `_` but must not start with `all` or `emb` (reserved
for the group and layer targets), and a target name produced twice is an error (E408).

## Flag layers

Each layer is an INTERFACE target, linked PRIVATE to every target that compiles code. Flags never
travel through directory scope.

| Layer target | Comes from | Holds |
|---|---|---|
| `emb_layer_common` | `config/project.json` | language, warnings, warnings-as-errors, project defines and raw flags, build-type options as `$<CONFIG:…>` |
| `emb_layer_abi_<abi-key>` | core `cpu`/`fpu`/`dsp`/`trustzone` | CPU/FPU flags on compile **and** link lines |
| `emb_layer_core_<core-id>` | `config/devices/<device>.json` | device + core defines and raw flags, `emb_memory.h` |
| executable link options | the placement | generated linker script, map file |

- **Named options, not raw flags.** `optimize` (none, debug, balanced, size, speed), `debug_info`,
  `warnings` (on, off, all), `warnings_as_errors` and `language_c` (c99, c11) are mapped per
  compiler by the tables in `cmake/emb/compilers/<ID>.cmake`.
- **Each named option has one owning layer.** A raw flag that sets an owned option (`-O2`,
  `-mcpu=…`, `--cpu`, `-std=…`, `-T…`) fails with E501, so "the last flag wins" never decides the
  result.
- **Raw flags** go in `"flags": {"<GNU|IAR|GHS>": {"compile": [...], "link": [...]}}` at project,
  build-type, device or core level. Only the current compiler's entry is applied.
- **CMake's own defaults are removed.** `CMAKE_C_FLAGS_<CONFIG>` defaults (`-O3 -DNDEBUG`) are
  cleared, and a non-empty `CMAKE_C_FLAGS` (for example from `CFLAGS`) is an error.
- Directory-scope commands (`add_compile_options`, `include_directories`, `add_definitions`, …) are
  fatal through `cmake_diagnostic(SET CMD_NON_TARGET_DIRECTIVE FATAL_ERROR RECURSE)` in the
  top-level CMakeLists.txt and `errors.nonTargetDirective` in the presets.

## Project layout (fixed)

```
CMakeLists.txt            project(), cmake_diagnostic, include(cmake/emb/emb.cmake), emb_setup, add_subdirectory..., emb_finalize
CMakePresets.json         version 13; hidden "base" + one configure/2 build/1 workflow preset per compiler-version
config/project.json       project layer, build types, device list, apps with for/not_for
config/devices/<d>.json   one per device: cores, cpu/fpu/dsp/trustzone, memories, placements
linker/<family>/<template>.<ext>.in   gnu/*.ld.in, iar/*.icf.in, ghs/*.ld.in
cmake/emb/                the framework (copy unchanged; extend only compilers/)
cmake/toolchains/<c>.cmake  compiler location only, from EMB_TOOLCHAIN_<ID>_<VERSION> env var
bsp/  libs/<lib>/  apps/<app>/   one CMakeLists.txt each, using emb_add_* only
```

The APIs (`emb_add_library`, `emb_add_executable`, `emb_target_sources`) are in
`references/api.md`. Every JSON key is in `references/config.md`.

## Workflow

### Scaffold
1. Copy `assets/project/` to the target directory unchanged, then adapt it:
   - `config/project.json` `devices` lists only the devices the user named;
   - delete the device files that are not listed;
   - `apps` names the user's applications;
   - the presets keep only the compilers the user named, as `<id>-<version>` (`gcc-11.4`,
     `iar-9.50`, `ghs-2022`).
2. Keep `bsp/startup.c` and `libs/ring` only as long as the user has nothing better; say so in the
   response. Vendor startup files replace `startup.c`, and the templates already export the
   CMSIS-Core symbol names they expect.
3. For every device, check the memory map against the vendor's linker scripts (see "Adding a
   device"). Never invent addresses.

### Extend
- **Adding a device:**
  1. Write `config/devices/<device>.json` from the vendor SDK's own files:
     - one `placements` entry per vendor linker script (`*_flash.ld` → `flash`, `*_ram.ld` → `ram`);
     - `regions` copied verbatim (names, ORIGIN, LENGTH), every MEMORY line including reserved
       areas; regions that exist only under an SDK option are left out and named in `$origin`;
     - `memories` as the physical ranges that contain them;
     - cpu/fpu/dsp/trustzone from the device header (`__FPU_PRESENT`, `__DSP_PRESENT`,
       `__SAUREGION_PRESENT`);
     - defines from the SDK.
  2. Put the exact source files and commit in `$origin`.
  3. Add the device to `devices` in `project.json`.
  4. If a value cannot be traced to a vendor file, stop and ask; a wrong address bricks boards.
- **Adding a compiler version:** add a configure, build and workflow preset pair inheriting
  `base`, with `EMB_COMPILER_VERSION`. The toolchain file is per compiler family, not per version.
- **Adding a compiler family:** follow `references/compilers.md` ("Adding a compiler").
- **Adding a placement:** add it to the core in the device JSON. A new memory layout gets a new
  template file in every linker family (`linker/gnu/<t>.ld.in`, `linker/iar/<t>.icf.in`, …). Use
  whole template variants instead of conditionals inside one template.
- **Adding a library or app:** `emb_add_library` (choose `LAYER abi` unless the code includes
  device headers or device defines), or `emb_add_executable` plus an `apps.<name>` entry with
  `for`/`not_for` patterns over `<core-id>_<placement>`.
- **Adding a check:** add a new code to `EMB_ERROR_CODES` in `cmake/emb/log.cmake` and to
  `references/errors.md`, and raise it with `emb_fatal(<code> "<file>: <json.path>: <what> - expected <what>")`.

### Review
1. Run `cmake -DPROJECT=<root> [-DJSON=<file>] -P <skill-dir>/scripts/check_project.cmake`. It
   checks rules R01–R12 and prints `file:line: Rnn message`.
   Vendor directories (`sdk/`, `vendor/`, `third_party/`, `external/`) are skipped; add others with
   `-DEXCLUDE=<dir;dir>`.
2. Configure and build the project as it is, out of tree in a scratch directory, with whatever
   compiler is installed. This is where the real bugs show up:
   - a missing entry symbol or vector table;
   - conflicting flags on one compile line (CMake's `-O3 -DNDEBUG` Release default after the
     project's `-Os`);
   - linker warnings.

   Quote the evidence: the warning text, or the compile line from `compile_commands.json`.
3. Then go through the manual checklist in `references/review.md`, which covers what a static
   scan cannot see.
4. For a legacy project, the fix is a migration to the scaffold layout, in the order given in
   `references/review.md` ("Migrating a legacy build"). A defect that makes today's image wrong (no
   vector table, wrong optimisation) is fixed first, before any restructuring.

### Verify (every mode)
- For each configure preset whose `EMB_TOOLCHAIN_<ID>_<VERSION>` environment variable is set, run
  `cmake --workflow --preset <name>`. It must finish with no warnings, because warnings are
  errors.
- Name the presets that could not run and why (variable not set, compiler not installed). Never
  claim a compiler was tested when it was not.
- After changing anything under `cmake/emb/`, also run the framework's negative tests (one build
  tree, about a minute):
  `cmake -DPROJECT=<copy of the project> -DPRESET=<preset> -P <skill-dir>/tests/negative.cmake`.

## Validation: fail fast with the exact reason

Every check stops configuration with `[emb:E<nnn>]` and names the file, the JSON path or the
function, the value found, and what was expected; it adds "did you mean" when a near match
exists. Nothing is silently ignored:

- unknown JSON keys are errors;
- unknown template placeholders are errors (configure_file would blank them);
- a `for`/`not_for`/`FOR` pattern that matches nothing is an error;
- every app listed in JSON must be declared, and every declared app must be listed.

The full code list is in `references/errors.md`. When you add behaviour, add its check in the same
change.

## Verbosity and logs

| Want | Use |
|---|---|
| one line per core/app (default) | `STATUS` |
| per-ABI flags, per-placement scripts, per-library instances | `cmake --preset … --log-level=VERBOSE` |
| every JSON file read | `--log-level=DEBUG` |
| context prefix `[emb.project.device.mcxn947]` | add `--log-context` |
| machine-readable configure log | `<build>/emb/log.jsonl`, level set by cache `EMB_JSON_LOG_LEVEL` |
| resolved matrix (cores, layers, executables, scripts) | `<build>/emb/targets.json` |
| CMake call trace | `--trace-format=json-v1 --trace-redirect=<file>` |
| build timing / compiler output as JSON | `-DEMB_INSTRUMENTATION=ON`, then `<build>/.cmake/instrumentation/v1/data/` |
| CMake's own diagnostics | `--sarif-output=<file>` |

Details and formats: `references/logging.md`.

## Rules

- **CMake 4.5 minimum** everywhere (`cmake_minimum_required(VERSION 4.5)`, presets version 13).
- **No Python and no west.** Every helper is CMake (`cmake -P` scripts), so a clean machine needs
  only CMake, Ninja and the compilers.
- **One build tree per compiler and version.** Never switch compilers inside one tree; the
  framework refuses (E302).
- **Toolchain files hold only tool locations**, plus `CMAKE_SYSTEM_NAME Generic` and
  `CMAKE_TRY_COMPILE_TARGET_TYPE STATIC_LIBRARY`. CPU flags in a toolchain file would limit a tree
  to one core.
- **Data in JSON, logic in CMake.** Devices, memory maps, flag layers, build types and the app
  matrix are JSON. CMake code never hard-codes an address, a device list or a flag value.
- **Memory values exist only in `config/devices/*.json`.** Linker scripts are generated from
  `linker/<family>/*.in` with `@EMB_…@` placeholders (configure_file `@ONLY`). C code reads
  addresses from the generated `emb_memory.h`.
- **Sources are listed explicitly**, never globbed.
- **Every borrowed pattern names its origin.** When you take a pattern from another project
  (pico-sdk, Zephyr, CMSIS-Toolbox, NXP SDK, CMake docs), add an `Origin:` comment naming the
  project and file, as the framework files do. Record vendor data provenance in `$origin`.
- **Don't edit `cmake/emb/` for a project-specific need.** Express it in JSON or in the project's
  own CMakeLists.txt. Change the framework only to extend it for everyone (a new compiler, a new
  check), and run the negative tests afterwards.

## Compiler status

| Compiler | Module | Status |
|---|---|---|
| GNU Arm GCC (`GNU`) | `compilers/GNU.cmake`, `toolchains/gcc.cmake` | tested end to end (configure, build, link, hex/bin/map) |
| IAR EWARM 9.50 / 9.70 (`IAR`) | `compilers/IAR.cmake`, `toolchains/iar.cmake`, `linker/iar/*.icf.in` | written from IAR and CMSIS-Toolbox documentation; **not yet run against a real IAR installation** |
| Green Hills 2022 / 2025 (`GHS`) | `compilers/GHS.cmake`, `toolchains/ghs.cmake`, `linker/ghs/*.ld.in`, presets `ghs-2022`/`ghs-2025` | **empty template**: configuring stops with E304 until the user supplies the GHS command lines. Toolchain-level configuration (dependency files, static libraries, assembler) still has to be added in `toolchains/ghs.cmake` (see `references/compilers.md`) |

When a task needs an untested compiler, say so in the response and run it if the user has it.

## Response shape

1. One sentence: the mode and what changed (`Scaffolded an emb project for 3 devices, 2 compilers.`).
2. Changed or created files, one per line, alphabetical. Don't paste their content.
3. One line per preset that was run (`gcc-11.4: configure+build Debug, Release OK, 20 executables`)
   and one line per preset that could not run, with the reason.
4. Review mode only: the findings, one line each (`file:line: Rnn message`), then what was fixed.
5. Open questions only when data is missing (an address, a core attribute); never guess it.
