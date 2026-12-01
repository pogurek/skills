# emb error codes

Every message has the form `[emb:<code>] <where>: <what is wrong> - <what is expected>`.

- `<where>` is the JSON file with its JSON path, the template file, or the function call.
- The message adds "did you mean: …" when a near match exists.
- The same error is the last line of `<build>/emb/log.jsonl` (`"level": "ERROR"`, `"code"`).

To add a code:
1. Append it to `EMB_ERROR_CODES` in `cmake/emb/log.cmake`; `emb_fatal()` rejects unknown codes.
2. Add a row here.
3. Add a case to `tests/negative.cmake`.

| Code | Raised when |
|---|---|
| E101 | a JSON file does not exist |
| E102 | a file is not valid JSON, or its top level is not an object |
| E103 | a required key is missing, or a required list or object is empty |
| E104 | a value has the wrong type, is not an allowed value, or is malformed hex |
| E105 | an object has a key that is not allowed |
| E106 | `schema_version` is not the number this framework reads |
| E107 | a device file name does not match its `name`, a device or core name is malformed, or a core id appears twice |
| E201 | a memory or region has length 0 or ends beyond 0xFFFFFFFF |
| E202 | two memories of a core, or two regions of a placement, overlap |
| E203 | a region is not inside any memory of its core |
| E204 | (reserved) |
| E205 | a placement role (`vectors`, `text`, `data`) names an unknown region, or one in a memory with the wrong access |
| E206 | a cpu/fpu/dsp/trustzone combination the compiler module does not support |
| E207 | an origin or length is not a multiple of 4 |
| E208 | a linker template is missing or uses an unknown `@…@` placeholder |
| E301 | `CMAKE_C_COMPILER_ID` is not GNU, IAR or GHS |
| E302 | `EMB_COMPILER_VERSION` is missing or does not match the found compiler, or the build tree was configured with another compiler |
| E303 | the toolchain environment variable is not set, or a tool (compiler, objcopy, ielftool) is missing |
| E304 | a compiler module lacks a variable or function, its tables differ in length, or it is still an empty template (`EMB_COMPILER_MODULE_INCOMPLETE`, e.g. GHS) |
| E401 | the configurations in the preset and `build_types` disagree |
| E402 | a `LINK` or `emb_target_sources NAME` names an unknown library |
| E403 | layer rule broken: an ABI library links a device library, or `emb_target_sources` is used on an ABI library |
| E404 | a linked library has no instance for a core (filtered by FOR/NOT_FOR) |
| E405 | an app is declared in CMake but not in `apps`, or the other way round |
| E406 | a `for`/`not_for`/`FOR`/`NOT_FOR` pattern matches nothing |
| E407 | the filters leave no combination (app) or no core (library) |
| E408 | a library or app name is malformed, reserved (starts with `all` or `emb`) or already used, or two names produce the same target name |
| E501 | a raw flag sets a named option, or `CMAKE_C_FLAGS`/`CMAKE_EXE_LINKER_FLAGS` is not empty |
| E502 | a source file does not exist |
| E503 | `emb_setup`/`emb_finalize` called in the wrong place, twice, or not at all |
| E601 | internal misuse of a framework function (bad level, type or code) |
| E602 | unknown arguments, or a misspelled keyword |
| E603 | a keyword without a value |
| E604 | a required argument is missing |

Directory-scope commands are reported by CMake itself, not with an emb code: the
`CMD_NON_TARGET_DIRECTIVE` diagnostic names the command and the line.
