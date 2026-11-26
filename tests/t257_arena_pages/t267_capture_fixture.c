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
    t257_snapshot("capture_fixture", 1);
    t257_stop("fixture");
    puts("T267_CAPTURE_FIXTURE PASS diagnostic=0 guest_read_write=1 bytes=42");
    return 0;
}
