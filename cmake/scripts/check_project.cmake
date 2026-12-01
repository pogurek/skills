# check_project.cmake: static review of an embedded CMake project against the cmake skill's rules.
#
#   cmake -DPROJECT=<project-root> [-DJSON=<findings.json>] [-DEXCLUDE=<dir;dir>] -P check_project.cmake
#
# Prints one line per finding, `<file>:<line>: <rule> <message>`, sorted by file and line, then a
# summary. With JSON, also writes {"findings": [{"file","line","rule","message"}...]}.
# Exits non-zero when there are findings. Pure CMake: no Python.
# Vendor and build directories are skipped: build, out, _deps, .git, sdk, vendor, third_party,
# thirdparty, external, plus every directory named in EXCLUDE (relative to PROJECT).
cmake_minimum_required(VERSION 4.5)
if(NOT PROJECT)
  message(FATAL_ERROR "usage: cmake -DPROJECT=<project-root> [-DJSON=<file>] -P check_project.cmake")
endif()
cmake_path(ABSOLUTE_PATH PROJECT NORMALIZE OUTPUT_VARIABLE root)
string(REGEX REPLACE "/$" "" root "${root}")
if(NOT EXISTS "${root}/CMakeLists.txt")
  message(FATAL_ERROR "${root}/CMakeLists.txt not found")
endif()

set(findings "")

# _finding(<file> <line> <rule> <message>)
macro(_finding file line rule text)
  set(_path "${file}")
  cmake_path(RELATIVE_PATH _path BASE_DIRECTORY "${root}" OUTPUT_VARIABLE _relative)
  string(REPLACE ";" "," _text "${text}")
  list(APPEND findings "${_relative}|${line}|${rule}|${_text}")
endmacro()

file(GLOB_RECURSE cmake_files LIST_DIRECTORIES false
  "${root}/CMakeLists.txt" "${root}/*/CMakeLists.txt" "${root}/*.cmake")
set(skipped build out _deps .git sdk vendor third_party thirdparty external ${EXCLUDE})
list(TRANSFORM skipped REPLACE "([][.+*^$(){}|\\\\])" "\\\\\\1")
list(JOIN skipped "|" skipped_regex)
set(skipped_regex "^${root}/(.*/)?(${skipped_regex})/")
list(FILTER cmake_files EXCLUDE REGEX "${skipped_regex}")
list(FILTER cmake_files EXCLUDE REGEX "/CMakeFiles/")
list(SORT cmake_files)

set(directory_commands add_compile_options add_compile_definitions add_definitions include_directories
  link_libraries link_directories add_link_options remove_definitions)

foreach(file IN LISTS cmake_files)
  file(STRINGS "${file}" lines)
  cmake_path(GET file FILENAME name)
  set(is_toolchain FALSE)
  file(READ "${file}" content)
  # A toolchain file is recognised by its path or by setting CMAKE_SYSTEM_NAME.
  if(file MATCHES "/toolchains?/" OR name MATCHES "toolchain" OR content MATCHES "set[ \t]*\\([ \t]*CMAKE_SYSTEM_NAME")
    set(is_toolchain TRUE)
  endif()
  set(number 0)
  set(has_link_script FALSE)
  set(has_link_depends FALSE)
  foreach(line IN LISTS lines)
    math(EXPR number "${number} + 1")
    # Drop a trailing comment (good enough for review: '#' inside strings is rare in build code).
    string(REGEX REPLACE "^([^\"#]*(\"[^\"]*\"[^\"#]*)*)#.*$" "\\1" code "${line}")
    string(STRIP "${code}" code)
    if(code STREQUAL "")
      continue()
    endif()
    string(TOLOWER "${code}" lower)

    # R01: the minimum CMake version.
    if(lower MATCHES "^cmake_minimum_required[ \t]*\\([ \t]*version[ \t]+([0-9.]+)")
      if(CMAKE_MATCH_1 VERSION_LESS 4.5)
        _finding("${file}" ${number} R01 "cmake_minimum_required(VERSION ${CMAKE_MATCH_1}) - require 4.5 so presets v13, cmake_diagnostic() and CMD_NON_TARGET_DIRECTIVE are available")
      endif()
    endif()

    # R02: directory-scope commands bypass the per-target flag layers.
    foreach(command IN LISTS directory_commands)
      if(lower MATCHES "^${command}[ \t]*\\(")
        _finding("${file}" ${number} R02 "${command}() sets flags for every target in the directory - use target_* on a layer or library target (CMake 4.5 CMD_NON_TARGET_DIRECTIVE)")
      endif()
    endforeach()

    # R03: global flag variables outside toolchain files.
    if(NOT is_toolchain AND code MATCHES "(set|string)[ \t]*\\([ \t]*(APPEND[ \t]+)?(CMAKE_(C|CXX|ASM)_FLAGS[A-Z_]*|CMAKE_(EXE|SHARED|STATIC|MODULE)_LINKER_FLAGS[A-Z_]*)[ \t\")]")
      _finding("${file}" ${number} R03 "${CMAKE_MATCH_3} is global - put the flag on a target or flag layer")
    endif()

    # R04: CPU/FPU flags in a toolchain file tie the build tree to one core.
    if(is_toolchain AND code MATCHES "(-mcpu=|-mfpu=|-mfloat-abi=|--cpu[= ]|--fpu[= ]|-cpu=|-fpu=)")
      _finding("${file}" ${number} R04 "CPU/FPU flag in a toolchain file - one build tree could then hold only one core; set it per target (ABI layer)")
    endif()
    if(is_toolchain AND code MATCHES "CMAKE_(C|ASM)_FLAGS(_INIT)?[ \t\"]")
      _finding("${file}" ${number} R04 "toolchain file sets ${CMAKE_MATCH_0}- keep toolchain files to compiler and tool locations")
    endif()

    # R05: globbing for sources (a toolchain file may glob for an installation directory).
    if(NOT is_toolchain AND lower MATCHES "^file[ \t]*\\([ \t]*glob(_recurse)?[ \t]")
      _finding("${file}" ${number} R05 "file(GLOB) for sources - list sources explicitly so adding a file is a reviewed change (CMake file(GLOB) documentation)")
    endif()

    # R06/R07: settings that belong in presets.
    if(code MATCHES "set[ \t]*\\([ \t]*CMAKE_BUILD_TYPE[ \t]")
      _finding("${file}" ${number} R06 "CMAKE_BUILD_TYPE set in CMake code - build types come from the preset (Ninja Multi-Config: CMAKE_CONFIGURATION_TYPES)")
    endif()
    if(code MATCHES "set[ \t]*\\([ \t]*CMAKE_TOOLCHAIN_FILE[ \t]")
      _finding("${file}" ${number} R07 "CMAKE_TOOLCHAIN_FILE set in CMake code - choose the toolchain in the configure preset (toolchainFile)")
    endif()
    if(code MATCHES "set[ \t]*\\([ \t]*CMAKE_C_COMPILER[ \t]" AND NOT is_toolchain)
      _finding("${file}" ${number} R07 "CMAKE_C_COMPILER set outside a toolchain file")
    endif()

    # R08 bookkeeping: a linker script on the link line needs LINK_DEPENDS to relink on change.
    if(code MATCHES "(-T[ \t\"/A-Za-z]|-T\\$|--config[ \t]|-Wl,-T)")
      set(has_link_script TRUE)
      set(link_script_line ${number})
    endif()
    if(code MATCHES "LINK_DEPENDS")
      set(has_link_depends TRUE)
    endif()

    # R09: macros leak variables into the caller; functions do not.
    if(lower MATCHES "^macro[ \t]*\\(" AND NOT file MATCHES "/cmake/emb/")
      _finding("${file}" ${number} R09 "macro() - use function() so variables do not leak into the caller's scope")
    endif()
  endforeach()
  if(has_link_script AND NOT has_link_depends AND NOT file MATCHES "/cmake/emb/")
    _finding("${file}" ${link_script_line} R08 "linker script on the link line without LINK_DEPENDS - editing the script will not relink")
  endif()

  # R10: modules without include_guard().
  if(name MATCHES "\\.cmake$" AND NOT is_toolchain AND NOT file MATCHES "Presets")
    if(NOT content MATCHES "include_guard")
      _finding("${file}" 1 R10 "module without include_guard() - including it twice re-runs its commands")
    endif()
  endif()
endforeach()

# R11: presets.
if(NOT EXISTS "${root}/CMakePresets.json")
  _finding("${root}/CMakeLists.txt" 1 R11 "no CMakePresets.json - one configure preset per compiler is the entry point for every build")
else()
  file(READ "${root}/CMakePresets.json" presets)
  string(JSON version ERROR_VARIABLE error GET "${presets}" version)
  if(error)
    _finding("${root}/CMakePresets.json" 1 R11 "not valid JSON: ${error}")
  elseif(version LESS 13)
    _finding("${root}/CMakePresets.json" 1 R11 "presets version ${version} - use 13 (CMake 4.5: errors.nonTargetDirective and the configurePresetName macro)")
  endif()
endif()

# R12: memory values belong in the device JSON, not in linker scripts.
file(GLOB_RECURSE scripts LIST_DIRECTORIES false "${root}/*.ld" "${root}/*.icf" "${root}/*.ld.in" "${root}/*.icf.in")
list(FILTER scripts EXCLUDE REGEX "${skipped_regex}")
list(SORT scripts)
foreach(script IN LISTS scripts)
  file(STRINGS "${script}" lines)
  set(number 0)
  foreach(line IN LISTS lines)
    math(EXPR number "${number} + 1")
    if(line MATCHES "(ORIGIN[ \t]*=[ \t]*0x[0-9A-Fa-f]+|from[ \t]+0x[0-9A-Fa-f]+)")
      _finding("${script}" ${number} R12 "hard-coded memory address in a linker script - take memory values from config/devices/<device>.json through a template")
      break()
    endif()
  endforeach()
endforeach()

# Report.
list(SORT findings COMPARE NATURAL)
list(LENGTH findings count)
set(json "[]")
set(index 0)
foreach(item IN LISTS findings)
  string(REPLACE "|" ";" fields "${item}")
  list(GET fields 0 path)
  list(GET fields 1 line)
  list(GET fields 2 rule)
  list(GET fields 3 text)
  message("${path}:${line}: ${rule} ${text}")
  string(JSON encoded_path STRING_ENCODE "${path}")
  string(JSON encoded_rule STRING_ENCODE "${rule}")
  string(JSON encoded_text STRING_ENCODE "${text}")
  string(JSON json SET "${json}" ${index} "{\"file\": ${encoded_path}, \"line\": ${line}, \"rule\": ${encoded_rule}, \"message\": ${encoded_text}}")
  math(EXPR index "${index} + 1")
endforeach()
if(JSON)
  string(JSON document SET "{}" findings "${json}")
  file(WRITE "${JSON}" "${document}\n")
endif()
if(count GREATER 0)
  message(FATAL_ERROR "${count} findings")
endif()
message("no findings")
