# JSON configuration (schema_version 1)

General rules:
- Every key not listed here is an error (E105). The exceptions are `$schema`, `$comment` and
  `$origin`, which are ignored by the reader. Use `$comment` for notes and `$origin` for where
  vendor data came from.
- CMake keeps object members sorted by name, so generated output (MEMORY blocks, header lines) is
  in alphabetical order.
- Hex values are strings, `"0x"` followed by 1 to 8 hex digits. No `_` separators and no
  decimals. Origins and lengths must be multiples of 4.

## config/project.json

| Key | Type | Required | Meaning |
|---|---|---|---|
| `schema_version` | number `1` | yes | E106 otherwise |
| `language_c` | `c99` \| `c11` | yes | IAR adds no flag for either (it compiles Standard C) |
| `warnings` | `on` \| `off` \| `all` | yes | `all`: GNU `-Wall`, IAR `--remarks` |
| `warnings_as_errors` | bool | yes | GNU `-Werror`, IAR `--warnings_are_errors` |
| `build_types` | object | yes | keys must equal the preset's `CMAKE_CONFIGURATION_TYPES` (E401) |
| `build_types.<T>.optimize` | `none` \| `debug` \| `balanced` \| `size` \| `speed` | yes | per-compiler table |
| `build_types.<T>.debug_info` | bool | yes | GNU `-g3`/`-g0`, IAR `--debug` |
| `build_types.<T>.defines` | string[] | no | e.g. `["NDEBUG"]` |
| `build_types.<T>.flags` | flags object | no | raw flags for this build type only |
| `defines` | string[] | no | every target |
| `flags` | flags object | no | raw flags for every target |
| `devices` | string[] | yes | file names (without `.json`) in `config/devices/` |
| `apps` | object | yes | one entry per `emb_add_executable` (E405 both ways) |
| `apps.<app>.for` | string[] | yes | patterns over `<core-id>_<placement>`, e.g. `["*"]`, `["mcxn947_*_flash"]` |
| `apps.<app>.not_for` | string[] | no | removed after `for` |

**Flags object:**

```json
{"GNU": {"compile": [], "link": []}, "IAR": {"compile": [], "link": []}, "GHS": {"compile": [], "link": []}}
```

- Every key is optional. Only the current compiler's entry is applied.
- A flag that sets a named option fails with E501. The owned patterns are listed in
  `cmake/emb/compilers/<ID>.cmake` (`EMB_OWNED_FLAG_REGEX`).

## config/devices/\<device\>.json

| Key | Type | Required | Meaning |
|---|---|---|---|
| `schema_version` | `1` | yes | |
| `name` | string | yes | must equal the file name (E107); lower-case letters and digits |
| `defines` | string[] | no | every core of the device |
| `flags` | flags object | no | every core of the device |
| `cores.<core>` | object | yes | core name: lower-case letters and digits (`cm33`, `cm33c0`, `cm7`) |
| `cores.<core>.cpu` | `cortex-m33` \| `cortex-m7` | yes | add more in compiler modules |
| `cores.<core>.fpu` | `none` \| `fpv5-sp` \| `fpv5-dp` | yes | from `__FPU_PRESENT` and the FPU type; fpv5-dp is M7 only (E206) |
| `cores.<core>.dsp` | bool | yes | `__DSP_PRESENT`; always true on M7 (E206) |
| `cores.<core>.trustzone` | bool | yes | `__SAUREGION_PRESENT`; IAR emits `.no_se` when false |
| `cores.<core>.defines` | string[] | no | e.g. `CPU_MCXN947VDF_cm33_core0` |
| `cores.<core>.flags` | flags object | no | |
| `cores.<core>.memories.<m>` | `{origin, length, access}` | yes | physical ranges; `access` is `rx`, `rw` or `rwx`; no two may overlap (E202) |
| `cores.<core>.placements.<p>` | object | yes | one per memory layout (vendor linker script) |
| `….template` | string | yes | `linker/<family>/<template>.<ext>.in` must exist (E208) |
| `….regions.<r>` | `{origin, length}` | yes | each region inside exactly one memory (E203); regions of a placement never overlap (E202) |
| `….vectors` / `text` / `data` | region name | yes | vectors and text in an x memory, data in a w memory (E205) |
| `….stack_size` / `heap_size` | hex | yes | |

The core id is `<device>_<core>` (e.g. `mcxn947_cm33c1`). The ABI key is derived:
- `cm33`/`cm7`;
- then `_dsp` or `_nodsp`;
- then `_nofp`, `_fpv5sp` or `_fpv5dp`;
- then, for IAR only, `_se` or `_nose`.

## Transcribing a vendor (NXP MCUXpresso SDK) device

- **Placements:** from `mcux-devices-<family>/<DEVICE>/gcc/<DEVICE>[_<core>]_flash.ld` and
  `_ram.ld`.
  - Copy **every** `MEMORY` line into `regions`, verbatim, including reserved areas the
    placement does not use (suspend RAM, resource tables, another core's image slot, USB RAM).
    They cost nothing, keep the generated script comparable with the vendor's, and let
    vendor-specific sections be added to a template by region name.
  - Where the SDK uses expressions (`DEFINED(__use_shmem__) ? … : 0`), take the default branch.
    Leave out a region whose default length is 0, or that exists only under an option (for
    example `m_flash_config` for QSPI XIP), and name each left-out region in `$origin`.
  - `HEAP_SIZE` and `STACK_SIZE` give `heap_size` and `stack_size`.
- **Memories:** the physical memories are the smallest ranges containing those regions, unless
  the reference manual gives the real sizes.
- **Core attributes:**
  - From `<DEVICE>[_<core>]_COMMON.h`: `__FPU_PRESENT` gives `fpu` (`none` when 0),
    `__DSP_PRESENT` gives `dsp`, and `__SAUREGION_PRESENT` gives `trustzone`.
  - From `Kconfig.chip`: the FPU type (`fpv5_sp`, `fpv5_dp`).
- **Defines:** mcuxsdk-core `arch/arm/cortexm/cpu_define.cmake` gives
  `CPU_<PART><core suffix>` and `<DEVICE><core suffix>_SERIES`.
- **Provenance:** write the repository, commit and files into `$origin`.
- **Facts from the bundled scaffold** (all from NXP files at the commits in each `$origin`):
  - MCXA153 and MCXN947 core 1 have no FPU and no DSP.
  - i.MX93 Cortex-M33 has only a RAM (TCM) placement.
  - The SDK has no linker script for the i.MX95 Cortex-M33.
