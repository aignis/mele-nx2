#define _GNU_SOURCE
#include <sys/mman.h>
#include <assert.h>
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include "t257_page_census.h"
#include "../../runtime/switch/source/lift_render_job.c"
uint8_t *guest;
int main(int argc, char **argv) {
    assert(argc == 2);
    guest = mmap(NULL, 1<<20, PROT_READ|PROT_WRITE, MAP_PRIVATE|MAP_ANONYMOUS, -1, 0);
    assert(guest != MAP_FAILED);
    uint32_t *cmd = (uint32_t *)(guest + 4096);
    cmd[0] = 0x80000000u; cmd[1] = 0x80000000u;
    guest[8192] = 42;
    assert(t257_begin_range(guest, 1<<20, argv[1]) == 0);
    g_guest = guest; g_guest_size = 1<<20;
    setenv("T267_CAREER", "1", 1);
    setenv("ME1_JOBDUMP_DIR", argv[1], 1); setenv("ME1_JOBDUMP", "1", 1);
    T257Totals before, after; t257_totals(&before);
    LiftRenderSpan span = {4096, 2};
    jobdump_write(1, &span, 1);
    unsigned char b = 0; assert(jobdump_peek(&b,8192,1) && b == 42);
    t257_totals(&after);
    assert(before.touched == 0 && after.touched == 0 && after.faults == 0);
    volatile unsigned char value = guest[8192]; assert(value == 42);
    guest[8192] = 43;
    t257_totals(&after); assert(after.touched == 1 && after.reads == 1 && after.writes == 1);
    setenv("T257_STAGE", "menu", 1);
    t257_after_flip(100,106,28); t257_after_flip(101,39,21);
    extern uint32_t t267_pad_buttons(uint64_t);
    extern void t267_thread_event(int,uint64_t,uint64_t,int);
    assert(t267_pad_buttons(1000000) == 0);
    assert(t267_pad_buttons(6000000) == 0x4000);
    t267_thread_event(16,0x5eba90,100,0); t267_thread_event(17,0x60b6d0,101,0);
    t257_after_flip(102,15,9);
    assert(t267_pad_buttons(11000000) == 0);
    t267_thread_event(16,0x5eba90,99,1); t267_thread_event(17,0x60b6d0,98,1);
    /* Wrong generations cannot arm the end marker. Loading capture still requested. */
    assert(t257_before_flip(103) == 1); assert(t257_active());
    t267_thread_event(16,0x5eba90,100,1); t267_thread_event(17,0x60b6d0,101,1);
    assert(t257_before_flip(104) == 1); t257_after_flip(104,0,0);
    assert(t257_before_flip(105) == 1); t257_after_flip(105,106,28);
    assert(t257_before_flip(106) == 1); t257_after_flip(106,85,28);
    assert(t257_before_flip(107) == 1); t257_after_flip(107,85,28);
    assert(t257_active());
    assert(t257_before_flip(108) == 1); assert(!t257_active());
    assert(t257_before_flip(109) == 0);
    t257_snapshot("capture_fixture", 1);
    t257_stop("fixture");
    puts("T267_CAPTURE_FIXTURE PASS diagnostic=0 guest_read_write=1 bytes=42");
    return 0;
}
