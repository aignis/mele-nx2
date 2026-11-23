/* SPDX-License-Identifier: MIT */
#ifndef LIFT_VIDEOCORE_INVALIDATE_H
#define LIFT_VIDEOCORE_INVALIDATE_H
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#ifdef LIFT_VIDEOCORE
#include "lift_videocore_abi.h"
extern int lift_vc_active;
static inline void lift_vc_invalidate_checked(uint64_t addr, uint64_t size) {
    if (!__atomic_load_n(&lift_vc_active, __ATOMIC_ACQUIRE) || !size) return;
    const uint64_t low=UINT64_C(0x40000000), high=UINT64_C(0xe0000000);
    uint64_t end = addr < high ? (size <= high - addr ? addr + size : high) : high;
    if (addr >= high || end <= low) {
#ifdef ME1_HOST_VC_MOCK
        extern unsigned long long lift_vc_mock_filtered;
        __atomic_fetch_add(&lift_vc_mock_filtered, 1, __ATOMIC_RELAXED);
#endif
        return;
    }
    uint64_t start = addr < low ? low : addr;
    lift_vc_invalidate_memory(start, (size_t)(end-start));
}
static inline void lift_vc_note_hle_result(const char *name, const uint64_t *a, uint64_t ret) {
    if ((!strcmp(name, "sceFiosFHReadSync") || !strcmp(name, "sceFiosFHPreadSync")) &&
        (int64_t)ret > 0 && ret <= a[2])
        lift_vc_invalidate_checked(a[3], ret);
    if ((!strcmp(name, "sceKernelMunmap") || !strcmp(name, "sceKernelUnmapDirectMemory")) && ret == 0)
        lift_vc_invalidate_checked(a[5], a[4]);
}
#else
#define lift_vc_note_hle_result(name, args, ret) ((void)0)
#define lift_vc_invalidate_checked(addr, size) ((void)0)
#endif
#endif
