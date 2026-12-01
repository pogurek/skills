# Toolchain file: IAR C/C++ Compiler for Arm (iccarm, ilinkarm, iarchive, ielftool).
# Only the compiler and tools; CPU, FPU and every other flag come from the emb layers per target.
#
# Origin: IAR's own CMake tutorial (github.com/iarsystems/cmake-tutorial) sets only the compiler
#         and passes --cpu to compile and link options per target; CMake supports IAR with Ninja.
# Origin: environment-variable registration per version follows CMSIS-Toolbox.
set(CMAKE_SYSTEM_NAME Generic)
set(CMAKE_SYSTEM_PROCESSOR arm)
set(CMAKE_TRY_COMPILE_TARGET_TYPE STATIC_LIBRARY)
list(APPEND CMAKE_TRY_COMPILE_PLATFORM_VARIABLES EMB_COMPILER_VERSION)

if(NOT EMB_COMPILER_VERSION)
  message(FATAL_ERROR "[emb:E302] EMB_COMPILER_VERSION is not set - the configure preset must set it (e.g. 9.50)")
endif()
string(REPLACE "." "_" version_suffix "${EMB_COMPILER_VERSION}")
set(variable "EMB_TOOLCHAIN_IAR_${version_suffix}")
if(NOT DEFINED ENV{${variable}})
  message(FATAL_ERROR "[emb:E303] environment variable ${variable} is not set - set it to the arm/bin directory of IAR EWARM ${EMB_COMPILER_VERSION}")
endif()
cmake_path(SET bin_dir NORMALIZE "$ENV{${variable}}")
if(CMAKE_HOST_WIN32)
  set(exe ".exe")
else()
  set(exe "")
endif()
foreach(tool iccarm iasmarm ilinkarm iarchive ielftool)
  if(NOT EXISTS "${bin_dir}/${tool}${exe}")
    message(FATAL_ERROR "[emb:E303] ${bin_dir}/${tool}${exe} not found (from ${variable}=$ENV{${variable}})")
  endif()
endforeach()

set(CMAKE_C_COMPILER "${bin_dir}/iccarm${exe}")
set(CMAKE_ASM_COMPILER "${bin_dir}/iasmarm${exe}")

set(CMAKE_FIND_ROOT_PATH_MODE_PROGRAM NEVER)
set(CMAKE_FIND_ROOT_PATH_MODE_LIBRARY ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_INCLUDE ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_PACKAGE ONLY)
