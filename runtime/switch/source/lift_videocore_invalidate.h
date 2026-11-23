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
    if (__atomic_load_n(&lift_vc_active, __ATOMIC_ACQUIRE) && size &&
        addr < UINT64_C(0xe0000000) && size <= UINT64_C(0xe0000000) - addr)
        lift_vc_invalidate_memory(addr, (size_t)size);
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
