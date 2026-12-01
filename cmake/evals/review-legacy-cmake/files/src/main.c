#include "sensor.h"

int main(void)
{
    sensor_init();
    for (;;) {
        sensor_poll();
    }
}
