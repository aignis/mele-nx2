/* T1 host observer: count existing dispatch diagnostics without changing guest code. */
#include <stdint.h>
extern int me1_current_slot(void);
extern uint64_t __real_me1_diag_block(uint64_t block);
static volatile uint64_t blocks[49];

uint64_t __wrap_me1_diag_block(uint64_t block) {
    int index = me1_current_slot() + 1;
    if ((unsigned)index < 49) blocks[index]++;
    return __real_me1_diag_block(block);
}

/* Existing host_sample reads these aligned counters from SIGALRM on the same thread. */
uint64_t me1_host_loop_probe_blocks(int slot) {
    unsigned index = (unsigned)(slot + 1);
    return index < 49 ? blocks[index] : 0;
}
