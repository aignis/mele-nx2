#include "lift_guest_arena.h"
#include <stdio.h>
#include <string.h>
#include <errno.h>
#ifdef __SWITCH__
#include <switch.h>
/* Switch: libnx's default heap is tiny; ask the kernel for arena + a malloc heap in one
 * svcSetHeapSize and hand libnx only the tail. UNTESTED on hardware (no console access). */
#define LIFT_MALLOC_HEAP (192ull * 1024ull * 1024ull)
static uint8_t *g_arena_switch;
void __libnx_initheap(void) {
    extern void *fake_heap_start, *fake_heap_end;
    void *addr = NULL;
    u64 total = LIFT_GUEST_SIZE + LIFT_MALLOC_HEAP + 0x200000ull;
    if (R_SUCCEEDED(svcSetHeapSize(&addr, total))) {
        g_arena_switch = (uint8_t *)(((uintptr_t)addr + 0xfffu) & ~0xfffull);
        fake_heap_start = g_arena_switch + LIFT_GUEST_SIZE;
        fake_heap_end = (uint8_t *)addr + total;
    } else {   /* fall back to a normal small heap; lift_arena_map will report failure */
        if (R_SUCCEEDED(svcSetHeapSize(&addr, 0x2000000))) { fake_heap_start = addr; fake_heap_end = (uint8_t *)addr + 0x2000000; }
    }
}
int lift_arena_map(void) { if (!g_arena_switch) return -ENOMEM; guest = g_arena_switch; return 0; }
#else
#include <sys/mman.h>
int lift_arena_map(void) {
    void *p = mmap(NULL, LIFT_GUEST_SIZE, PROT_READ | PROT_WRITE,
                   MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0);
    if (p == MAP_FAILED) return -errno;
    guest = (uint8_t *)p;
    return 0;
}
#endif

long lift_arena_load_image(const char *path) {
    FILE *f = fopen(path, "rb");
    if (!f) return -errno;
    fseek(f, 0, SEEK_END);
    long n = ftell(f);
    fseek(f, 0, SEEK_SET);
    if (n < 0 || (unsigned long long)n > LIFT_ARGS_OFF) { fclose(f); return -EFBIG; }
    size_t got = fread(guest, 1, (size_t)n, f);
    fclose(f);
    return got == (size_t)n ? n : -EIO;
}

extern void me1_threads_init(uint64_t tls_base);
void lift_arena_init_state(void) {
    me1_threads_init(LIFT_TLS_OFF);
    uint8_t *args = guest + LIFT_ARGS_OFF;
    uint64_t *argv = (uint64_t *)(void *)(guest + LIFT_ARGS_OFF + 0x40);
    const char *nm = "/app0/ME1/LTCG-BioGame.elf";
    memcpy(guest + LIFT_ARGS_OFF + 0x80, nm, strlen(nm) + 1);
    argv[0] = LIFT_ARGS_OFF + 0x80;
    argv[1] = 0;
    *(uint32_t *)args = 1;
    *(uint64_t *)(args + 8) = LIFT_ARGS_OFF + 0x40;
    uint8_t *tcb = guest + LIFT_TLS_OFF;
    memset(tcb, 0, 0x200);
    /* x27 models x86 FS.  Code around 0x1633210 reads FS:[0] as the
     * current TCB/context pointer before indexing it, so it must be the
     * guest-relative self pointer rather than the zero-filled default. */
    *(uint64_t *)(void *)tcb = LIFT_TLS_OFF;
    *(uint64_t *)(tcb + 0x70) = LIFT_TLS_OFF;
    *(uint64_t *)(void *)(guest + 0x2646958u) = 1;   /* crt "initialised" flag, same experiment as pd3_entry.c */
}
