/* SPDX-License-Identifier: MIT */
#include "lift_sync.h"
#include <time.h>
uint64_t lift_wait_clock_ns(int realtime) {
 struct timespec t;if(clock_gettime(realtime?CLOCK_REALTIME:CLOCK_MONOTONIC,&t))abort();
 return (uint64_t)t.tv_sec*1000000000ull+t.tv_nsec;
}
#ifdef LIFT_SYNC_CHECKS
_Thread_local unsigned lift_sync_depth;
_Thread_local const LiftMutex *lift_sync_stack[16];
#endif
