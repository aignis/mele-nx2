#include <switch.h>
#include <stdint.h>
#include <stdio.h>

static bool g_yield_logged;
static bool g_oodle_logged;

void me1_yield(void) {
    if (!g_yield_logged) {
        g_yield_logged = true;
        puts("LIFT_HLE_UNIMPL me1_yield");
    }
    svcSleepThread(0);
}

int64_t me1_oodle_decompress_guest(uint64_t src, uint64_t src_len,
                                   uint64_t dst, uint64_t dst_len,
                                   unsigned char *base) {
    (void)src;
    (void)src_len;
    (void)dst;
    (void)dst_len;
    (void)base;
    if (!g_oodle_logged) {
        g_oodle_logged = true;
        puts("LIFT_HLE_UNIMPL oodle");
    }
    return 0;
}
