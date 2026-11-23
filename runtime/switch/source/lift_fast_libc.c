/* SPDX-License-Identifier: GPL-3.0-or-later */
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include "lift_videocore_invalidate.h"

#define FAST_GUEST_SIZE UINT64_C(0xe0000000)
extern unsigned hle_guard_hits;
static int fast_gok(uint64_t off, uint64_t len) {
    if (off >= FAST_GUEST_SIZE || len > FAST_GUEST_SIZE - off) {
        __atomic_fetch_add(&hle_guard_hits, 1, __ATOMIC_RELAXED);
        return 0;
    }
    return 1;
}
uint64_t lift_fast_memcpy(uint8_t *guest, uint64_t dst, uint64_t src, uint64_t n) {
    if (!fast_gok(dst,n) || !fast_gok(src,n)) return 0;
    memmove(guest+dst,guest+src,(size_t)n); lift_vc_invalidate_checked(dst,n); return dst;
}
uint64_t lift_fast_memmove(uint8_t *guest, uint64_t dst, uint64_t src, uint64_t n) {
    return lift_fast_memcpy(guest,dst,src,n);
}
uint64_t lift_fast_memset(uint8_t *guest, uint64_t dst, uint64_t byte, uint64_t n) {
    if (!fast_gok(dst,n)) return 0;
    memset(guest+dst,(uint8_t)byte,(size_t)n); lift_vc_invalidate_checked(dst,n); return dst;
}
uint64_t lift_fast_wcscmp(uint8_t *guest, uint64_t a, uint64_t b, uint64_t unused) {
    (void)unused;
    if (!fast_gok(a,2) || !fast_gok(b,2)) return 0;
    uint64_t limit_a = (FAST_GUEST_SIZE - a) / 2;
    uint64_t limit_b = (FAST_GUEST_SIZE - b) / 2;
    uint64_t limit = limit_a < limit_b ? limit_a : limit_b;
    if (limit > UINT64_C(0x100000)) limit = UINT64_C(0x100000);
    for (uint64_t i=0; i<limit; ++i) {
        uint16_t x,y; memcpy(&x,guest+a+i*2,2); memcpy(&y,guest+b+i*2,2);
        if (x!=y) return (uint64_t)((int)x-(int)y);
        if (!x) return 0;
    }
    if (limit < UINT64_C(0x100000)) {
        if (!fast_gok(a+limit*2,2) || !fast_gok(b+limit*2,2)) return 0;
    }
    return 0;
}
