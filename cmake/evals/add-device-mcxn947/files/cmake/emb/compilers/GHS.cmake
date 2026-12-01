# emb/compilers/GHS.cmake: Green Hills ccarm, 2022 and 2025. EMPTY TEMPLATE.
#
# Every value below is still empty. Fill them in from the compile and link command lines of a
# working GHS project, then delete EMB_COMPILER_MODULE_INCOMPLETE. Until then configuring with GHS
# stops with E304 and this message, so an unfinished mapping can never produce a build.
# The structure is the same as GNU.cmake and IAR.cmake; references/compilers.md ("Adding a
# compiler") lists what each entry is for.
include_guard(GLOBAL)

set(EMB_COMPILER_MODULE_INCOMPLETE "emb/compilers/GHS.cmake is an empty template - fill in the GHS option tables, CPU flags, linker script, map and output commands")

set(EMB_LINKER_FAMILY "ghs")
set(EMB_LINKER_SCRIPT_EXTENSION "ld")
# Core attributes that change this compiler's flags (subset of: cpu fpu dsp trustzone).
set(EMB_ABI_ATTRIBUTES cpu fpu dsp)

# Option tables: one flag entry per value, "" where the value adds no flag.
set(EMB_OPTIMIZE_VALUES          none debug balanced size speed)
set(EMB_OPTIMIZE_FLAGS           ""   ""    ""       ""   "")
set(EMB_DEBUG_INFO_VALUES        ON OFF)
set(EMB_DEBUG_INFO_FLAGS         "" "")
set(EMB_WARNINGS_VALUES          on off all)
set(EMB_WARNINGS_FLAGS           "" ""  "")
set(EMB_WARNINGS_AS_ERRORS_VALUES ON OFF)
set(EMB_WARNINGS_AS_ERRORS_FLAGS  "" "")
set(EMB_LANGUAGE_C_VALUES        c99 c11)
set(EMB_LANGUAGE_C_FLAGS         ""  "")

# Raw flags that set a named option; each regex is paired with its owner.
set(EMB_OWNED_FLAG_REGEX "")
set(EMB_OWNED_FLAG_OWNER "")

# emb_compiler_cpu(<out-compile> <out-link> <cpu> <fpu> <dsp> <trustzone> <where>)
function(emb_compiler_cpu out_compile out_link cpu fpu dsp trustzone where)
  set(${out_compile} "" PARENT_SCOPE)
  set(${out_link} "" PARENT_SCOPE)
endfunction()

# emb_compiler_linker_script(<out> <script>): link options that pass the linker directives file.
function(emb_compiler_linker_script out script)
  set(${out} "" PARENT_SCOPE)
endfunction()

# emb_compiler_map(<out> <map>): link options that write a map file.
function(emb_compiler_map out map)
  set(${out} "" PARENT_SCOPE)
endfunction()

# emb_compiler_outputs(<target>): post-build commands for .hex and .bin.
function(emb_compiler_outputs target)
endfunction()
