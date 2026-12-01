#include "bsp.h"

#include "emb_memory.h"

#if !defined(BSP_MULTICORE)
uint32_t bsp_core_count(void)
{
    return 1u;
}
#endif
