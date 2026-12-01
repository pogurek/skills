# Where each feature comes from

Every adopted pattern is listed with its origin. Comments in the framework files repeat these
notes next to the code.

| Feature | Origin |
|---|---|
| Compile once per distinct flag set; one build tree per compiler with cores as targets | project decision (pico-sdk, Zephyr and CMSIS-Toolbox use one tree per board) |
| Combination naming and `for`/`not_for` filtering | CMSIS-Toolbox `project.build+target` contexts, `for-context`/`not-for-context` (YML-Input-Format.md) |
| Named options (optimize, debug, warnings, language) with per-compiler `*_VALUES`/`*_FLAGS` tables | CMSIS-Toolbox `GCC.10.3.1.cmake`, `IAR.9.32.1.cmake` (Open-CMSIS-Pack/devtools) |
| Layer order common → core → FPU → build target | NXP mcuxsdk-core `arch/arm/configuration`, `arch/arm/cortexm`, `arch/arm/target` |
| GNU/IAR CPU flags per core variant | NXP mcuxsdk-core `core_cm33.cmake`, `core_fpv5_*.cmake`, `core_no_fpu.cmake`; CMSIS-Toolbox IAR modifier order |
| One INTERFACE target carrying shared flags | Zephyr `zephyr_interface` (CMakeLists.txt) |
| Argument checks after `cmake_parse_arguments` | Zephyr `zephyr_check_arguments_*` (`cmake/modules/extensions.cmake`) |
| Valid-value lists and "did you mean" | Zephyr `cmake/modules/boards.cmake` |
| Strict name grammar for combinations | Zephyr board qualifiers `board/soc/cpucluster` |
| Refusing a build tree whose compiler changed | pico-sdk `PICO_PREVIOUS_CMAKE_TOOLCHAIN_FILE`; Zephyr `zephyr_check_cache` |
| Per-executable linker script selection | pico-sdk `pico_set_linker_script` / `PICO_TARGET_LINKER_SCRIPT` |
| `.hex`/`.bin` after link | pico-sdk `pico_add_extra_outputs`; NXP `mcux_convert_binary` |
| Generated regions header | CMSIS-Toolbox `regions_<device>.h` |
| Memory regions per placement, NXP addresses | NXP `mcux-devices-mcx` @82f9b7f, `mcux-devices-imx` @55088d0 (`gcc/*.ld`, `*_COMMON.h`, `Kconfig.chip`) |
| Linker template symbol names | CMSIS-Core `gcc_arm.ld`, NXP `gcc/*.ld` |
| Minimal toolchain files | NXP `cmake/toolchain/armgcc.cmake`; pico-sdk `cmake/preload/toolchains`; CMake cmake-toolchains(7) |
| Compiler registration through environment variables | CMSIS-Toolbox `<ID>_TOOLCHAIN_<ver>` |
| Removing CFLAGS/CMAKE default flags | Zephyr (removes CFLAGS from the environment, points to `EXTRA_CFLAGS`) |
| Machine-readable resolved build (`targets.json`) | CMSIS-Toolbox `*.cbuild.yml` / `*.cbuild-idx.yml` |
| `section` and `nano`/`nosys` link flags in the scaffold | NXP mcuxsdk-core `arch/arm/configuration/mcx.cmake` |
| `CMD_NON_TARGET_DIRECTIVE`, `cmake_diagnostic()` | CMake 4.5 / 4.4 (cmake-diagnostics(7)) |
| Presets v13, `${configurePresetName}`, `errors.nonTargetDirective` | CMake 4.5 (cmake-presets(7)) |
| `string(JSON … STRING_ENCODE / ARRAY_SPLIT)` | CMake 4.3 / 4.5 |
| `cmake_instrumentation()` with `captureOutput` and `processMetrics` | CMake 4.3 / 4.4 / 4.5 (cmake-instrumentation(7)) |
| SARIF output | CMake 4.0 `--sarif-output` |
| Message levels and context | CMake 3.15 / 3.17 `message()` |
| JSON keys `$schema` and `$comment` ignored | CMake presets schema 8 / 10 |
