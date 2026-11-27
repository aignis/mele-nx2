// SPDX-License-Identifier: GPL-2.0-or-later
#include "t488_present_slots.h"
#include <cassert>
int main() {
 T488::PresentSlots slots; unsigned waits=0;
 auto wait=[&](uint64_t tick) { assert(tick==10+waits); ++waits; };
 slots.Acquire(wait); assert(waits==0);
 slots.Submitted(10);slots.Presented();slots.Acquire(wait);assert(waits==0);
 slots.Submitted(11);slots.Presented();slots.Acquire(wait);assert(waits==1);
 slots.Submitted(12);slots.Presented();slots.Acquire(wait);assert(waits==2);
 slots.Drained();slots.Presented();slots.Acquire(wait);assert(waits==2);
 assert(T488::RequiresFinish(1,false));assert(!T488::RequiresFinish(2,false));
}
