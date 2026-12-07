/* SPDX-License-Identifier: GPL-2.0-or-later */
#include "lift_diag_main_cpu.h"

#include <assert.h>
#include <stdio.h>
#include <stdlib.h>

static uint64_t g_alloc_calls;

void *__real_malloc(size_t sz);
void *__real_calloc(size_t n, size_t sz);
void *__real_realloc(void *p, size_t sz);
void __real_free(void *p);

void *__wrap_malloc(size_t sz) {
    g_alloc_calls++;
    return __real_malloc(sz);
}
void *__wrap_calloc(size_t n, size_t sz) {
    g_alloc_calls++;
    return __real_calloc(n, sz);
}
void *__wrap_realloc(void *p, size_t sz) {
    g_alloc_calls++;
    return __real_realloc(p, sz);
}
void __wrap_free(void *p) {
    g_alloc_calls++;
    __real_free(p);
}

int main(int argc, char **argv) {
    assert(argc == 2);
    assert(LIFT_DIAG_MAIN_CPU == 0);

    LiftDiagHleFrame frame;
    lift_diag_main_cpu_session_reset();
    lift_diag_main_cpu_mark_tramo(1);
    lift_diag_main_cpu_hle_enter(&frame);
    lift_diag_main_cpu_hle_leave(&frame, 0x1000, "sceGnmSubmitAndFlipCommandBuffers",
                                 lift_diag_main_cpu_classify("sceGnmSubmitAndFlipCommandBuffers"));
    uint64_t t0 = 0;
    assert(lift_diag_main_cpu_indirect_begin(0x400000, &t0) == 0);
    lift_diag_main_cpu_indirect_end(0x400000, t0);
    assert(lift_diag_main_cpu_dump(argv[1], NULL) == 0);
    assert(g_alloc_calls == 0);

    FILE *f = fopen(argv[1], "rb");
    assert(f == NULL);

    printf("PASS off-default test\n");
    return 0;
}
