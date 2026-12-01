# Portable code: no device defines, so it is compiled once per ABI key and shared by every core
# with the same cpu/fpu/dsp (LAYER abi).
emb_add_library(
  NAME ring
  LAYER abi
  SOURCES ring.c
  PUBLIC_INCLUDE_DIRS include
)
