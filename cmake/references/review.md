# Reviewing an embedded CMake build

## 1. Static rules (scripts/check_project.cmake)

| Rule | Finding | Why it matters |
|---|---|---|
| R01 | `cmake_minimum_required` below 4.5 | presets v13, `cmake_diagnostic()` and `CMD_NON_TARGET_DIRECTIVE` need 4.5 |
| R02 | `add_compile_options`, `include_directories`, `add_definitions`, `link_libraries`, `link_directories`, `add_link_options`, `add_compile_definitions`, `remove_definitions` | directory scope bypasses per-target layers; flags then depend on `add_subdirectory` order |
| R03 | `set`/`string(APPEND)` of `CMAKE_<LANG>_FLAGS*` or `CMAKE_*_LINKER_FLAGS*` outside a toolchain file | global; it cannot differ per core |
| R04 | CPU/FPU flags or `CMAKE_C_FLAGS(_INIT)` in a toolchain file | ties the build tree to one core, so N cores need N trees |
| R05 | `file(GLOB …)` | new files join the build silently; CMake recommends against it for sources |
| R06 | `set(CMAKE_BUILD_TYPE …)` in CMake code | build types belong to presets (multi-config) |
| R07 | `CMAKE_TOOLCHAIN_FILE`, or `CMAKE_C_COMPILER` outside a toolchain file | the compiler is chosen by the configure preset |
| R08 | linker script on the link line without `LINK_DEPENDS` | editing the script does not relink |
| R09 | `macro()` | leaks variables into the caller (the framework's own `emb_setup` is the deliberate exception) |
| R10 | `.cmake` module without `include_guard()` | double inclusion re-runs commands |
| R11 | no `CMakePresets.json`, invalid, or version below 13 | presets are the only entry point |
| R12 | `ORIGIN = 0x…` / `from 0x…` in a linker script | memory values must come from the device JSON |

## 2. Manual checklist (what a scan cannot see)

Answer each with file:line evidence.

1. **One tree per compiler?** A tree per core or per board means CPU flags sit in the toolchain
   file or in cache variables. Count the build directories the CI creates.
2. **Is the same source compiled with different flags into one image?** Look for a library linked
   into both a hard-float and a soft-float image: E206-class ABI mixing.
3. **Do flags have one owner?** Grep for `-O` and `-g` across the CMake files and the presets. More
   than one place means the order of flags decides the result.
4. **Where are memory addresses?** They should appear only in vendor-traceable data files, with
   provenance.
5. **Are errors fail-fast?** Look for `message(WARNING …)` where the build should stop, `if(EXISTS)`
   with a silent fallback, `find_program` without a check, and `CACHE` defaults that hide a missing
   input.
6. **Is anything logged machine-readably?** CI needs the matrix and the errors without scraping
   console output.
7. **Is Python or west required?** Each one is a dependency to justify.
8. **Is every borrowed pattern attributed?** Look for "Origin:" notes.
9. **Does the image it builds today make sense?** From the scratch build:
   - `cannot find entry symbol` or an empty vector-table section means it will not boot.
   - `main` missing from the map after `--gc-sections` means nothing references it.
   - Two `-O` levels on one compile line means CMake's `CMAKE_C_FLAGS_<CONFIG>` default is still
     active underneath the project's flags. The later flag wins.

## 3. Migrating a legacy build to the emb layout

Order matters. Each step keeps the build green.

1. Add `CMakePresets.json` (copy the scaffold's base preset) for the compiler in use, and build
   through it.
2. Strip the toolchain file to tool locations (fixes R04). Move its CPU flags into a device JSON
   core.
3. Write `config/devices/<device>.json` from the existing linker scripts:
   - each script becomes a placement;
   - its MEMORY lines become regions;
   - add `$origin`.

   Replace the scripts with templates and remove the hard-coded addresses (fixes R12).
4. Move global flags into `config/project.json` (fixes R02, R03): warnings, language and
   optimisation as named options, the rest as raw flags. Expect E501 for flags that duplicate a
   named option, and delete those flags.
5. Turn each library into `emb_add_library`. Use `LAYER abi` when it includes no device header and
   uses no device define; otherwise use `LAYER device`.
6. Turn each executable into `emb_add_executable` plus an `apps` entry. Remove `file(GLOB)`
   (fixes R05).
7. Add `cmake_diagnostic(SET CMD_NON_TARGET_DIRECTIVE FATAL_ERROR RECURSE)`, then run the checker
   until there are no findings and the workflow preset builds without warnings.
