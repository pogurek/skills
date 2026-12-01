#include "sensor.h"

static volatile unsigned samples;

void sensor_init(void)
{
    samples = 0u;
}

void sensor_poll(void)
{
    samples++;
}
