cmake_minimum_required(VERSION 4.5)

project(firmware LANGUAGES C)

# Directory-wide commands (add_compile_options, include_directories, add_definitions, link_libraries)
# bypass the flag layers; make them an error so every flag goes through a target.
# Origin: CMD_NON_TARGET_DIRECTIVE diagnostic, CMake 4.5 (cmake-diagnostics(7)).
cmake_diagnostic(SET CMD_NON_TARGET_DIRECTIVE FATAL_ERROR RECURSE)

include(cmake/emb/emb.cmake)
emb_setup(CONFIG config/project.json)

add_subdirectory(bsp)
add_subdirectory(libs/ring)
add_subdirectory(apps/blinky)

emb_finalize()
