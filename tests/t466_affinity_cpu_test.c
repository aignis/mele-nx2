#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "../runtime/switch/source/lift_affinity_policy.h"
#include "../runtime/switch/source/lift_thread_cpu_fmt.h"

int main(void) {
    /* 1. 6-core Switch 2 process mask (cores 0..5) */
    uint64_t proc6 = 0x3Fu;
    assert(lift_affinity_six_available(proc6) == 1);
    assert(lift_affinity_guest_four(proc6) == 0x0Fu);
    assert(lift_affinity_guest_mask(proc6, 1ull << 2) == 0x0Fu);

    /* 2. Sparse 6-core mask (e.g. bits 1,2,3,5,6,7) -> guest_four = bits 1,2,3,5 (0x2E) */
    uint64_t sparse6 = (1ull << 1) | (1ull << 2) | (1ull << 3) | (1ull << 5) | (1ull << 6) | (1ull << 7);
    assert(lift_affinity_six_available(sparse6) == 1);
    uint32_t g4_sparse = lift_affinity_guest_four(sparse6);
    assert(g4_sparse == ((1u << 1) | (1u << 2) | (1u << 3) | (1u << 5)));

    /* 3. PS4 affinity mapping stays inside 4-core guest mask, never pins to 1 core */
    assert(lift_affinity_ps4_to_ideal(0x0Fu, 1ull << 0, 3) == 0);
    assert(lift_affinity_ps4_to_ideal(0x0Fu, 1ull << 1, 0) == 1);
    assert(lift_affinity_ps4_to_ideal(0x0Fu, 1ull << 5, 0) == 1); /* 5 % 4 == 1 */
    assert(lift_affinity_ps4_to_ideal(0x0Fu, UINT64_MAX, 2) == 2);
    assert(lift_affinity_ps4_to_ideal(0x0Fu, 0, 3) == 3);
    assert(lift_affinity_ps4_to_ideal(g4_sparse, 1ull << 3, 1) == 5);

    /* 4. lift_affinity_binding_valid accepts 4-core guest mask AND 6-core service mask */
    assert(lift_affinity_binding_valid(proc6, 1ull << 2, 0x0Fu, 2, 0) == 1);
    assert(lift_affinity_binding_valid(proc6, 1ull << 2, 0x0Fu, 2, 3) == 1);
    assert(lift_affinity_binding_valid(proc6, 1ull << 4, proc6, 4, 4) == 1);
    /* Reject single-core pin, wrong ideal, or observed outside applied mask */
    assert(lift_affinity_binding_valid(proc6, 1ull << 2, 1ull << 2, 2, 2) == 0);
    assert(lift_affinity_binding_valid(proc6, 1ull << 2, 0x0Fu, 1, 2) == 0);
    assert(lift_affinity_binding_valid(proc6, 1ull << 2, 0x0Fu, 2, 4) == 0);

    /* 5. Per-thread CPU tick deltas (first sample=0, monotonic delta, handle reuse=0) */
    LiftThreadTickPrev st = {0, 0};
    assert(lift_thread_tick_delta(&st, 0x1001, 19200000ULL) == 0);
    assert(lift_thread_tick_delta(&st, 0x1001, 28800000ULL) == 9600000ULL);
    assert(lift_thread_ticks_to_ms(9600000ULL, 19200000ULL) == 500ULL);
    /* Handle reused in same slot -> reset delta to 0 */
    assert(lift_thread_tick_delta(&st, 0x1002, 50000000ULL) == 0);
    assert(lift_thread_tick_delta(&st, 0x1002, 51920000ULL) == 1920000ULL);
    assert(lift_thread_ticks_to_ms(1920000ULL, 19200000ULL) == 100ULL);

    uint64_t last = 0; LiftThreadTickPrev retained = {0, 0};
    assert(lift_thread_sample_retained(&retained, &last, 1, 100, 1, 0) == 0);
    assert(lift_thread_sample_retained(&retained, &last, 1, 150, 1, 0) == 50);
    assert(lift_thread_sample_retained(&retained, &last, 1, 150, 1, 1) == 50);
    assert(lift_thread_sample_retained(&retained, &last, 1, 0, 0, 1) == 50);
    assert(lift_thread_sample_retained(&retained, &last, 2, 10, 1, 0) == 0);
    /* 6. SAMPLER formatting: top-4 sorted descending + cpu_top=none case */
    LiftThreadCpuDelta guests[5] = {
        {2, 10, 192000},
        {5, 80, 1536000},
        {1, 35, 672000},
        {9, 120, 2304000},
        {4, 50, 960000},
    };
    char buf[256];
    int n = lift_thread_cpu_format(buf, sizeof buf, 42, 18, 7, guests, 5);
    assert(n > 0);
    assert(strcmp(buf, "cpu_main_ms=42 cpu_cp_ms=18 cpu_pend_ms=7 cpu_top=t9:120ms,t5:80ms,t4:50ms,t1:35ms") == 0);

    n = lift_thread_cpu_format(buf, sizeof buf, 10, 2, 0, NULL, 0);
    assert(n > 0);
    assert(strcmp(buf, "cpu_main_ms=10 cpu_cp_ms=2 cpu_pend_ms=0 cpu_top=none") == 0);

    printf("T466_HOST_UNIT_TESTS PASS (affinity + SAMPLER CPU format)\n");
    return 0;
}
