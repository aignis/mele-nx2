/* SPDX-License-Identifier: GPL-2.0-or-later */
#ifndef LIFT_DIAG_MAIN_CPU
#define LIFT_DIAG_MAIN_CPU 1
#endif
#define LIFT_DIAG_MAIN_CPU_TEST_CLOCK 1

#include "lift_diag_main_cpu.inc"

#include <assert.h>
#include <stdio.h>
#include <string.h>

static uint64_t g_test_tick = 1000;
static int g_test_slot = -1;

uint64_t lift_diag_test_tick(void) { return g_test_tick; }
uint64_t lift_diag_test_freq(void) { return 1000000ULL; }
int me1_current_slot(void) { return g_test_slot; }

int main(int argc, char **argv) {
    assert(argc >= 3);
    const char *main_json = argv[1];
    const char *t21_json = argv[2];

    lift_diag_main_cpu_session_reset();
    lift_diag_main_cpu_mark_tramo(1);
    lift_diag_main_cpu_set_one_frame_thread_lag_ini(1);

    /* Ignored slot (worker thread != -1 and != 21). */
    g_test_slot = 5;
    lift_diag_main_cpu_wait_record(0x9999ULL, 100ULL, LIFT_DIAG_WAIT_COND, 1, 0, 500ULL);
    assert(g_diag_cpu[0].wait_calls == 0);
    assert(g_diag_cpu[1].wait_calls == 0);

    /* Main thread (slot -1): aggregate same key & fill 128-entry table + overflow. */
    g_test_slot = -1;
    lift_diag_main_cpu_wait_record(0x100000ULL, UINT64_MAX, LIFT_DIAG_WAIT_COND, 1, 0, 120ULL);
    lift_diag_main_cpu_wait_record(0x100000ULL, UINT64_MAX, LIFT_DIAG_WAIT_COND, 0, 1, 350ULL);
    lift_diag_main_cpu_wait_record(0x100000ULL, 5000ULL, LIFT_DIAG_WAIT_COND, 1, 0, 80ULL);
    lift_diag_main_cpu_wait_record(0x200000ULL, 16667ULL, LIFT_DIAG_WAIT_EVENT_FLAG, 1, 0, 200ULL);
    lift_diag_main_cpu_wait_record(0x300000ULL, 1000ULL, LIFT_DIAG_WAIT_SEMA, 0, 1, 90ULL);
    lift_diag_main_cpu_wait_record(0x400000ULL, UINT64_MAX, LIFT_DIAG_WAIT_EQUEUE, 1, 0, 400ULL);

    /* 5 distinct keys inserted above; insert 123 more to saturate 128 entries, then 2 overflow. */
    for (uint32_t i = 0; i < 125u; i++) {
        lift_diag_main_cpu_wait_record(0x500000ULL + (uint64_t)i * 4u, 250ULL,
                                       (LiftDiagWaitKind)(i % LIFT_DIAG_WAIT_KIND_COUNT),
                                       (i & 1u) == 0u, (i & 1u) != 0u, 10ULL + i);
    }

    assert(g_diag_cpu[0].wait_calls == 6u + 125u);
    assert(g_diag_cpu[0].wait_overflow_calls == 2u);
    assert(g_diag_cpu[0].wait_overflow_ticks == (10ULL + 123u) + (10ULL + 124u));

    /* T21 thread (slot 21) writes into g_diag_cpu[1]. */
    g_test_slot = 21;
    lift_diag_main_cpu_wait_record(0x700000ULL, 4000ULL, LIFT_DIAG_WAIT_EVENT_FLAG, 1, 0, 777ULL);
    assert(g_diag_cpu[1].wait_calls == 1u);
    assert(g_diag_cpu[1].wait_total_ticks == 777ULL);

    assert(lift_diag_main_cpu_dump(main_json, NULL) == 0);
    assert(lift_diag_t21_cpu_dump(t21_json, NULL) == 0);

    printf("PASS wait table C checks (main_calls=%llu overflow=%llu t21_calls=%llu)\n",
           (unsigned long long)g_diag_cpu[0].wait_calls,
           (unsigned long long)g_diag_cpu[0].wait_overflow_calls,
           (unsigned long long)g_diag_cpu[1].wait_calls);
    return 0;
}
