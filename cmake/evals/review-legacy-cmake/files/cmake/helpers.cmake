macro(add_binary_outputs target)
  add_custom_command(TARGET ${target} POST_BUILD
    COMMAND ${CMAKE_OBJCOPY} -O ihex ${target} ${target}.hex
    COMMAND ${CMAKE_OBJCOPY} -O binary ${target} ${target}.bin
  )
endmacro()
