#ifndef BSP_H
#define BSP_H

#include <stdint.h>

/* Number of Cortex-M cores on the device this image is built for. */
uint32_t bsp_core_count(void);

#endif
