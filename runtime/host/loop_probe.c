#define _GNU_SOURCE
#include <inttypes.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <time.h>
#include <unistd.h>
#include "lift_guest_arena.h"

#define HOST_THREAD_SLOTS 48
#define MAIN_INDEX HOST_THREAD_SLOTS

extern int me1_current_slot(void);
volatile uint64_t me1_loop_probe_entries;
volatile uint64_t me1_loop_probe_exits;
static _Atomic uint64_t block_counts[HOST_THREAD_SLOTS + 1];
static _Atomic uint64_t last_blocks[HOST_THREAD_SLOTS + 1];

/* Counts me1_diag_block dispatcher entries (indirect guest block transitions). */
void me1_loop_probe_block(uint64_t block) {
    int slot = me1_current_slot();
    unsigned index = (slot < 0 || slot >= HOST_THREAD_SLOTS) ? MAIN_INDEX : (unsigned)slot;
    atomic_store_explicit(&last_blocks[index], block, memory_order_relaxed);
    atomic_fetch_add_explicit(&block_counts[index], 1, memory_order_relaxed);
}
uint64_t me1_host_loop_probe_blocks(int slot) {
    unsigned index = (slot < 0 || slot >= HOST_THREAD_SLOTS) ? MAIN_INDEX : (unsigned)slot;
    return atomic_load_explicit(&block_counts[index], memory_order_relaxed);
}
static uint64_t worker_blocks(void) {
    uint64_t total = 0;
    for (unsigned i = 0; i < HOST_THREAD_SLOTS; i++) total += atomic_load_explicit(&block_counts[i], memory_order_relaxed);
    return total;
}
void me1_host_loop_probe_report(uint64_t r12, uint32_t value) {
    struct timespec ts = {0};
    clock_gettime(CLOCK_MONOTONIC, &ts);
    uint64_t tick_ns = (uint64_t)ts.tv_sec * 1000000000ull + (uint64_t)ts.tv_nsec;
    uint64_t entries = __atomic_load_n(&me1_loop_probe_entries, __ATOMIC_RELAXED);
    uint64_t exits = __atomic_load_n(&me1_loop_probe_exits, __ATOMIC_RELAXED);
    dprintf(STDOUT_FILENO,
            "HOST_LOOP_PROBE n=%" PRIu64 " slot=%d r12=0x%" PRIx64 " value=0x%08" PRIx32
            " tick_ns=%" PRIu64 " blocks_main=%" PRIu64 " blocks_workers=%" PRIu64 " exits=%" PRIu64 "\n",
            entries, me1_current_slot(), r12, value, tick_ns, me1_host_loop_probe_blocks(-1), worker_blocks(), exits);
}
void me1_host_loop_probe_dump(void) {
    uint64_t entries = __atomic_load_n(&me1_loop_probe_entries, __ATOMIC_RELAXED);
    uint64_t exits = __atomic_load_n(&me1_loop_probe_exits, __ATOMIC_RELAXED);
    printf("HOST_LOOP_FINAL entries=%" PRIu64 " exits=%" PRIu64 " blocks_main=%" PRIu64 " blocks_workers=%" PRIu64 "\n",
           entries, exits, me1_host_loop_probe_blocks(-1), worker_blocks());
    for (unsigned i = 0; i < HOST_THREAD_SLOTS + 1; i++) {
        uint64_t blocks = atomic_load_explicit(&block_counts[i], memory_order_relaxed);
        if (blocks) printf("HOST_LOOP_THREAD slot=%d blocks=%" PRIu64 " last_block=0x%" PRIx64 "\n",
                           i == MAIN_INDEX ? -1 : (int)i, blocks, atomic_load_explicit(&last_blocks[i], memory_order_relaxed));
    }
    fflush(stdout);
}