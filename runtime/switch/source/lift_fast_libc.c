/* SPDX-License-Identifier: GPL-3.0-or-later */
#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include "lift_videocore_invalidate.h"
#include "lift_sync_fast.h"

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
    memmove(guest+dst,guest+src,(size_t)n); lift_vc_invalidate_fast(dst,n); return dst;
}
uint64_t lift_fast_memmove(uint8_t *guest, uint64_t dst, uint64_t src, uint64_t n) {
    return lift_fast_memcpy(guest,dst,src,n);
}
uint64_t lift_fast_memset(uint8_t *guest, uint64_t dst, uint64_t byte, uint64_t n) {
    if (!fast_gok(dst,n)) return 0;
    memset(guest+dst,(uint8_t)byte,(size_t)n); lift_vc_invalidate_fast(dst,n); return dst;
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

/* Tier 2 counts only calls actually served by a native wrapper. */
unsigned long long lift_tier2_counts[7];
#define TIER2_COUNT(i) __atomic_fetch_add(&lift_tier2_counts[(i)], 1, __ATOMIC_RELAXED)
extern int me1_current_slot(void) __attribute__((weak));
extern void me1_time_yield(uint64_t) __attribute__((weak));
extern void lift_hle_enter(void) __attribute__((weak));
extern void lift_hle_leave(void) __attribute__((weak));
extern int me1_wait_concurrent(void) __attribute__((weak));
extern void me1_yield(void) __attribute__((weak));
uint64_t lift_fast_threadid(uint8_t *g,uint64_t a,uint64_t b,uint64_t c) {
    (void)g;(void)a;(void)b;(void)c;
    if (!me1_current_slot) return UINT64_MAX;
    uint64_t id=(uint64_t)(0x100+me1_current_slot()); TIER2_COUNT(0); return id;
}
extern uint64_t me1_sync_state[] __attribute__((weak));

static inline uint64_t fast_read_cnt(void) {
    uint64_t value;
#if defined(__SWITCH__)
    __asm__ volatile("mrs %0, cntpct_el0" : "=r"(value));
#elif defined(__aarch64__)
    __asm__ volatile("mrs %0, cntvct_el0" : "=r"(value));
#else
    value = 0;
#endif
    return value;
}

static _Thread_local unsigned fast_time_reads;

uint64_t lift_fast_timecounter(uint8_t *g,uint64_t a,uint64_t b,uint64_t c) {
    (void)g;(void)a;(void)b;(void)c;
    if (me1_wait_concurrent && me1_wait_concurrent()) {
        uint64_t value = fast_read_cnt();
        /* Space periodic yields to every 1024 reads per thread to cut counter-poll overhead while preserving anti-starvation. */
        if ((++fast_time_reads & 1023u) == 0 && me1_yield) me1_yield();
        TIER2_COUNT(1);
        return value;
    }
    if (!me1_time_yield || !lift_hle_enter || !lift_hle_leave) return UINT64_MAX;
    lift_hle_enter();
    uint64_t value = fast_read_cnt();
    me1_time_yield(value); lift_hle_leave(); TIER2_COUNT(1); return value;
}

uint64_t lift_fast_towctrans(uint8_t *g, uint64_t rdi, uint64_t rsi, uint64_t rdx) {
    (void)g; (void)rdx;
    return lift_fast_towctrans_eval(rdi, rsi);
}
uint64_t lift_fast_towlower(uint8_t *g, uint64_t rdi, uint64_t rsi, uint64_t rdx) {
    (void)g; (void)rsi; (void)rdx;
    return lift_fast_towctrans_eval(rdi, 1u);
}
uint64_t lift_fast_towupper(uint8_t *g, uint64_t rdi, uint64_t rsi, uint64_t rdx) {
    (void)g; (void)rsi; (void)rdx;
    return lift_fast_towctrans_eval(rdi, 2u);
}

static inline uint64_t lift_fast_mutex_lock_common(uint8_t *g, uint64_t rdi) {
    if (!me1_current_slot) return UINT64_MAX;
    return lift_fast_mutex_lock_state(me1_sync_state, (int32_t)me1_current_slot(), g, FAST_GUEST_SIZE, rdi);
}
static inline uint64_t lift_fast_mutex_unlock_common(uint8_t *g, uint64_t rdi) {
    if (!me1_current_slot) return UINT64_MAX;
    return lift_fast_mutex_unlock_state(me1_sync_state, (int32_t)me1_current_slot(), g, FAST_GUEST_SIZE, rdi);
}
static inline uint64_t lift_fast_mutex_trylock_common(uint8_t *g, uint64_t rdi, uint64_t ebusy) {
    if (!me1_current_slot) return UINT64_MAX;
    return lift_fast_mutex_trylock_state(me1_sync_state, (int32_t)me1_current_slot(), g, FAST_GUEST_SIZE, rdi, ebusy);
}

uint64_t lift_fast_pthread_mutex_lock(uint8_t *g, uint64_t rdi, uint64_t rsi, uint64_t rdx) {
    (void)rsi; (void)rdx;
    return lift_fast_mutex_lock_common(g, rdi);
}
uint64_t lift_fast_pthread_mutex_unlock(uint8_t *g, uint64_t rdi, uint64_t rsi, uint64_t rdx) {
    (void)rsi; (void)rdx;
    return lift_fast_mutex_unlock_common(g, rdi);
}
uint64_t lift_fast_pthread_mutex_trylock(uint8_t *g, uint64_t rdi, uint64_t rsi, uint64_t rdx) {
    (void)rsi; (void)rdx;
    return lift_fast_mutex_trylock_common(g, rdi, 16u);
}
uint64_t lift_fast_sce_mutex_lock(uint8_t *g, uint64_t rdi, uint64_t rsi, uint64_t rdx) {
    (void)rsi; (void)rdx;
    return lift_fast_mutex_lock_common(g, rdi);
}
uint64_t lift_fast_sce_mutex_unlock(uint8_t *g, uint64_t rdi, uint64_t rsi, uint64_t rdx) {
    (void)rsi; (void)rdx;
    return lift_fast_mutex_unlock_common(g, rdi);
}
uint64_t lift_fast_sce_mutex_trylock(uint8_t *g, uint64_t rdi, uint64_t rsi, uint64_t rdx) {
    (void)rsi; (void)rdx;
    return lift_fast_mutex_trylock_common(g, rdi, 0x80020010ull);
}
uint64_t lift_fast_memcmp(uint8_t *g,uint64_t a,uint64_t b,uint64_t n) {
    TIER2_COUNT(4);
    if (!fast_gok(a,n) || !fast_gok(b,n)) return 0;
    if (memcmp(g+a,g+b,(size_t)n)==0) return 0;
    for (uint64_t i=0;i<n;i++) if (g[a+i]!=g[b+i]) return (uint64_t)((int)g[a+i]-(int)g[b+i]);
    return 0;
}
uint64_t lift_fast_strlen(uint8_t *g,uint64_t a,uint64_t b,uint64_t c) {
    (void)b;(void)c; if (!fast_gok(a,1)) { TIER2_COUNT(5); return 0; }
    uint64_t limit=FAST_GUEST_SIZE-a; if (limit>0x100000) limit=0x100000;
    size_t length=strnlen((const char *)(g+a),(size_t)limit);
    if (length<limit) { TIER2_COUNT(5); return (uint64_t)length; }
    if (limit<0x100000) return UINT64_MAX;
    TIER2_COUNT(5); return limit;
}
uint64_t lift_fast_wcslen(uint8_t *g,uint64_t a,uint64_t b,uint64_t c) {
    (void)b;(void)c; if (!fast_gok(a,2)) { TIER2_COUNT(6); return 0; }
    uint64_t limit=(FAST_GUEST_SIZE-a)/2; if (limit>0x100000) limit=0x100000;
    for (uint64_t i=0;i<limit;i++) { uint16_t ch; memcpy(&ch,g+a+i*2,2); if (!ch) { TIER2_COUNT(6); return i; } }
    TIER2_COUNT(6); return limit;
}
