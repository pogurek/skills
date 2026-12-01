# Toolchain file: Green Hills MULTI compilers for Arm (ccarm), 2022 and 2025 releases.
# Only the compiler and tools; CPU, FPU and every other flag come from the emb layers per target.
#
# Origin: environment-variable registration per version follows CMSIS-Toolbox. CMake detects the
#         compiler as GHS (Modules/Compiler/GHS-DetermineCompiler.cmake).
set(CMAKE_SYSTEM_NAME Generic)
set(CMAKE_SYSTEM_PROCESSOR arm)
set(CMAKE_TRY_COMPILE_TARGET_TYPE STATIC_LIBRARY)
list(APPEND CMAKE_TRY_COMPILE_PLATFORM_VARIABLES EMB_COMPILER_VERSION)

if(NOT EMB_COMPILER_VERSION)
  message(FATAL_ERROR "[emb:E302] EMB_COMPILER_VERSION is not set - the configure preset must set it (e.g. 2022)")
endif()
string(REPLACE "." "_" version_suffix "${EMB_COMPILER_VERSION}")
set(variable "EMB_TOOLCHAIN_GHS_${version_suffix}")
if(NOT DEFINED ENV{${variable}})
  message(FATAL_ERROR "[emb:E303] environment variable ${variable} is not set - set it to the directory that holds ccarm of GHS ${EMB_COMPILER_VERSION} (e.g. comp_202214)")
endif()
cmake_path(SET bin_dir NORMALIZE "$ENV{${variable}}")
if(CMAKE_HOST_WIN32)
  set(exe ".exe")
else()
  set(exe "")
endif()
if(NOT EXISTS "${bin_dir}/ccarm${exe}")
  message(FATAL_ERROR "[emb:E303] ${bin_dir}/ccarm${exe} not found (from ${variable}=$ENV{${variable}})")
endif()

set(CMAKE_C_COMPILER "${bin_dir}/ccarm${exe}")

# --- Toolchain-level configuration: TO BE ADDED --------------------------------------------------
# Outside its own "Green Hills MULTI" generator, CMake gives GHS no rules for the following, so they
# must be set here before a Ninja build can work:
#   - dependency files (CMAKE_DEPFILE_FLAGS_C, and the .d file naming ccarm uses);
#   - static libraries (CMAKE_C_CREATE_STATIC_LIBRARY / CMAKE_C_ARCHIVE_*);
#   - the assembler, if ASM sources are used (CMake has no Compiler/GHS-ASM module);
#   - the locations of the hex/bin conversion and size tools.
# ---------------------------------------------------------------------------------------------------

set(CMAKE_FIND_ROOT_PATH_MODE_PROGRAM NEVER)
set(CMAKE_FIND_ROOT_PATH_MODE_LIBRARY ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_INCLUDE ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_PACKAGE ONLY)
