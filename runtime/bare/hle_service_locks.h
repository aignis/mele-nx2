/* SPDX-License-Identifier: MIT */
#ifndef HLE_SERVICE_LOCKS_H
#define HLE_SERVICE_LOCKS_H
/* Stable include anchor for generated platform copies built with -Iruntime/bare. */
#include "../switch/source/lift_sync.h"
typedef struct { LiftMutex *lock; } HleServiceActivation;
static inline void hle_service_yield(HleServiceActivation *a) {
 if(a->lock) lift_mutex_unlock(a->lock);
 lift_sync_assert_unlocked();
 me1_yield();
 if(a->lock) lift_mutex_lock(a->lock);
}
#endif
