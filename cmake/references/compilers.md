# Compilers

One configure preset per compiler and version. The toolchain file `cmake/toolchains/<family>.cmake`
finds the compiler through the environment variable `EMB_TOOLCHAIN_<ID>_<VERSION>`, with dots
turned into `_`. For example, `EMB_TOOLCHAIN_GCC_11_4` points at the `bin` directory and
`EMB_TOOLCHAIN_IAR_9_50` at the `arm/bin` directory.

`emb/compiler.cmake` then checks the following:
- `CMAKE_C_COMPILER_VERSION` starts with the preset's `EMB_COMPILER_VERSION`;
- the build tree was not configured with another compiler before.

Origin: per-version registration through environment variables is from CMSIS-Toolbox.

## Option tables

| Option | GNU | IAR |
|---|---|---|
| optimize none / debug / balanced / size / speed | -O0 / -Og / -O2 / -Os / -O3 | -On / -On / -Oh / -Ohz / -Ohs |
| debug_info on / off | -g3 / -g0 | --debug / (none) |
| warnings on / off / all | (none) / -w / -Wall | (none) / --no_warnings / --remarks |
| warnings_as_errors | -Werror | --warnings_are_errors |
| language_c c99 / c11 | -std=c99 / -std=c11 | (none) / (none): iccarm compiles Standard C; only --c89 selects an older dialect |

Origin: the option names, values and IAR/GNU tables are CMSIS-Toolbox `GCC.10.3.1.cmake` and
`IAR.9.32.1.cmake`.

## CPU flags (ABI layer, on compile and link lines)

| Core | GNU | IAR |
|---|---|---|
| M33, no FPU, no DSP (MCXA153, MCXN947 core1) | -mcpu=cortex-m33+nodsp+nofp -mthumb -mfloat-abi=soft | --cpu=Cortex-M33.no_dsp.no_se --fpu=none |
| M33, FPv5-SP, DSP, no SAU (MCXA156) | -mcpu=cortex-m33 -mthumb -mfpu=fpv5-sp-d16 -mfloat-abi=hard | --cpu=Cortex-M33.no_se --fpu=VFPv5_sp |
| M33, FPv5-SP, DSP, SAU (MCXN947 core0, i.MX93) | as above | --cpu=Cortex-M33 --fpu=VFPv5_sp |
| M7, FPv5-DP (i.MX95) | -mcpu=cortex-m7 -mthumb -mfpu=fpv5-d16 -mfloat-abi=hard | --cpu=Cortex-M7 --fpu=VFPv5_d16 |

Origin: NXP mcuxsdk-core `arch/arm/cortexm/core_cm33.cmake`, `core_fpv5_*.cmake` and
`core_no_fpu.cmake`; CMSIS-Toolbox IAR modifier order `.no_dsp` then `.no_se`.

How each compiler handles one tree holding every ABI:
- **GNU** picks the multilib runtime from the link-time `-mcpu`/`-mfpu`/`-mfloat-abi`.
- **IAR ILINK** picks the DLIB variant from the objects' runtime attributes.
- Hard-float and soft-float objects can never be linked together, so each ABI key is a hard
  boundary for libraries.

## GNU notes

- **GCC 11.4:** Arm never shipped an official 11.4 release. The last 11.x is 11.3.Rel1, which
  comes with binutils 2.38, so 11.4 is a vendor or self-built toolchain.
- **Linker flags from binutils 2.39 and later**, such as `--no-warn-rwx-segments`, do not exist in
  2.38. Do not add them; the templates avoid RWX segments instead, with region attributes set by
  role.
- **Tested here:** Arm GNU Toolchain 15.2.Rel1. The 11.4 preset uses the same flags. Everything
  it relies on (`+nodsp`, `+nofp`, `-mfpu=fpv5-*`, `-std=c11`, `--print-memory-usage`) exists in
  GCC 11.

## IAR notes (not yet run against a real installation)

- CMake supports IAR with Ninja: depfiles through `--dependencies`, response files with `-f`.
- **9.70 differences:**
  - New: `--language`, `--function_sections`, ILINK `--wrap`.
  - The last `-O` option wins.
  - The C++ ABI changed: never mix C++ objects built with 9.50 and 9.70. The two versions are
    separate presets, so separate trees.
- ICF regions use `mem:[from X size Y]` with `define memory mem with size = 4G;`. Both are
  deprecated in 10.x but valid in 9.x.
- Outputs are produced with `ielftool --ihex` / `--bin`, found next to `iccarm`.
- CMake 4.1+ can run IAR's static analyser per target (`C_ICSTAT` / `CMAKE_C_ICSTAT`).

## GHS (Green Hills) 2022 / 2025: empty template

The files exist so the presets, the layout and the checks are already in place:

| File | Content |
|---|---|
| `cmake/toolchains/ghs.cmake` | locates `ccarm` from `EMB_TOOLCHAIN_GHS_<VERSION>` |
| `cmake/emb/compilers/GHS.cmake` | the module structure with empty tables and functions |
| `linker/ghs/flash.ld.in`, `ram.ld.in` | headers listing the placeholders |
| presets | `ghs-2022`, `ghs-2025` |

Two things remain:

1. **Toolchain-level configuration must be added** in `cmake/toolchains/ghs.cmake`, in its marked
   section. Outside the "Green Hills MULTI" generator, CMake has no GHS rules for dependency files,
   static libraries or the assembler.
2. **The compiler module and linker templates** must be filled in from the user's GHS command lines
   and linker directives. Then delete `EMB_COMPILER_MODULE_INCOMPLETE` from `GHS.cmake`.

Until both are done, configuring a GHS preset stops with E304 and says the module is an empty
template, so it can never produce a half-mapped build. Never invent GHS flags; they come from the
user.
## Adding a compiler

1. **`cmake/toolchains/<family>.cmake`:** locate the tools from `EMB_TOOLCHAIN_<ID>_<VERSION>`,
   set `CMAKE_SYSTEM_NAME Generic` and `CMAKE_TRY_COMPILE_TARGET_TYPE STATIC_LIBRARY`, and append
   `EMB_COMPILER_VERSION` to `CMAKE_TRY_COMPILE_PLATFORM_VARIABLES`. Add nothing else.
2. **`cmake/emb/compilers/<CMAKE_C_COMPILER_ID>.cmake`** defines:
   - `EMB_LINKER_FAMILY` and `EMB_LINKER_SCRIPT_EXTENSION`;
   - `EMB_ABI_ATTRIBUTES` (the subset of cpu, fpu, dsp, trustzone its flags depend on);
   - the five `*_VALUES` / `*_FLAGS` tables;
   - `EMB_OWNED_FLAG_REGEX` / `EMB_OWNED_FLAG_OWNER`;
   - `emb_compiler_cpu()`, `emb_compiler_linker_script()`, `emb_compiler_map()` and
     `emb_compiler_outputs()`.

   `emb_compiler_check_module()` fails with E304 when anything is missing or the tables differ in
   length.
3. **`linker/<family>/<template>.<ext>.in`** for every template name used in the device files. If
   the linker's MEMORY syntax is new, add its rendering in `memory.cmake` (`EMB_MEMORY`).
4. Add the compiler id to `EMB_COMPILER_KEYS` (`config.cmake`) and to the startup code.
5. Add the presets, run the workflow and the negative tests, and update the status table in
   SKILL.md.
