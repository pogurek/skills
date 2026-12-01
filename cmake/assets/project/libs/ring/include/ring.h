#ifndef RING_H
#define RING_H

#include <stdbool.h>
#include <stdint.h>

#define RING_CAPACITY 16u

typedef struct {
    uint8_t items[RING_CAPACITY];
    uint32_t head;
    uint32_t count;
} ring_t;

void ring_init(ring_t *ring);
bool ring_push(ring_t *ring, uint8_t item);
bool ring_pop(ring_t *ring, uint8_t *item);

#endif
