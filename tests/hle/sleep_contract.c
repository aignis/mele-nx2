/* Contract test for the deadline-based sleep shims (sceKernelNanosleep, nanosleep,
 * sceKernelUsleep, usleep, sceKernelSleep, sleep).
 *
 * Elapsed time is measured on the HLE clock itself (sceKernelGetProcessTimeCounter and
 * its frequency), the same clock the shims wait on, so the check is deterministic on the
 * host. Each call must return 0 and take at least the requested time (no upper bound
 * beyond a generous 2x + 1 ms, since the wait only ends on a yield boundary).
 *
 * Build/run with tests/test_sleep_shims.py (it compiles this file with libc_shims.c).
 */
#include <stdint.h>
#include <stdio.h>
#include <string.h>

uint8_t guest[96u * 1024u * 1024u];

extern uint64_t hle_dispatch(const char *name, const uint64_t *a);

#define TS 0x1000u
#define REM 0x1100u

static uint64_t call(const char *name, uint64_t rdi, uint64_t rsi) {
    uint64_t a[18] = {0};
    a[5] = rdi; a[4] = rsi;
    return hle_dispatch(name, a);
}

static uint64_t now_ns(void) {
    uint64_t f = call("sceKernelGetProcessTimeCounterFrequency", 0, 0);
    uint64_t c = call("sceKernelGetProcessTimeCounter", 0, 0);
    return f ? (c / f) * 1000000000u + (c % f) * 1000000000u / f : 0;
}

static int timed(const char *label, const char *name, uint64_t rdi, uint64_t rsi,
                 uint64_t want_ns) {
    uint64_t t0 = now_ns();
    uint64_t r = call(name, rdi, rsi);
    uint64_t dt = now_ns() - t0;
    int ok = r == 0 && dt >= want_ns && dt <= want_ns * 2 + 1000000u;
    printf("%s: %s (ret=%llu want_ns=%llu got_ns=%llu)\n", label, ok ? "PASS" : "FAIL",
           (unsigned long long)r, (unsigned long long)want_ns, (unsigned long long)dt);
    return ok;
}

static void set_ts(int64_t sec, int64_t nsec) {
    memcpy(guest + TS, &sec, 8);
    memcpy(guest + TS + 8, &nsec, 8);
}

int main(void) {
    int ok = 1;

    set_ts(0, 2500000);                                   /* 2.5 ms */
    memset(guest + REM, 0x55, 16);
    ok &= timed("nanosleep-2.5ms", "sceKernelNanosleep", TS, REM, 2500000u);
    {
        int64_t rem[2];
        memcpy(rem, guest + REM, 16);
        int z = rem[0] == 0 && rem[1] == 0;
        printf("nanosleep-rmtp: %s\n", z ? "PASS" : "FAIL");
        ok &= z;
    }
    set_ts(1, 0);
    ok &= timed("nanosleep-1s", "sceKernelNanosleep", TS, 0, 1000000000u);
    set_ts(0, 0);
    ok &= timed("nanosleep-zero", "nanosleep", TS, 0, 0);

    set_ts(0, 1000000000);                                /* nsec out of range */
    {
        uint64_t r = call("sceKernelNanosleep", TS, 0);
        int e = r == 0x80020016ull;
        printf("nanosleep-einval: %s\n", e ? "PASS" : "FAIL");
        ok &= e;
    }

    ok &= timed("usleep-3000", "sceKernelUsleep", 3000, 0, 3000000u);
    ok &= timed("libc-usleep-500", "usleep", 500, 0, 500000u);
    ok &= timed("sleep-1", "sceKernelSleep", 1, 0, 1000000000u);
    ok &= timed("libc-sleep-1", "sleep", 1, 0, 1000000000u);

    printf("sleep-contract: %s\n", ok ? "PASS" : "FAIL");
    return ok ? 0 : 1;
}
