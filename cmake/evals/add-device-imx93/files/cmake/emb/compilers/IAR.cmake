# emb/compilers/IAR.cmake: IAR C/C++ Compiler for Arm (iccarm + ilinkarm), 9.50 and 9.70.
#
# Origin: option tables and the --cpu modifiers ".no_dsp" then ".no_se" (in that order) are
#         CMSIS-Toolbox IAR.9.32.1.cmake (Open-CMSIS-Pack/devtools); ".no_se" for cores without
#         SAU follows NXP mcuxsdk-core arch/arm/cortexm/core_cm33.cmake (cm33_nodsp_nosau).
# Origin: c99 and c11 add no flag because iccarm only has --c89 besides its default Standard C;
#         CMake Modules/Compiler/IAR-C.cmake does the same.
include_guard(GLOBAL)

set(EMB_LINKER_FAMILY "iar")
set(EMB_LINKER_SCRIPT_EXTENSION "icf")
set(EMB_ABI_ATTRIBUTES cpu fpu dsp trustzone)

set(EMB_OPTIMIZE_VALUES          none  debug balanced size   speed)
set(EMB_OPTIMIZE_FLAGS           "-On" "-On" "-Oh"    "-Ohz" "-Ohs")
set(EMB_DEBUG_INFO_VALUES        ON        OFF)
set(EMB_DEBUG_INFO_FLAGS         "--debug" "")
set(EMB_WARNINGS_VALUES          on    off             all)
set(EMB_WARNINGS_FLAGS           ""    "--no_warnings" "--remarks")
set(EMB_WARNINGS_AS_ERRORS_VALUES ON                      OFF)
set(EMB_WARNINGS_AS_ERRORS_FLAGS  "--warnings_are_errors" "")
set(EMB_LANGUAGE_C_VALUES        c99 c11)
set(EMB_LANGUAGE_C_FLAGS         ""  "")

set(EMB_OWNED_FLAG_REGEX "^-O" "^--debug$" "^-r$" "^--c89$" "^-e$" "^--cpu" "^--fpu" "^--no_warnings$" "^--remarks$" "^--warnings_are_errors$" "^--config" "^--map")
set(EMB_OWNED_FLAG_OWNER "optimize" "debug_info" "debug_info" "language_c" "language_c" "the core's cpu/dsp/trustzone" "the core's fpu" "warnings" "warnings" "warnings_as_errors" "the placement's linker script" "the framework's map file")

function(emb_compiler_cpu out_compile out_link cpu fpu dsp trustzone where)
  if(cpu STREQUAL "cortex-m33")
    set(iar_cpu "Cortex-M33")
    if(NOT dsp)
      string(APPEND iar_cpu ".no_dsp")
    endif()
    if(NOT trustzone)
      string(APPEND iar_cpu ".no_se")
    endif()
  elseif(cpu STREQUAL "cortex-m7")
    if(NOT dsp)
      emb_fatal(E206 "${where}: cpu cortex-m7 always has the DSP extension - set \"dsp\": true")
    endif()
    if(trustzone)
      emb_fatal(E206 "${where}: cpu cortex-m7 has no TrustZone - set \"trustzone\": false")
    endif()
    set(iar_cpu "Cortex-M7")
  else()
    emb_fatal(E206 "${where}: cpu '${cpu}' has no IAR flag mapping - supported: cortex-m33, cortex-m7 (extend emb/compilers/IAR.cmake)")
  endif()
  if(fpu STREQUAL "none")
    set(iar_fpu "none")
  elseif(fpu STREQUAL "fpv5-sp")
    set(iar_fpu "VFPv5_sp")
  elseif(fpu STREQUAL "fpv5-dp")
    if(cpu STREQUAL "cortex-m33")
      emb_fatal(E206 "${where}: cortex-m33 has no double-precision FPU - use \"fpv5-sp\" or \"none\"")
    endif()
    set(iar_fpu "VFPv5_d16")
  endif()
  set(flags "--cpu=${iar_cpu}" "--fpu=${iar_fpu}")
  set(${out_compile} "${flags}" PARENT_SCOPE)
  set(${out_link} "${flags}" PARENT_SCOPE)
endfunction()

function(emb_compiler_linker_script out script)
  set(${out} "--config" "${script}" PARENT_SCOPE)
endfunction()

function(emb_compiler_map out map)
  set(${out} "--map" "${map}" PARENT_SCOPE)
endfunction()

function(emb_compiler_outputs target)
  get_filename_component(bin_dir "${CMAKE_C_COMPILER}" DIRECTORY)
  find_program(EMB_IAR_ELFTOOL ielftool HINTS "${bin_dir}" NO_DEFAULT_PATH)
  if(NOT EMB_IAR_ELFTOOL)
    emb_fatal(E303 "ielftool not found next to ${CMAKE_C_COMPILER}")
  endif()
  add_custom_command(TARGET ${target} POST_BUILD
    COMMAND "${EMB_IAR_ELFTOOL}" --silent --ihex "$<TARGET_FILE:${target}>" "$<TARGET_FILE_DIR:${target}>/$<TARGET_FILE_BASE_NAME:${target}>.hex"
    COMMAND "${EMB_IAR_ELFTOOL}" --silent --bin "$<TARGET_FILE:${target}>" "$<TARGET_FILE_DIR:${target}>/$<TARGET_FILE_BASE_NAME:${target}>.bin"
    VERBATIM)
endfunction()
