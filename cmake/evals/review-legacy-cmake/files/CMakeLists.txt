cmake_minimum_required(VERSION 3.16)

set(CMAKE_TOOLCHAIN_FILE ${CMAKE_SOURCE_DIR}/cmake/arm-gcc.cmake)
project(sensor_node C ASM)

if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Debug)
endif()

add_compile_options(-Wall -ffunction-sections -fdata-sections)
add_definitions(-DCPU_MCXN947VDF_cm33_core0 -DMCXN947_cm33_core0_SERIES)
include_directories(src board)

if(CMAKE_BUILD_TYPE STREQUAL "Release")
  set(CMAKE_C_FLAGS "${CMAKE_C_FLAGS} -Os")
else()
  set(CMAKE_C_FLAGS "${CMAKE_C_FLAGS} -O0 -g")
endif()

include(cmake/helpers.cmake)

file(GLOB APP_SOURCES src/*.c board/*.c)

add_executable(sensor_node.elf ${APP_SOURCES})
target_link_options(sensor_node.elf PRIVATE
  -T${CMAKE_SOURCE_DIR}/board/MCXN947_cm33_core0_flash.ld
  -Wl,--gc-sections
  --specs=nano.specs
  --specs=nosys.specs
)
add_binary_outputs(sensor_node.elf)
