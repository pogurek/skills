# Toolchain file: GNU Arm Embedded (arm-none-eabi-gcc).
# Only the compiler and tools; CPU, FPU and every other flag come from the emb layers per target,
# so one build tree can hold every core.
#
# Origin: a toolchain file without CPU or application flags follows NXP mcuxsdk-core
#         cmake/toolchain/armgcc.cmake and pico-sdk cmake/preload/toolchains.
# Origin: CMAKE_TRY_COMPILE_TARGET_TYPE STATIC_LIBRARY so the compiler check needs no linker script
#         (CMake documentation of that variable).
# Origin: locating the installation through a per-version environment variable follows
#         CMSIS-Toolbox <ID>_TOOLCHAIN_<major>_<minor>_<patch> registration.
set(CMAKE_SYSTEM_NAME Generic)
set(CMAKE_SYSTEM_PROCESSOR arm)
set(CMAKE_TRY_COMPILE_TARGET_TYPE STATIC_LIBRARY)
list(APPEND CMAKE_TRY_COMPILE_PLATFORM_VARIABLES EMB_COMPILER_VERSION)

if(NOT EMB_COMPILER_VERSION)
  message(FATAL_ERROR "[emb:E302] EMB_COMPILER_VERSION is not set - the configure preset must set it (e.g. 11.4)")
endif()
string(REPLACE "." "_" version_suffix "${EMB_COMPILER_VERSION}")
set(variable "EMB_TOOLCHAIN_GCC_${version_suffix}")
if(NOT DEFINED ENV{${variable}})
  message(FATAL_ERROR "[emb:E303] environment variable ${variable} is not set - set it to the bin directory of arm-none-eabi-gcc ${EMB_COMPILER_VERSION}")
endif()
cmake_path(SET bin_dir NORMALIZE "$ENV{${variable}}")
if(CMAKE_HOST_WIN32)
  set(exe ".exe")
else()
  set(exe "")
endif()
foreach(tool gcc objcopy size)
  if(NOT EXISTS "${bin_dir}/arm-none-eabi-${tool}${exe}")
    message(FATAL_ERROR "[emb:E303] ${bin_dir}/arm-none-eabi-${tool}${exe} not found (from ${variable}=$ENV{${variable}})")
  endif()
endforeach()

set(CMAKE_C_COMPILER "${bin_dir}/arm-none-eabi-gcc${exe}")
set(CMAKE_ASM_COMPILER "${bin_dir}/arm-none-eabi-gcc${exe}")
set(CMAKE_OBJCOPY "${bin_dir}/arm-none-eabi-objcopy${exe}" CACHE FILEPATH "objcopy")
set(CMAKE_SIZE "${bin_dir}/arm-none-eabi-size${exe}" CACHE FILEPATH "size")

set(CMAKE_FIND_ROOT_PATH_MODE_PROGRAM NEVER)
set(CMAKE_FIND_ROOT_PATH_MODE_LIBRARY ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_INCLUDE ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_PACKAGE ONLY)
