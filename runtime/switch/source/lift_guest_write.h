/* SPDX-License-Identifier: GPL-3.0-or-later */
#ifndef LIFT_GUEST_WRITE_H
#define LIFT_GUEST_WRITE_H
#include <stdint.h>
#ifdef LIFT_GUEST_STORE_LEASE
#include "lift_sync.h"
#include "lift_vc_memory_lease.h"
#endif
/* Caller validates the whole destination before acquiring. Empty operations
 * never call the provider. Hold only across the memory operation: release
 * before invalidation, logging, callbacks, or any other service lock. */
static inline uint64_t lift_guest_write_begin(uint64_t address,uint64_t bytes) {
#ifdef LIFT_GUEST_STORE_LEASE
    if (!bytes) return 0;
    lift_sync_assert_unlocked();
#ifndef LIFT_GUEST_STORE_CPU_ONLY
    uint64_t token=lift_vc_memory_write_acquire(address,bytes);
    if (!token || token==UINT64_MAX) abort();
    return token;
#else
    (void)address;
#endif
#else
    (void)address;(void)bytes;
#endif
    return 0;
}
static inline void lift_guest_write_end(uint64_t token) {
#if defined(LIFT_GUEST_STORE_LEASE) && !defined(LIFT_GUEST_STORE_CPU_ONLY)
    if (token) { lift_sync_assert_unlocked();lift_vc_memory_write_release(token); }
#else
    (void)token;
#endif
}
#endif
