/* SPDX-License-Identifier: GPL-3.0-or-later */
#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include "lift_videocore_invalidate.h"
#include "lift_sync_fast.h"

#ifndef LIFT_DIAG_MEMCPY_HIST
#define LIFT_DIAG_MEMCPY_HIST 0
#endif

#define FAST_GUEST_SIZE UINT64_C(0xe0000000)

extern int me1_current_slot(void) __attribute__((weak));

#if LIFT_VC_INVAL_TLS_COALESCE
#ifdef LIFT_VIDEOCORE
static _Thread_local uint64_t tl_inval_begin;
static _Thread_local uint64_t tl_inval_end;

void lift_vc_invalidate_tls_flush(void) {
    uint64_t b = tl_inval_begin;
    uint64_t e = tl_inval_end;
    if (b < e) {
        tl_inval_begin = 0;
        tl_inval_end = 0;
        if (__atomic_load_n(&lift_vc_active, __ATOMIC_ACQUIRE)) {
            if (lift_vc_note_fast_invalidation) lift_vc_note_fast_invalidation();
            lift_vc_invalidate_memory(b, (size_t)(e - b));
        }
    }
}

void lift_vc_invalidate_tls_record(uint64_t start, uint64_t end) {
    if (start >= end) return;
    /* Only t21 coalesces fast invalidations in TLS; other slots invalidate immediately for multi-thread coherence. */
    if (!me1_current_slot || me1_current_slot() != 21) {
        if (__atomic_load_n(&lift_vc_active, __ATOMIC_ACQUIRE)) {
            if (lift_vc_note_fast_invalidation) lift_vc_note_fast_invalidation();
            lift_vc_invalidate_memory(start, (size_t)(end - start));
        }
        return;
    }
    uint64_t b = tl_inval_begin;
    uint64_t e = tl_inval_end;
    if (b < e) {
        if (start <= e && end >= b) {
            if (start < b) tl_inval_begin = start;
            if (end > e) tl_inval_end = end;
            return;
        }
        lift_vc_invalidate_tls_flush();
    }
    tl_inval_begin = start;
    tl_inval_end = end;
}
#else
void lift_vc_invalidate_tls_flush(void) {}
#endif
#endif

#if LIFT_DIAG_MEMCPY_HIST
#include "lift_diag_main_cpu.h"
#if !defined(__SWITCH__)
#include <time.h>
#endif

extern uint32_t lift_diag_main_cpu_reset_seq(void) __attribute__((weak));
extern uint64_t lift_diag_main_cpu_now_tick(void) __attribute__((weak));
extern uint64_t lift_diag_test_memcpy_caller(void) __attribute__((weak));

static _Thread_local LiftDiagMemcpyHist tl_memcpy_hist;
static _Thread_local uint8_t tl_memcpy_hist_init;
static LiftDiagMemcpyHist *g_memcpy_hist_live[2];
static LiftDiagMemcpyHist g_memcpy_hist_detached[2];
static uint8_t g_memcpy_hist_detached_valid[2];

static inline int fast_memcpy_thread_idx(void) {
    if (!me1_current_slot) return 0;
    int slot = me1_current_slot();
    if (slot == -1) return 0;
    if (slot == 21) return 1;
    return -1;
}

static inline uint64_t fast_memcpy_now_tick(void) {
#ifdef __SWITCH__
    uint64_t value = 0;
    __asm__ volatile("mrs %0, cntpct_el0" : "=r"(value));
    return value;
#else
    if (lift_diag_main_cpu_now_tick) return lift_diag_main_cpu_now_tick();
    struct timespec ts;
    if (clock_gettime(CLOCK_MONOTONIC, &ts) == 0)
        return (uint64_t)ts.tv_sec * 1000000000ULL + (uint64_t)ts.tv_nsec;
    return 0;
#endif
}

static inline uint64_t fast_memcpy_caller_pc(const uint8_t *guest) {
    if (lift_diag_test_memcpy_caller) return lift_diag_test_memcpy_caller();
    uint64_t caller_pc = 0;
#if defined(__aarch64__)
    /* lift_fast_libc.o is compiled with -ffixed-x26 (build/noncorpus/config.json) so x26 keeps guest RSP intact. */
    uint64_t gsp = 0;
    __asm__ volatile("mov %0, x26" : "=r"(gsp));
    if (gsp && gsp <= FAST_GUEST_SIZE - 8) memcpy(&caller_pc, guest + gsp, 8);
#else
    (void)guest;
#endif
    return caller_pc;
}

static inline unsigned fast_memcpy_bucket(uint64_t n) {
    if (n <= 16u) return 0u;
    if (n <= 64u) return 1u;
    if (n <= 256u) return 2u;
    if (n <= 1024u) return 3u;
    if (n <= 4096u) return 4u;
    return 5u;
}

static inline LiftDiagMemcpyHist *fast_memcpy_hist_begin(int *sample_out) {
    int tidx = fast_memcpy_thread_idx();
    if (tidx < 0) {
        *sample_out = 0;
        return NULL;
    }
    uint32_t seq = lift_diag_main_cpu_reset_seq ? lift_diag_main_cpu_reset_seq() : 0u;
    if (__builtin_expect(!tl_memcpy_hist_init || tl_memcpy_hist.seen_reset_seq != seq, 0)) {
        memset(&tl_memcpy_hist, 0, sizeof(tl_memcpy_hist));
        tl_memcpy_hist.seen_reset_seq = seq;
        tl_memcpy_hist_init = 1;
        __atomic_store_n(&g_memcpy_hist_detached_valid[tidx], 0u, __ATOMIC_RELAXED);
        __atomic_store_n(&g_memcpy_hist_live[tidx], &tl_memcpy_hist, __ATOMIC_RELEASE);
    }
    *sample_out = ((tl_memcpy_hist.total_calls & LIFT_DIAG_MEMCPY_SAMPLE_MASK) == 0u) ? 1 : 0;
    return &tl_memcpy_hist;
}

static inline void fast_memcpy_hist_record(LiftDiagMemcpyHist *h, uint64_t dst, uint64_t n,
                                           uint64_t caller_pc, int sampled,
                                           uint64_t t0, uint64_t t1, uint64_t t2) {
    if (!h) return;
    uint64_t is_gpu = (n > 0u && dst < UINT64_C(0xe0000000) &&
                       dst + n > UINT64_C(0x40000000)) ? 1u : 0u;
    unsigned b = fast_memcpy_bucket(n);
    h->total_calls++;
    h->total_bytes += n;
    h->total_gpu_arena_calls += is_gpu;
    h->buckets[b].calls++;
    h->buckets[b].bytes += n;
    h->buckets[b].gpu_arena_calls += is_gpu;
    if (sampled) {
        h->sampled_calls++;
        h->copy_ticks += (t1 >= t0) ? (t1 - t0) : 0u;
        h->inval_ticks += (t2 >= t1) ? (t2 - t1) : 0u;
    }
    uint32_t mask = LIFT_DIAG_MEMCPY_CALLER_CAP - 1u;
    uint32_t idx = (uint32_t)((caller_pc * 0xff51afd7ed558ccdULL) >> 56) & mask;
    for (uint32_t probe = 0; probe < LIFT_DIAG_MEMCPY_CALLER_CAP; probe++) {
        LiftDiagMemcpyCaller *e = &h->callers[(idx + probe) & mask];
        if (e->calls == 0u) {
            e->caller_pc = caller_pc;
            e->calls = 1u;
            e->bytes = n;
            e->gpu_arena_calls = is_gpu;
            return;
        }
        if (e->caller_pc == caller_pc) {
            e->calls++;
            e->bytes += n;
            e->gpu_arena_calls += is_gpu;
            return;
        }
    }
    h->caller_overflow_calls++;
    h->caller_overflow_bytes += n;
}

void lift_diag_memcpy_hist_detach_tls(void) {
    int tidx = fast_memcpy_thread_idx();
    if (tidx < 0 || !tl_memcpy_hist_init) return;
    __atomic_store_n(&g_memcpy_hist_live[tidx], NULL, __ATOMIC_RELEASE);
    g_memcpy_hist_detached[tidx] = tl_memcpy_hist;
    __atomic_store_n(&g_memcpy_hist_detached_valid[tidx], 1u, __ATOMIC_RELEASE);
    tl_memcpy_hist_init = 0;
}

int lift_diag_memcpy_hist_snapshot(int tidx, uint32_t expected_seq,
                                   LiftDiagMemcpyHist *out) {
    if (!out) return 0;
    memset(out, 0, sizeof(*out));
    out->seen_reset_seq = expected_seq;
    if (tidx < 0 || tidx > 1) return 0;
    const LiftDiagMemcpyHist *src = __atomic_load_n(&g_memcpy_hist_live[tidx], __ATOMIC_ACQUIRE);
    if (!src && __atomic_load_n(&g_memcpy_hist_detached_valid[tidx], __ATOMIC_ACQUIRE)) {
        src = &g_memcpy_hist_detached[tidx];
    }
    if (!src || src->seen_reset_seq != expected_seq) return 1;
    *out = *src;
    return 1;
}
#endif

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
#if LIFT_DIAG_MEMCPY_HIST
    int hist_sample = 0;
    uint64_t t0 = 0, t1 = 0, t2 = 0;
    uint64_t caller_pc = fast_memcpy_caller_pc(guest);
    LiftDiagMemcpyHist *hist = fast_memcpy_hist_begin(&hist_sample);
    if (__builtin_expect(hist_sample, 0)) t0 = fast_memcpy_now_tick();
#endif
#if LIFT_VC_INVAL_TLS_COALESCE
    if (dst + n <= src || src + n <= dst) memcpy(guest + dst, guest + src, (size_t)n);
    else memmove(guest + dst, guest + src, (size_t)n);
#else
    memmove(guest+dst,guest+src,(size_t)n);
#endif
#if LIFT_DIAG_MEMCPY_HIST
    if (__builtin_expect(hist_sample, 0)) t1 = fast_memcpy_now_tick();
#endif
    lift_vc_invalidate_fast(dst,n);
#if LIFT_DIAG_MEMCPY_HIST
    if (__builtin_expect(hist_sample, 0)) t2 = fast_memcpy_now_tick();
    fast_memcpy_hist_record(hist, dst, n, caller_pc, hist_sample, t0, t1, t2);
#endif
    return dst;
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
