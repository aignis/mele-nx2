#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "../../runtime/bare/hle_call.h"
#ifdef _WIN32
#include <process.h>
#include <windows.h>
typedef HANDLE test_thread;
#define THREAD_CREATE(t, f, a) (((*(t) = (HANDLE)_beginthreadex(0, 0, (unsigned (__stdcall *)(void *))(f), (a), 0, 0)) != 0) ? 0 : -1)
#define THREAD_JOIN(t, r) do { WaitForSingleObject((t), INFINITE); CloseHandle(t); (r) = 0; } while (0)
#define THREAD_RET unsigned __stdcall
#else
#include <pthread.h>
typedef pthread_t test_thread;
#define THREAD_CREATE(t, f, a) pthread_create((t), 0, (f), (a))
#define THREAD_JOIN(t, r) pthread_join((t), (r))
#define THREAD_RET void *
#endif

uint8_t guest[4096];
void me1_memcpy_note(uint64_t n) { (void)n; }
int me1_math_dispatch_frame(const char*n,const uint64_t*a,uint64_t*r,uint64_t z,LiftHleResult*f){(void)n;(void)a;(void)r;(void)z;(void)f;return 0;}
extern uint64_t hle_dispatch(const char *, const uint64_t *);

static uint64_t open_at(uint64_t out, uint64_t path) {
    uint64_t a[12] = {0};
    a[5] = 0; a[4] = out; a[3] = path;
    return hle_dispatch("sceFiosFHOpenSync", a);
}
static uint64_t stat_at(uint64_t path, uint64_t out) {
    uint64_t a[12] = {0};
    a[4] = path; a[3] = out;
    return hle_dispatch("sceFiosStatSync", a);
}
static uint64_t async_dir_open(uint64_t path) {
    uint64_t a[12] = {0};
    a[4] = 128; a[3] = path; a[2] = 0; a[10] = 0;
    return hle_dispatch("sceFiosDHOpen", a);
}
static uint64_t op_wait(uint64_t op) {
    uint64_t a[12] = {0};
    a[5] = op;
    return hle_dispatch("sceFiosOpWait", a);
}
static THREAD_RET thread_open(void *v) {
    uint64_t out = *(uint64_t *)v;
    uintptr_t ret = (uintptr_t)open_at(out, 32);
#ifdef _WIN32
    return (unsigned)ret;
#else
    return (void *)ret;
#endif
}

int main(void) {
    memcpy(guest + 32, "/app0/OrbisTOC.bin", 19);
    if (open_at(16, 32) != 0 || *(uint32_t *)(guest + 16) != 1) return 1;

    memset(guest + 256, 0xaa, 0x40);
    if (stat_at(32, 256) != 0) return 10;
    for (unsigned i = 0; i < 0x40; i++) {
        uint8_t expected = i == 0 ? 7 : 0;
        if (guest[256 + i] != expected) return 11;
    }
    memcpy(guest + 80, "/app0/", 7);
    memset(guest + 320, 0xaa, 0x40);
    if (stat_at(80, 320) != 0) return 12;
    for (unsigned i = 0; i < 0x40; i++) {
        uint8_t expected = i == 0x20 ? 1 : 0;
        if (guest[320 + i] != expected) return 13;
    }

    for (unsigned i = 0; i < 40; i++) {
        uint64_t op = async_dir_open(80);
        if (!op || op_wait(op) != UINT64_C(0xffffffff80820008)) return 14;
    }

    memset(guest + 4090, 'x', 6);
    if (open_at(24, 4090) != UINT64_C(0xffffffff80820006)) return 2;
    if (*(uint32_t *)(guest + 24) != 0) return 3;

    memset(guest + 1000, 'y', 1024);
    if (open_at(24, 1000) != UINT64_C(0xffffffff80820018)) return 8;
    if (*(uint32_t *)(guest + 24) != 0) return 9;

    if (open_at(4094, 32) != UINT64_C(0xffffffff80820006)) return 4;

    test_thread t1, t2;
    uint64_t out1 = 128, out2 = 132;
    if (THREAD_CREATE(&t1, thread_open, &out1) ||
        THREAD_CREATE(&t2, thread_open, &out2)) return 5;
    void *r1, *r2;
#ifdef _WIN32
    THREAD_JOIN(t1, r1); THREAD_JOIN(t2, r2);
#else
    THREAD_JOIN(t1, &r1); THREAD_JOIN(t2, &r2);
#endif
    if ((uintptr_t)r1 || (uintptr_t)r2) return 6;
    if (!*(uint32_t *)(guest + 128) || !*(uint32_t *)(guest + 132) ||
        *(uint32_t *)(guest + 128) == *(uint32_t *)(guest + 132)) {
        fprintf(stderr, "handles %u %u\n", *(uint32_t *)(guest + 128), *(uint32_t *)(guest + 132));
        return 7;
    }
    puts("fios_contract: PASS");
    return 0;
}
