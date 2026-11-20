#ifndef LIFT_PM4_QUEUE_H
#define LIFT_PM4_QUEUE_H
#include <stdint.h>
int lift_pm4_enqueue(uint64_t addr, uint32_t dwords);
void lift_pm4_resume(void);
#endif
