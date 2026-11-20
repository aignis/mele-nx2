#include <stdint.h>
#include <stdio.h>
extern int me1_current_slot(void);
extern uint64_t me1_threads_current_guest_fn(void);
static uint64_t blocks[49], last[49], fn[49];
void host_thread_probe_block(uint64_t rip) {
    int slot=me1_current_slot(); unsigned i=(slot<0 || slot>=48)?48u:(unsigned)slot;
    blocks[i]++; last[i]=rip; fn[i]=me1_threads_current_guest_fn();
}
void host_thread_probe_dump(void) {
    for (unsigned i=0;i<49;i++) if(blocks[i])
        printf("THREAD_BLOCKS slot=%d fn=0x%llx indirect_blocks=%llu last=0x%llx\n",i==48?-1:(int)i,(unsigned long long)fn[i],(unsigned long long)blocks[i],(unsigned long long)last[i]);
    fflush(stdout);
}
