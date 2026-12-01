#include "bsp.h"
#include "ring.h"

static ring_t events;

int main(void)
{
    ring_init(&events);
    for (uint32_t core = 0u; core < bsp_core_count(); ++core) {
        (void)ring_push(&events, (uint8_t)core);
    }
    for (;;) {
        uint8_t event;
        if (ring_pop(&events, &event)) {
            (void)ring_push(&events, event);
        }
    }
}
