# Verbosity, logs and machine-readable output

## Console levels (CMake message levels)

| Level | emb prints | Select with |
|---|---|---|
| ERROR | `[emb:Ennn]` errors (FATAL_ERROR) | always |
| WARNING | — | |
| STATUS (default) | compiler, one line per core, configs, one line per app, the summary | default |
| VERBOSE | ABI flags per key, generated linker script per placement, library instances, executable names | `--log-level=VERBOSE` |
| DEBUG | every JSON file read | `--log-level=DEBUG` |
| TRACE | — (use CMake's trace below) | |

- `--log-context` prefixes each line with its context, e.g. `[emb.project.device.mcxn947.memory]`.
- `CMAKE_MESSAGE_LOG_LEVEL` (a cache variable) makes the console level stick for the build tree.

Origin: message() levels (CMake 3.15), `--log-level`/`CMAKE_MESSAGE_LOG_LEVEL`/`--log-context` (3.17).

## JSON Lines log: `<build>/emb/log.jsonl`

- The file is rewritten on every configure, with one object per line:

  ```json
  { "code" : "E202", "context" : "emb.project.device.mcxa153.memory", "level" : "ERROR", "message" : "…" }
  ```

- `code` is present only on coded messages.
- How much is written is set by the cache variable `EMB_JSON_LOG_LEVEL` (default `VERBOSE` in the
  presets). It is independent of the console level, so the console can stay quiet while the file
  keeps detail.
- To log from project code, use `emb_log(<level> "<text>" [CODE <code>] [DATA <json-object>])`.

## Resolved matrix: `<build>/emb/targets.json`

`targets.json` is written by `emb_finalize()`. It contains:

| Key | Content |
|---|---|
| `compiler_id`, `compiler_version`, `compiler_path`, `configs` | |
| `layers.<layer-target>` | `compile_options`, `compile_definitions`, `link_options`, `include_directories`, as written; generator expressions such as `$<$<CONFIG:Release>:-Os>` are not evaluated |
| `cores.<core-id>` | `device`, `core`, `cpu`, `fpu`, `dsp`, `trustzone`, `abi`, `file`, `placements` |
| `executables.<name>` | `app`, `core_id`, `placement`, `objects`, `link`, `linker_script`, `linker_template`, `elf` |

CI can use it to list the matrix without parsing CMake output.

Origin: CMSIS-Toolbox `*.cbuild.yml` / `*.cbuild-idx.yml`.

## Other outputs

| Output | How | Origin |
|---|---|---|
| CMake call trace, one JSON object per line | `cmake --preset P --trace-format=json-v1 --trace-redirect=trace.jsonl` (add `--trace-source=cmake/emb/memory.cmake` to limit it to one file) | CMake 3.17 |
| CMake diagnostics as SARIF | `--sarif-output=cmake.sarif` | CMake 4.0 |
| build timing, compiler output and peak memory per compile/link, plus a Google Trace file for ui.perfetto.dev | configure with `-DEMB_INSTRUMENTATION=ON`; after `cmake --build` look in `<build>/.cmake/instrumentation/v1/data/` (`content/`, `index/`, `trace/`) | `cmake_instrumentation()` CMake 4.3, `captureOutput` 4.4, `processMetrics` 4.5 |
| compile database | `compile_commands.json` in each build tree (`CMAKE_EXPORT_COMPILE_COMMANDS` in the base preset) | CMake |
| memory use per region | GNU: printed at link time (`--print-memory-usage`); `.map` next to each `.elf` | GNU ld |
