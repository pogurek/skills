# Which cores and placements blinky is built for: apps.blinky in config/project.json.
emb_add_executable(
  NAME blinky
  SOURCES main.c
  LINK bsp ring
)
