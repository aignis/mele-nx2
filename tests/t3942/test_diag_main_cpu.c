/* SPDX-License-Identifier: GPL-2.0-or-later */
#ifndef LIFT_DIAG_MAIN_CPU
#define LIFT_DIAG_MAIN_CPU 1
#endif
#define LIFT_DIAG_MAIN_CPU_TEST_CLOCK 1

#include "lift_diag_main_cpu.inc"

#include <assert.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static uint64_t g_test_tick = 1000;
static _Thread_local int tls_slot = -1;
static int g_diag_heap_guard = 0;
static uint64_t g_guarded_heap_calls = 0;
static char g_last_log_line[512];
static unsigned g_log_count = 0;

void *__real_malloc(size_t sz);
void *__real_calloc(size_t n, size_t sz);
void *__real_realloc(void *p, size_t sz);
void __real_free(void *p);

void *__wrap_malloc(size_t sz) {
    if (g_diag_heap_guard) g_guarded_heap_calls++;
    return __real_malloc(sz);
}
void *__wrap_calloc(size_t n, size_t sz) {
    if (g_diag_heap_guard) g_guarded_heap_calls++;
    return __real_calloc(n, sz);
}
void *__wrap_realloc(void *p, size_t sz) {
    if (g_diag_heap_guard) g_guarded_heap_calls++;
    return __real_realloc(p, sz);
}
void __wrap_free(void *p) {
    if (g_diag_heap_guard) g_guarded_heap_calls++;
    __real_free(p);
}

uint64_t lift_diag_test_tick(void) { return g_test_tick; }
uint64_t lift_diag_test_freq(void) { return 1000000ULL; } /* 1 tick = 1 us */
int me1_current_slot(void) { return tls_slot; }

static void capture_log(const char *line) {
    g_log_count++;
    snprintf(g_last_log_line, sizeof(g_last_log_line), "%s", line ? line : "");
}

static void *ui_mark_thread(void *arg) {
    (void)arg;
    lift_diag_main_cpu_mark_tramo(1);
    return NULL;
}

static void *worker_guest_thread(void *arg) {
    (void)arg;
    tls_slot = 2; /* worker guest thread */
    LiftDiagHleFrame wf;
    lift_diag_main_cpu_hle_enter(&wf);
    lift_diag_main_cpu_hle_leave(&wf, 0x9000, "sceKernelSleep", LIFT_DIAG_SUBSYS_SYNC_THREADS);
    for (int i = 0; i < 600; i++) {
        uint64_t wt0 = 0;
        if (lift_diag_main_cpu_indirect_begin(0xdeadbeefULL, &wt0)) {
            lift_diag_main_cpu_indirect_end(0xdeadbeefULL, wt0);
        }
    }
    return NULL;
}

static void test_classification(void) {
    assert(lift_diag_main_cpu_classify("sceGnmSubmitAndFlipCommandBuffers") == LIFT_DIAG_SUBSYS_GNM_SUBMIT);
    assert(lift_diag_main_cpu_classify("sceVideoOutWaitVblank") == LIFT_DIAG_SUBSYS_GNM_SUBMIT);
    assert(lift_diag_main_cpu_classify("scePthreadMutexLock") == LIFT_DIAG_SUBSYS_SYNC_THREADS);
    assert(lift_diag_main_cpu_classify("pthread_cond_wait") == LIFT_DIAG_SUBSYS_SYNC_THREADS);
    assert(lift_diag_main_cpu_classify("sceKernelWaitSema") == LIFT_DIAG_SUBSYS_SYNC_THREADS);
    assert(lift_diag_main_cpu_classify("sceKernelUsleep") == LIFT_DIAG_SUBSYS_SYNC_THREADS);
    assert(lift_diag_main_cpu_classify("memcpy") == LIFT_DIAG_SUBSYS_MEMORY);
    assert(lift_diag_main_cpu_classify("memset") == LIFT_DIAG_SUBSYS_MEMORY);
    assert(lift_diag_main_cpu_classify("malloc") == LIFT_DIAG_SUBSYS_MEMORY);
    assert(lift_diag_main_cpu_classify("sceLibcMspaceMalloc") == LIFT_DIAG_SUBSYS_MEMORY);
    assert(lift_diag_main_cpu_classify("sceKernelMapDirectMemory") == LIFT_DIAG_SUBSYS_MEMORY);
    assert(lift_diag_main_cpu_classify("sceAudioOutOutput") == LIFT_DIAG_SUBSYS_AUDIO_PAD_FS);
    assert(lift_diag_main_cpu_classify("scePadReadState") == LIFT_DIAG_SUBSYS_AUDIO_PAD_FS);
    assert(lift_diag_main_cpu_classify("sceFiosFHReadSync") == LIFT_DIAG_SUBSYS_AUDIO_PAD_FS);
    assert(lift_diag_main_cpu_classify("sceSaveDataMount2") == LIFT_DIAG_SUBSYS_AUDIO_PAD_FS);
    assert(lift_diag_main_cpu_classify("sceKernelRead") == LIFT_DIAG_SUBSYS_AUDIO_PAD_FS);
    assert(lift_diag_main_cpu_classify("open") == LIFT_DIAG_SUBSYS_AUDIO_PAD_FS);
    assert(lift_diag_main_cpu_classify("sceKernelGetProcessTimeCounter") == LIFT_DIAG_SUBSYS_REST);
    assert(lift_diag_main_cpu_classify("strlen") == LIFT_DIAG_SUBSYS_REST);
    assert(lift_diag_main_cpu_classify(NULL) == LIFT_DIAG_SUBSYS_REST);
    assert(lift_diag_main_cpu_classify("") == LIFT_DIAG_SUBSYS_REST);
}

static void sim_slow_hle(uint64_t site, const char *name, uint64_t ticks) {
    LiftDiagHleFrame f;
    lift_diag_main_cpu_hle_enter(&f);
    g_test_tick += ticks;
    lift_diag_main_cpu_hle_leave(&f, site, name, lift_diag_main_cpu_classify(name));
}

int main(int argc, char **argv) {
    assert(argc == 2);
    test_classification();

    tls_slot = -1;
    g_diag_heap_guard = 1;
    lift_diag_main_cpu_session_reset();

    /* 1. Pre-Normandy traffic (must be discarded on tramo=1 reset). */
    sim_slow_hle(0x100, "sceGnmSubmitDone", 500);
    LiftDiagHleFrame straddling;
    lift_diag_main_cpu_hle_enter(&straddling);
    g_test_tick += 200;

    pthread_t ui_thr;
    assert(pthread_create(&ui_thr, NULL, ui_mark_thread, NULL) == 0);
    pthread_join(ui_thr, NULL);
    /* Mark happened at tick 1700; advance and close straddling call (must be ignored). */
    g_test_tick += 50;
    lift_diag_main_cpu_hle_leave(&straddling, 0x104, "sceGnmSubmitDone", LIFT_DIAG_SUBSYS_GNM_SUBMIT);

    /* 2. Normandy workload across all 5 subsystems + nested HLE + worker ignore. */
    sim_slow_hle(0x200, "sceGnmSubmitAndFlipCommandBuffers", 1200);
    sim_slow_hle(0x210, "scePthreadMutexLock", 400);

    /* Nested HLE: sceFiosFHReadSync (gross 500) calling fast memcpy (300) => excl 200 + 300 = 500 */
    {
        LiftDiagHleFrame outer;
        lift_diag_main_cpu_hle_enter(&outer);
        g_test_tick += 100;
        uint64_t ft0 = g_test_tick;
        g_test_tick += 300;
        uint64_t ft1 = g_test_tick;
        lift_diag_record_fast_resolved(0x220, "memcpy", LIFT_DIAG_SUBSYS_MEMORY, ft0, ft1);
        g_test_tick += 100;
        lift_diag_main_cpu_hle_leave(&outer, 0x230, "sceFiosFHReadSync", LIFT_DIAG_SUBSYS_AUDIO_PAD_FS);
    }

    sim_slow_hle(0x240, "sceKernelGetProcessTimeCounter", 100);

    /* Worker thread activity must be ignored cleanly. */
    pthread_t w_thr;
    assert(pthread_create(&w_thr, NULL, worker_guest_thread, NULL) == 0);
    pthread_join(w_thr, NULL);

    /* 3. Top-16 HLE (>20 distinct targets). Target names with higher call counts win Top-16. */
    static char hle_names[20][32];
    for (int i = 0; i < 20; i++) {
        snprintf(hle_names[i], sizeof(hle_names[i]), "sceNpExtraFn_%02d", i);
        for (int c = 0; c <= i; c++) {
            sim_slow_hle(0x1000ULL + (uint64_t)i * 16ULL, hle_names[i], 1);
        }
    }
    /* Sum of 1..20 extra calls = 210 calls, 210 ticks in rest. */

    /* 4. Indirect dispatch: 1024 dispatches -> 4 sampled calls (every 256). Each sample takes 2 ticks => est = 2048 ticks. */
    for (uint32_t i = 0; i < 1024; i++) {
        uint64_t block = (i < 512) ? 0x500000ULL : ((i < 768) ? 0x500100ULL : 0x500200ULL);
        uint64_t t0 = 0;
        if (lift_diag_main_cpu_indirect_begin(block, &t0)) {
            g_test_tick += 2;
            lift_diag_main_cpu_indirect_end(block, t0);
        }
    }

    /* Advance pure guest execution residual ticks so window_ticks = 10000 exact.
     * Start tick was 1700. Total HLE ticks = 1200 + 400 + 500 + 100 + 210 = 2410.
     * Indirect sampled elapsed = 8 ticks (included inside g_test_tick, est_ticks = 2048).
     * Target window = 10000 => set g_test_tick = 1700 + 10000 = 11700.
     * Note: calls above spent 50 + 2410 + 8 = 2468 ticks, so g_test_tick = 1700 + 2468 = 4168. */
    assert(g_test_tick == 4168);
    g_test_tick = 11700;

    assert(lift_diag_main_cpu_dump(argv[1], capture_log) == 0);
    g_diag_heap_guard = 0;

    /* Assertions on in-memory state + zero heap + log line. */
    assert(g_guarded_heap_calls == 0);
    assert(g_log_count == 1);
    assert(strncmp(g_last_log_line, "DIAG_MAIN_CPU tramo=1 ", 22) == 0);
    assert(g_diag_main_cpu.subsys[LIFT_DIAG_SUBSYS_GNM_SUBMIT].calls == 1);
    assert(g_diag_main_cpu.subsys[LIFT_DIAG_SUBSYS_GNM_SUBMIT].ticks == 1200);
    assert(g_diag_main_cpu.subsys[LIFT_DIAG_SUBSYS_SYNC_THREADS].calls == 1);
    assert(g_diag_main_cpu.subsys[LIFT_DIAG_SUBSYS_SYNC_THREADS].ticks == 400);
    assert(g_diag_main_cpu.subsys[LIFT_DIAG_SUBSYS_MEMORY].calls == 1);
    assert(g_diag_main_cpu.subsys[LIFT_DIAG_SUBSYS_MEMORY].ticks == 300);
    assert(g_diag_main_cpu.subsys[LIFT_DIAG_SUBSYS_AUDIO_PAD_FS].calls == 1);
    assert(g_diag_main_cpu.subsys[LIFT_DIAG_SUBSYS_AUDIO_PAD_FS].ticks == 200);
    assert(g_diag_main_cpu.subsys[LIFT_DIAG_SUBSYS_REST].calls == 211);
    assert(g_diag_main_cpu.subsys[LIFT_DIAG_SUBSYS_REST].ticks == 310);
    assert(g_diag_main_cpu.hle_total_ticks == 2410);
    assert(g_diag_main_cpu.indirect_calls == 1024);
    assert(g_diag_main_cpu.indirect_sampled_calls == 4);
    assert(g_diag_main_cpu.indirect_sampled_ticks == 8);

    printf("PASS on-mode C checks (log: %s)\n", g_last_log_line);
    return 0;
}
