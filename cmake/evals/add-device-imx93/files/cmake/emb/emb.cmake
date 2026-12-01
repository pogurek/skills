# emb/emb.cmake: entry point of the embedded build framework. Include it after project(), then:
#
#   emb_setup(CONFIG config/project.json)   # compiler check, JSON config, layers, linker scripts
#   add_subdirectory(...)                    # emb_add_library / emb_add_executable / emb_target_sources
#   emb_finalize()                           # resolve LINK, group targets, targets.json
#
# Verbosity: cmake --log-level=VERBOSE|DEBUG|TRACE [--log-context]; the JSON log level is the cache
# variable EMB_JSON_LOG_LEVEL. See references/logging.md in the cmake skill.
include_guard(GLOBAL)
cmake_minimum_required(VERSION 4.5)

set(EMB_DIR "${CMAKE_CURRENT_LIST_DIR}" CACHE INTERNAL "directory of the emb framework")
set(EMB_FRAMEWORK_VERSION 1 CACHE INTERNAL "emb framework version")

include("${EMB_DIR}/log.cmake")
include("${EMB_DIR}/check.cmake")
include("${EMB_DIR}/json.cmake")
include("${EMB_DIR}/compiler.cmake")
include("${EMB_DIR}/config.cmake")
include("${EMB_DIR}/memory.cmake")
include("${EMB_DIR}/targets.cmake")
include("${EMB_DIR}/report.cmake")

# A macro, so that the compiler module's tables are set in the calling (top-level) directory
# scope, which every add_subdirectory() inherits.
macro(emb_setup)
  _emb_setup_begin(${ARGN})
  include("${EMB_DIR}/compilers/${CMAKE_C_COMPILER_ID}.cmake")
  _emb_setup_end()
endmacro()

function(_emb_setup_begin)
  cmake_parse_arguments(PARSE_ARGV 0 arg "" "CONFIG" "")
  if(NOT CMAKE_CURRENT_SOURCE_DIR STREQUAL CMAKE_SOURCE_DIR)
    message(FATAL_ERROR "[emb:E503] emb_setup() must be called from the top-level CMakeLists.txt, not ${CMAKE_CURRENT_SOURCE_DIR}")
  endif()
  get_property(done GLOBAL PROPERTY EMB_SETUP_DONE)
  if(done)
    message(FATAL_ERROR "[emb:E503] emb_setup() was called twice")
  endif()
  emb_log_init()
  list(APPEND CMAKE_MESSAGE_CONTEXT emb)
  emb_check_parsed(emb_setup arg REQUIRED CONFIG)
  cmake_path(ABSOLUTE_PATH arg_CONFIG BASE_DIRECTORY "${CMAKE_SOURCE_DIR}" NORMALIZE OUTPUT_VARIABLE config)
  set_property(GLOBAL PROPERTY EMB_SETUP_CONFIG "${config}")
  emb_log(STATUS "emb framework ${EMB_FRAMEWORK_VERSION}, CMake ${CMAKE_VERSION}, generator ${CMAKE_GENERATOR}")
  emb_compiler_check()
  _emb_instrumentation()
endfunction()

# Build-time JSON: one snippet per compile, link and custom command (duration, output, peak memory)
# and a Google Trace file (open in https://ui.perfetto.dev) under
# <build>/.cmake/instrumentation/v1/data/ after every `cmake --build`.
# Origin: cmake_instrumentation() (CMake 4.3), captureOutput (4.4), processMetrics (4.5).
option(EMB_INSTRUMENTATION "Record build timing and output as JSON (cmake-instrumentation(7))" OFF)
function(_emb_instrumentation)
  if(NOT EMB_INSTRUMENTATION)
    return()
  endif()
  cmake_instrumentation(
    API_VERSION 1
    DATA_VERSION 1.2
    HOOKS postCMakeBuild
    OPTIONS staticSystemInformation captureOutput processMetrics trace)
  emb_log(STATUS "instrumentation on: ${CMAKE_BINARY_DIR}/.cmake/instrumentation/v1/data")
endfunction()

function(_emb_setup_end)
  list(APPEND CMAKE_MESSAGE_CONTEXT emb)
  emb_compiler_check_module()
  get_property(config GLOBAL PROPERTY EMB_SETUP_CONFIG)
  emb_load_project("${config}")
  set_property(GLOBAL PROPERTY EMB_SETUP_DONE TRUE)
  cmake_language(DEFER DIRECTORY "${CMAKE_SOURCE_DIR}" CALL _emb_check_finalized)
endfunction()

function(emb_finalize)
  list(APPEND CMAKE_MESSAGE_CONTEXT emb)
  _emb_require_setup(emb_finalize)
  if(NOT CMAKE_CURRENT_SOURCE_DIR STREQUAL CMAKE_SOURCE_DIR)
    emb_fatal(E503 "emb_finalize() must be called from the top-level CMakeLists.txt, not ${CMAKE_CURRENT_SOURCE_DIR}")
  endif()
  emb_targets_finalize()
  emb_report_write()
  set_property(GLOBAL PROPERTY EMB_FINALIZE_DONE TRUE)
endfunction()

function(_emb_check_finalized)
  get_property(finished GLOBAL PROPERTY EMB_FINALIZE_DONE)
  if(NOT finished)
    emb_fatal(E503 "emb_finalize() was not called - add it as the last line of the top-level CMakeLists.txt")
  endif()
endfunction()
