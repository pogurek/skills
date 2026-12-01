# Board support: one instance per core (LAYER device), an OBJECT library so the vector table and
# startup code are always linked.
emb_add_library(
  NAME bsp
  LAYER device
  TYPE OBJECT
  SOURCES startup.c bsp.c
  PUBLIC_INCLUDE_DIRS include
)

# Core-specific content: only the MCXN947 cores get the multicore source.
emb_target_sources(
  NAME bsp
  FOR "mcxn947_*"
  SOURCES mcxn947/multicore.c
  PRIVATE_DEFINES BSP_MULTICORE=1
)
