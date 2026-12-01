# emb/compiler.cmake: checks the compiler the preset asked for is the one CMake found, then loads
# the matching emb/compilers/<id>.cmake module and checks the module is complete.
#
# Origin: comparing the requested compiler version with the found one follows CMSIS-Toolbox
#         `compiler: GCC@>=13` and its "no compiler registered" errors (ProjMgrWorker.cpp); here
#         the request is an exact version prefix set in the preset.
# Origin: refusing a build directory whose compiler changed follows pico-sdk
#         PICO_PREVIOUS_CMAKE_TOOLCHAIN_FILE and Zephyr zephyr_check_cache.
include_guard(GLOBAL)

set(EMB_COMPILER_VERSION "" CACHE STRING "Compiler version this build tree must use, e.g. 11.4, 9.50, 2022 (set by the preset)")

function(emb_compiler_check)
  list(APPEND CMAKE_MESSAGE_CONTEXT compiler)
  set(id "${CMAKE_C_COMPILER_ID}")
  emb_check_enum(E301 "CMAKE_C_COMPILER_ID (${CMAKE_C_COMPILER})" "${id}" ${EMB_COMPILER_KEYS})

  if(EMB_COMPILER_VERSION STREQUAL "")
    emb_fatal(E302 "EMB_COMPILER_VERSION is not set - the configure preset must set it (found ${id} ${CMAKE_C_COMPILER_VERSION})")
  endif()
  # "9.50" matches 9.50.x, "11.4" matches 11.4.x, "2022" matches 2022.x.y.
  string(REPLACE "." "\\." prefix "${EMB_COMPILER_VERSION}")
  if(NOT CMAKE_C_COMPILER_VERSION MATCHES "^${prefix}(\\.|$)")
    emb_fatal(E302 "found ${id} ${CMAKE_C_COMPILER_VERSION} at ${CMAKE_C_COMPILER} - the preset requires version ${EMB_COMPILER_VERSION}; point the toolchain variable at the right installation")
  endif()

  if(DEFINED CACHE{EMB_PREVIOUS_COMPILER} AND NOT EMB_PREVIOUS_COMPILER STREQUAL "${id} ${CMAKE_C_COMPILER}")
    emb_fatal(E302 "this build directory was configured with ${EMB_PREVIOUS_COMPILER} and now uses ${id} ${CMAKE_C_COMPILER} - delete ${CMAKE_BINARY_DIR} or use a different preset")
  endif()
  set(EMB_PREVIOUS_COMPILER "${id} ${CMAKE_C_COMPILER}" CACHE INTERNAL "compiler of this build tree")
endfunction()

# Run after emb/compilers/<id>.cmake was included (by the emb_setup macro, so its tables land in
# the top-level directory scope that every subdirectory inherits).
function(emb_compiler_check_module)
  list(APPEND CMAKE_MESSAGE_CONTEXT compiler)
  set(id "${CMAKE_C_COMPILER_ID}")
  if(DEFINED EMB_COMPILER_MODULE_INCOMPLETE)
    emb_fatal(E304 "${EMB_COMPILER_MODULE_INCOMPLETE} (see references/compilers.md, \"Adding a compiler\")")
  endif()
  foreach(variable LINKER_FAMILY LINKER_SCRIPT_EXTENSION ABI_ATTRIBUTES OPTIMIZE_VALUES OPTIMIZE_FLAGS
      DEBUG_INFO_VALUES DEBUG_INFO_FLAGS WARNINGS_VALUES WARNINGS_FLAGS WARNINGS_AS_ERRORS_VALUES
      WARNINGS_AS_ERRORS_FLAGS LANGUAGE_C_VALUES LANGUAGE_C_FLAGS OWNED_FLAG_REGEX OWNED_FLAG_OWNER)
    if(NOT DEFINED EMB_${variable})
      emb_fatal(E304 "${EMB_DIR}/compilers/${id}.cmake does not set EMB_${variable}")
    endif()
  endforeach()
  foreach(table OPTIMIZE DEBUG_INFO WARNINGS WARNINGS_AS_ERRORS LANGUAGE_C OWNED_FLAG)
    if(table STREQUAL "OWNED_FLAG")
      list(LENGTH EMB_OWNED_FLAG_REGEX values)
      list(LENGTH EMB_OWNED_FLAG_OWNER flags)
    else()
      list(LENGTH EMB_${table}_VALUES values)
      list(LENGTH EMB_${table}_FLAGS flags)
    endif()
    if(NOT values EQUAL flags)
      emb_fatal(E304 "${EMB_DIR}/compilers/${id}.cmake: the ${table} tables have ${values} values but ${flags} flag entries")
    endif()
  endforeach()
  foreach(function emb_compiler_cpu emb_compiler_linker_script emb_compiler_map emb_compiler_outputs)
    if(NOT COMMAND ${function})
      emb_fatal(E304 "${EMB_DIR}/compilers/${id}.cmake does not define ${function}()")
    endif()
  endforeach()
  emb_log(STATUS "compiler ${id} ${CMAKE_C_COMPILER_VERSION} (${CMAKE_C_COMPILER}), linker family ${EMB_LINKER_FAMILY}")

endfunction()
