# emb/compilers/GNU.cmake: GNU Arm Embedded (arm-none-eabi-gcc).
# A compiler module maps the framework's named options to this compiler's flags. Each module
# defines the same variables and functions; emb/compiler.cmake checks that they are all there.
#
# Origin: parallel *_VALUES / *_FLAGS tables and the option values (none, debug, balanced, size,
#         speed; on, off, all) are CMSIS-Toolbox GCC.10.3.1.cmake (Open-CMSIS-Pack/devtools).
# Origin: "+nodsp", "-mfloat-abi=soft" for cores without FPU and fpv5-sp-d16 / fpv5-d16 are NXP
#         mcuxsdk-core arch/arm/cortexm/core_cm33.cmake, core_no_fpu.cmake, core_fpv5_*.cmake.
include_guard(GLOBAL)

set(EMB_LINKER_FAMILY "gnu")
set(EMB_LINKER_SCRIPT_EXTENSION "ld")
# Core attributes that change this compiler's flags; the ABI key is built from these only.
set(EMB_ABI_ATTRIBUTES cpu fpu dsp)

set(EMB_OPTIMIZE_VALUES          none  debug balanced size speed)
set(EMB_OPTIMIZE_FLAGS           "-O0" "-Og" "-O2"   "-Os" "-O3")
set(EMB_DEBUG_INFO_VALUES        ON    OFF)
set(EMB_DEBUG_INFO_FLAGS         "-g3" "-g0")
set(EMB_WARNINGS_VALUES          on    off   all)
set(EMB_WARNINGS_FLAGS           ""    "-w"  "-Wall")
set(EMB_WARNINGS_AS_ERRORS_VALUES ON         OFF)
set(EMB_WARNINGS_AS_ERRORS_FLAGS  "-Werror"  "")
set(EMB_LANGUAGE_C_VALUES        c99         c11)
set(EMB_LANGUAGE_C_FLAGS         "-std=c99"  "-std=c11")

# Raw flags in the JSON layers may not set what a named option owns. Each regex is paired with
# the option that owns it.
set(EMB_OWNED_FLAG_REGEX "^-O" "^-g" "^-std=" "^-mcpu=" "^-march=" "^-mfpu=" "^-mfloat-abi=" "^-mthumb$" "^-w$" "^-Wall$" "^-Werror$" "^-T" "^-Wl,-T" "^-Wl,-Map")
set(EMB_OWNED_FLAG_OWNER "optimize" "debug_info" "language_c" "the core's cpu/dsp" "the core's cpu" "the core's fpu" "the core's fpu" "the core's cpu" "warnings" "warnings" "warnings_as_errors" "the placement's linker script" "the placement's linker script" "the framework's map file")

# emb_compiler_cpu(<out-compile> <out-link> <cpu> <fpu> <dsp> <trustzone> <where>)
function(emb_compiler_cpu out_compile out_link cpu fpu dsp trustzone where)
  if(cpu STREQUAL "cortex-m33")
    set(mcpu "-mcpu=cortex-m33")
    if(NOT dsp)
      string(APPEND mcpu "+nodsp")
    endif()
  elseif(cpu STREQUAL "cortex-m7")
    if(NOT dsp)
      emb_fatal(E206 "${where}: cpu cortex-m7 always has the DSP extension - set \"dsp\": true")
    endif()
    set(mcpu "-mcpu=cortex-m7")
  else()
    emb_fatal(E206 "${where}: cpu '${cpu}' has no GNU flag mapping - supported: cortex-m33, cortex-m7 (extend emb/compilers/GNU.cmake)")
  endif()
  if(fpu STREQUAL "none")
    string(APPEND mcpu "+nofp")
    set(flags "${mcpu}" "-mthumb" "-mfloat-abi=soft")
  elseif(fpu STREQUAL "fpv5-sp")
    set(flags "${mcpu}" "-mthumb" "-mfpu=fpv5-sp-d16" "-mfloat-abi=hard")
  elseif(fpu STREQUAL "fpv5-dp")
    if(cpu STREQUAL "cortex-m33")
      emb_fatal(E206 "${where}: cortex-m33 has no double-precision FPU - use \"fpv5-sp\" or \"none\"")
    endif()
    set(flags "${mcpu}" "-mthumb" "-mfpu=fpv5-d16" "-mfloat-abi=hard")
  endif()
  # The same flags go to the linker so it picks the matching multilib runtime.
  set(${out_compile} "${flags}" PARENT_SCOPE)
  set(${out_link} "${flags}" PARENT_SCOPE)
endfunction()

function(emb_compiler_linker_script out script)
  set(${out} "-T${script}" PARENT_SCOPE)
endfunction()

function(emb_compiler_map out map)
  set(${out} "-Wl,-Map=${map}" "-Wl,--print-memory-usage" PARENT_SCOPE)
endfunction()

# emb_compiler_outputs(<target>): .hex and .bin next to the .elf after every link.
# Origin: pico-sdk pico_add_extra_outputs, NXP mcux_convert_binary.
function(emb_compiler_outputs target)
  if(NOT CMAKE_OBJCOPY)
    emb_fatal(E303 "CMAKE_OBJCOPY is not set - the GNU toolchain file must find arm-none-eabi-objcopy")
  endif()
  add_custom_command(TARGET ${target} POST_BUILD
    COMMAND "${CMAKE_OBJCOPY}" -O ihex "$<TARGET_FILE:${target}>" "$<TARGET_FILE_DIR:${target}>/$<TARGET_FILE_BASE_NAME:${target}>.hex"
    COMMAND "${CMAKE_OBJCOPY}" -O binary "$<TARGET_FILE:${target}>" "$<TARGET_FILE_DIR:${target}>/$<TARGET_FILE_BASE_NAME:${target}>.bin"
    VERBATIM)
endfunction()
