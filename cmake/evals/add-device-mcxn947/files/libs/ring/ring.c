#include "ring.h"

void ring_init(ring_t *ring)
{
    ring->head = 0u;
    ring->count = 0u;
}

bool ring_push(ring_t *ring, uint8_t item)
{
    if (ring->count == RING_CAPACITY) {
        return false;
    }
    ring->items[(ring->head + ring->count) % RING_CAPACITY] = item;
    ring->count++;
    return true;
}

bool ring_pop(ring_t *ring, uint8_t *item)
{
    if (ring->count == 0u) {
        return false;
    }
    *item = ring->items[ring->head];
    ring->head = (ring->head + 1u) % RING_CAPACITY;
    ring->count--;
    return true;
}
