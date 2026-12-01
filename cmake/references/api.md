# emb CMake API

All functions live in `cmake/emb/`. Call them only between `emb_setup()` and `emb_finalize()`, which
are both called once, from the top-level CMakeLists.txt. Relative paths resolve against the
calling CMakeLists.txt. Unknown arguments, missing values and missing required arguments fail
(E602, E603, E604), and so does an all-caps "source" that is really a misspelled keyword (E602).

## Top level

```cmake
cmake_minimum_required(VERSION 4.5)
project(firmware LANGUAGES C)
cmake_diagnostic(SET CMD_NON_TARGET_DIRECTIVE FATAL_ERROR RECURSE)
include(cmake/emb/emb.cmake)
emb_setup(CONFIG config/project.json)
add_subdirectory(bsp)
add_subdirectory(libs/ring)
add_subdirectory(apps/blinky)
emb_finalize()
```

- `emb_setup(CONFIG <file>)` is a macro, so the compiler tables land in the top-level scope. It
  does the following:
  - checks the compiler (E301–E304);
  - reads the project and device JSON;
  - creates the layer targets;
  - generates `emb_memory.h` and every linker script.
- `emb_finalize()` does the following:
  - resolves every `LINK` list;
  - creates the `all_<app>`, `all_<core-id>` and `all_<placement>` targets;
  - writes `targets.json`.

  If it is missing, configuration fails with E503.

## emb_add_library

```cmake
emb_add_library(
  NAME <name>                      # lower-case, digits, '_'; not starting with all/emb
  LAYER abi|device                 # abi: no device headers/defines; device: per core
  [TYPE STATIC|OBJECT]             # OBJECT for vector tables/startup/ISRs that must always link
  [FOR <core-pattern>...]          # glob over core ids, default "*"
  [NOT_FOR <core-pattern>...]
  SOURCES <file>...
  [PUBLIC_INCLUDE_DIRS <dir>...] [PRIVATE_INCLUDE_DIRS <dir>...]
  [PUBLIC_DEFINES <def>...] [PRIVATE_DEFINES <def>...]
  [LINK <library>...])             # emb library names, resolved per instance
```

- Instances are `<name>_<abi-key>` (abi) or `<name>_<core-id>` (device). All are
  `EXCLUDE_FROM_ALL`, so only instances an executable needs are built.
- An ABI-layer instance is created for every ABI key among the cores that FOR selects.
- An ABI library may not LINK a device library (E403).
- A LINK whose instance was filtered out by FOR/NOT_FOR is E404.

## emb_target_sources

```cmake
emb_target_sources(
  NAME <device-library-or-app>
  FOR <core-pattern>...            # each pattern must match at least one instance (E406)
  [SOURCES ...] [PUBLIC_INCLUDE_DIRS ...] [PRIVATE_INCLUDE_DIRS ...]
  [PUBLIC_DEFINES ...] [PRIVATE_DEFINES ...])
```

- Adds core-specific content to the matching instances.
- It is not allowed on ABI-layer libraries (E403), because their instances are shared between
  devices.

## emb_add_executable

```cmake
emb_add_executable(
  NAME <app>
  SOURCES <file>...
  [INCLUDE_DIRS <dir>...] [DEFINES <def>...]
  [LINK <library>...])
```

- Which combinations are built comes from `apps.<app>` in `config/project.json`, never from
  CMake code.
- `<app>_<core-id>` is the OBJECT library that compiles the sources once per core.
- `<app>_<core-id>_<placement>` is one executable per placement. It does the following:
  - links the objects with the placement's generated linker script (`LINK_DEPENDS` set, so a
    changed script relinks);
  - writes a map file;
  - writes `.hex` and `.bin` after the link.

  Output lands in `<build>/out/<config>/`.

## Glob patterns

`*` matches any run of characters and `?` matches one. Patterns are anchored.

| Pattern kind | Matches | Examples |
|---|---|---|
| Core patterns | core ids | `mcxn947_*`, `imx9*` |
| App patterns | `<core-id>_<placement>` | `*_flash`, `mcxa15?_cm33_*` |

A pattern that matches nothing fails with E406 and lists the valid names.
