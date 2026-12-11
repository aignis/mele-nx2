/* SPDX-License-Identifier: GPL-3.0-or-later */
#define _GNU_SOURCE
#include <assert.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>

#include "lift_diag_main_cpu.h"
#include "lift_videocore_invalidate.h"

extern uint64_t lift_fast_memcpy(uint8_t *guest, uint64_t dst, uint64_t src, uint64_t n);
extern uint64_t lift_fast_memmove(uint8_t *guest, uint64_t dst, uint64_t src, uint64_t n);
extern uint64_t lift_fast_memset(uint8_t *guest, uint64_t dst, uint64_t byte, uint64_t n);

unsigned hle_guard_hits = 0;
int lift_vc_active = 1;
int g_sync_fast_enabled = 0;

static _Thread_local int g_mock_slot = -1;
static uint64_t g_mock_caller_pc = 0;

int me1_current_slot(void) {
    return g_mock_slot;
}

uint64_t lift_diag_test_memcpy_caller(void) {
    return g_mock_caller_pc;
}

typedef struct InvalCall {
    uint64_t addr;
    size_t size;
    pthread_t tid;
} InvalCall;

#define MAX_INVAL_CALLS 64
static pthread_mutex_t g_inval_mu = PTHREAD_MUTEX_INITIALIZER;
static InvalCall g_inval_calls[MAX_INVAL_CALLS];
static size_t g_inval_count = 0;
static size_t g_note_count = 0;

static void reset_inval_log(void) {
    pthread_mutex_lock(&g_inval_mu);
    g_inval_count = 0;
    g_note_count = 0;
    pthread_mutex_unlock(&g_inval_mu);
}

static uint64_t g_mock_inval_spin = 0;

void lift_vc_invalidate_memory(uint64_t addr, size_t size) {
    volatile uint64_t sink = 0;
    for (int i = 0; i < 200; i++) sink += (uint64_t)i;
    g_mock_inval_spin += sink;
    pthread_mutex_lock(&g_inval_mu);
    if (g_inval_count < MAX_INVAL_CALLS) {
        g_inval_calls[g_inval_count].addr = addr;
        g_inval_calls[g_inval_count].size = size;
        g_inval_calls[g_inval_count].tid = pthread_self();
    }
    g_inval_count++;
    pthread_mutex_unlock(&g_inval_mu);
}

void lift_vc_note_fast_invalidation(void) {
    pthread_mutex_lock(&g_inval_mu);
    g_note_count++;
    pthread_mutex_unlock(&g_inval_mu);
}

static size_t inval_count_snapshot(void) {
    pthread_mutex_lock(&g_inval_mu);
    size_t c = g_inval_count;
    pthread_mutex_unlock(&g_inval_mu);
    return c;
}

#if LIFT_VC_INVAL_TLS_COALESCE
typedef struct WorkerArgs {
    uint8_t *guest;
    int slot;
    size_t count_before_flush;
    size_t count_after_flush;
} WorkerArgs;

static void *worker_coalesce_fn(void *arg) {
    WorkerArgs *wa = (WorkerArgs *)arg;
    g_mock_slot = wa->slot;
    lift_fast_memset(wa->guest, 0x50000000ULL, 0xaa, 0x100);
    lift_fast_memset(wa->guest, 0x50000100ULL, 0xbb, 0x100);
    wa->count_before_flush = inval_count_snapshot();
    lift_vc_invalidate_tls_flush_safe();
    wa->count_after_flush = inval_count_snapshot();
    return NULL;
}
#endif

static void test_overlap_memmove(uint8_t *guest) {
    uint64_t base = 0x100000ULL;
    for (size_t i = 0; i < 64; i++) guest[base + i] = (uint8_t)(i + 1u);

    /* Forward overlap: dst > src */
    lift_fast_memcpy(guest, base + 8, base, 32);
    for (size_t i = 0; i < 32; i++) {
        assert(guest[base + 8 + i] == (uint8_t)(i + 1u));
    }

    /* Backward overlap: dst < src */
    for (size_t i = 0; i < 64; i++) guest[base + i] = (uint8_t)(i + 10u);
    lift_fast_memcpy(guest, base, base + 8, 32);
    for (size_t i = 0; i < 32; i++) {
        assert(guest[base + i] == (uint8_t)(i + 18u));
    }

    /* Non-overlap copy */
    for (size_t i = 0; i < 128; i++) guest[base + i] = (uint8_t)(0xf0 ^ i);
    lift_fast_memcpy(guest, base + 256, base, 128);
    assert(memcmp(guest + base + 256, guest + base, 128) == 0);
}

static void test_coalesce_and_flush(uint8_t *guest) {
    reset_inval_log();

#if LIFT_VC_INVAL_TLS_COALESCE
    g_mock_slot = 21;

    /* 4 adjacent writes forward on t21 */
    lift_fast_memcpy(guest, 0x40001000ULL, 0x100000ULL, 0x100);
    lift_fast_memcpy(guest, 0x40001100ULL, 0x100100ULL, 0x100);
    lift_fast_memcpy(guest, 0x40001200ULL, 0x100200ULL, 0x100);
    lift_fast_memcpy(guest, 0x40001300ULL, 0x100300ULL, 0x100);
    assert(inval_count_snapshot() == 0);

    /* Non-GPU write must NOT flush the buffered GPU range */
    lift_fast_memcpy(guest, 0x200000ULL, 0x100000ULL, 0x100);
    assert(inval_count_snapshot() == 0);

    /* Contiguous prepend backward merges cleanly */
    lift_fast_memcpy(guest, 0x40000f00ULL, 0x100000ULL, 0x100);
    assert(inval_count_snapshot() == 0);

    /* Non-contiguous GPU write flushes prior merged range [0x40000f00, 0x40001400) */
    lift_fast_memcpy(guest, 0x40002000ULL, 0x100000ULL, 0x100);
    assert(inval_count_snapshot() == 1);
    assert(g_inval_calls[0].addr == 0x40000f00ULL);
    assert(g_inval_calls[0].size == 0x500u);

    /* Thread isolation: slot 21 worker buffers & flushes only its own range */
    WorkerArgs wa = { guest, 21, 999, 999 };
    pthread_t th;
    assert(pthread_create(&th, NULL, worker_coalesce_fn, &wa) == 0);
    assert(pthread_join(th, NULL) == 0);
    assert(wa.count_before_flush == 1);
    assert(wa.count_after_flush == 2);
    assert(g_inval_calls[1].addr == 0x50000000ULL);
    assert(g_inval_calls[1].size == 0x200u);

    /* Main thread's buffered [0x40002000, 0x40002100) still intact until flush */
    assert(inval_count_snapshot() == 2);
    lift_vc_invalidate_tls_flush_safe();
    assert(inval_count_snapshot() == 3);
    assert(g_inval_calls[2].addr == 0x40002000ULL);
    assert(g_inval_calls[2].size == 0x100u);

    /* Idempotent double flush */
    lift_vc_invalidate_tls_flush_safe();
    assert(inval_count_snapshot() == 3);
    assert(g_note_count == 3);

    /* Non-t21 threads (e.g., slot 0, slot -1, worker slot 5) must invalidate immediately without TLS buffering */
    reset_inval_log();
    g_mock_slot = 0;
    lift_fast_memcpy(guest, 0x40003000ULL, 0x100000ULL, 0x100);
    assert(inval_count_snapshot() == 1);
    assert(g_inval_calls[0].addr == 0x40003000ULL);
    assert(g_inval_calls[0].size == 0x100u);
    lift_fast_memcpy(guest, 0x40003100ULL, 0x100100ULL, 0x100);
    assert(inval_count_snapshot() == 2);
    assert(g_inval_calls[1].addr == 0x40003100ULL);
    assert(g_inval_calls[1].size == 0x100u);
    lift_vc_invalidate_tls_flush_safe();
    assert(inval_count_snapshot() == 2);

    g_mock_slot = -1;
    lift_fast_memset(guest, 0x40003200ULL, 0xcc, 0x100);
    assert(inval_count_snapshot() == 3);
    assert(g_inval_calls[2].addr == 0x40003200ULL);
    assert(g_inval_calls[2].size == 0x100u);

    WorkerArgs wa_other = { guest, 5, 999, 999 };
    pthread_t th_other;
    assert(pthread_create(&th_other, NULL, worker_coalesce_fn, &wa_other) == 0);
    assert(pthread_join(th_other, NULL) == 0);
    assert(wa_other.count_before_flush == 5);
    assert(wa_other.count_after_flush == 5);
    assert(g_inval_calls[3].addr == 0x50000000ULL);
    assert(g_inval_calls[3].size == 0x100u);
    assert(g_inval_calls[4].addr == 0x50000100ULL);
    assert(g_inval_calls[4].size == 0x100u);
    assert(g_note_count == 5);
#else
    lift_fast_memcpy(guest, 0x40001000ULL, 0x100000ULL, 0x100);
    lift_fast_memcpy(guest, 0x40001100ULL, 0x100100ULL, 0x100);
    lift_fast_memcpy(guest, 0x40001200ULL, 0x100200ULL, 0x100);
    lift_fast_memcpy(guest, 0x40001300ULL, 0x100300ULL, 0x100);
    lift_vc_invalidate_tls_flush_safe();
    assert(inval_count_snapshot() == 4);
#endif
}

static void *t21_hist_worker(void *arg) {
    uint8_t *guest = (uint8_t *)arg;
    g_mock_slot = 21;

    /* Pre-tramo=1 calls that must be reset once tramo=1 starts */
    g_mock_caller_pc = 0x1111111ULL;
    for (int i = 0; i < 5; i++) {
        lift_fast_memcpy(guest, 0x40009000ULL, 0x100000ULL, 16);
    }

    lift_diag_main_cpu_mark_tramo(1u);

    /* Wait until tramo=1 reset is visible cleanly */
    const uint64_t callers[10] = {
        0x40010000ULL, 0x40020000ULL, 0x40030000ULL, 0x40040000ULL, 0x40050000ULL,
        0x40060000ULL, 0x40070000ULL, 0x40080000ULL, 0x40090000ULL, 0x400a0000ULL
    };
    const int counts[10] = { 12, 11, 10, 9, 8, 7, 6, 5, 1, 1 }; /* sum = 70 */
    const uint64_t sizes[6] = { 8192, 16, 64, 256, 1024, 4096 };

    int seq = 0;
    for (int c = 0; c < 10; c++) {
        g_mock_caller_pc = callers[c];
        for (int k = 0; k < counts[c]; k++) {
            uint64_t sz = sizes[seq % 6];
            /* Alternate non-GPU and GPU arena, using separated non-contiguous GPU addrs
               so some invalidations actually fire inside sampled ticks */
            uint64_t dst = (seq % 2 == 0)
                ? (0x40020000ULL + (uint64_t)seq * 0x4000ULL)
                : (0x200000ULL + (uint64_t)(seq % 4) * 0x4000ULL);
            lift_fast_memcpy(guest, dst, 0x100000ULL, sz);
            seq++;
        }
    }
    lift_vc_invalidate_tls_flush_safe();
#if LIFT_DIAG_MEMCPY_HIST
    lift_diag_memcpy_hist_detach_tls();
#endif
    return NULL;
}

int main(int argc, char **argv) {
    assert(argc >= 2);
    const char *json_path = argv[1];

    uint8_t *guest = (uint8_t *)mmap(NULL, 0xe0000000ULL,
                                     PROT_READ | PROT_WRITE,
                                     MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE,
                                     -1, 0);
    assert(guest != MAP_FAILED);

    test_overlap_memmove(guest);
    test_coalesce_and_flush(guest);

    pthread_t th;
    assert(pthread_create(&th, NULL, t21_hist_worker, guest) == 0);
    assert(pthread_join(th, NULL) == 0);

    g_mock_slot = -1;
    assert(lift_diag_t21_cpu_dump(json_path, NULL) == 0);

    munmap(guest, 0xe0000000ULL);
    return 0;
}
