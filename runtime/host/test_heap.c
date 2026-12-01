/* Host test for runtime/switch/source/lift_heap_core.c (no guest needed).
 *   clang -O1 -I../switch/source test_heap.c ../switch/source/lift_heap_core.c -o test_heap && ./test_heap
 *   (aarch64: aarch64-linux-gnu-gcc ... + qemu-aarch64-static, same command line)
 * Checks: invariants after random malloc/calloc/memalign/realloc/free sequences against a shadow model (no overlap,
 * contents preserved, alignment), coalescing back to an empty heap, bounded footprint under churn (the case the bare
 * first-fit allocator fails), out-of-memory recovery, and rejection of invalid / double frees. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "lift_heap_core.h"

static int g_fail;
#define CHECK(c) do { if (!(c)) { printf("FAIL %s:%d %s\n", __FILE__, __LINE__, #c); g_fail++; } } while (0)

#define ARENA (64ull << 20)
#define BASE 0x1000ull

typedef struct { uint64_t p, n; uint8_t seed; } Live;

static uint64_t rng_state = 0x1234567ull;
static uint64_t rnd(void) { rng_state = rng_state * 6364136223846793005ull + 1442695040888963407ull; return rng_state >> 33; }

static void fill(uint8_t *mem, uint64_t p, uint64_t n, uint8_t seed) {
    for (uint64_t i = 0; i < n; i += 1 + (i >> 6)) mem[p + i] = (uint8_t)(seed + i);
}
static int verify(const uint8_t *mem, uint64_t p, uint64_t n, uint8_t seed) {
    for (uint64_t i = 0; i < n; i += 1 + (i >> 6)) if (mem[p + i] != (uint8_t)(seed + i)) return 0;
    return 1;
}

static void test_basic(void) {
    uint8_t *mem = (uint8_t *)calloc(1, ARENA);
    LiftHeap h;
    lift_heap_init(&h, mem, BASE, ARENA);
    uint64_t a = lift_heap_malloc(&h, 100), b = lift_heap_malloc(&h, 200), c = lift_heap_malloc(&h, 300);
    CHECK(a && b && c && a % 16 == 0 && b % 16 == 0 && c % 16 == 0);
    CHECK(a + 100 <= b - 16 && b + 200 <= c - 16);
    CHECK(lift_heap_check(&h) == 0);
    CHECK(lift_heap_usable_size(&h, a) >= 100);
    CHECK(lift_heap_free(&h, b));
    CHECK(lift_heap_check(&h) == 0);
    CHECK(!lift_heap_free(&h, b));                 /* double free ignored */
    CHECK(!lift_heap_free(&h, 0x10));              /* not ours */
    CHECK(!lift_heap_free(&h, a + 8));             /* misaligned */
    uint64_t b2 = lift_heap_malloc(&h, 150);       /* reuses the hole (b's block split) */
    CHECK(b2 == b);
    CHECK(lift_heap_free(&h, a) && lift_heap_free(&h, b2) && lift_heap_free(&h, c));
    CHECK(lift_heap_check(&h) == 0);
    CHECK(h.top == h.base && h.live_bytes == 0 && h.free_bytes == 0);     /* everything coalesced into top */
    CHECK(lift_heap_malloc(&h, 0) != 0);                                  /* malloc(0) -> 1 byte */
    uint64_t z = lift_heap_calloc(&h, 7, 13);
    int zero = 1; for (int i = 0; i < 91; i++) zero &= mem[z + i] == 0;
    CHECK(z && zero);
    CHECK(lift_heap_calloc(&h, ~0ull, 2) == 0);                           /* overflow */
    CHECK(lift_heap_malloc(&h, ~0ull) == 0);
    free(mem);
}

static void test_memalign_realloc(void) {
    uint8_t *mem = (uint8_t *)calloc(1, ARENA);
    LiftHeap h;
    lift_heap_init(&h, mem, BASE, ARENA);
    for (uint64_t al = 32; al <= 1u << 20; al <<= 1) {
        uint64_t keep = lift_heap_malloc(&h, 48);
        uint64_t p = lift_heap_memalign(&h, al, 1000);
        CHECK(p && p % al == 0 && lift_heap_usable_size(&h, p) >= 1000);
        fill(mem, p, 1000, 7);
        CHECK(lift_heap_check(&h) == 0);
        CHECK(verify(mem, p, 1000, 7));
        CHECK(lift_heap_free(&h, p) && lift_heap_free(&h, keep));
        CHECK(lift_heap_check(&h) == 0);
        CHECK(h.top == h.base);
    }
    uint64_t p = lift_heap_malloc(&h, 64);
    fill(mem, p, 64, 3);
    uint64_t q = lift_heap_realloc(&h, p, 5000);           /* grows (in place into top) */
    CHECK(q && verify(mem, q, 64, 3));
    uint64_t guard = lift_heap_malloc(&h, 32);             /* now q cannot grow in place */
    uint64_t r = lift_heap_realloc(&h, q, 100000);
    CHECK(r && r != q && verify(mem, r, 64, 3));
    CHECK(lift_heap_check(&h) == 0);
    uint64_t s = lift_heap_realloc(&h, r, 40);             /* shrinks in place */
    CHECK(s == r && verify(mem, s, 40, 3));
    CHECK(lift_heap_realloc(&h, 0, 10) != 0);              /* realloc(NULL) = malloc */
    CHECK(lift_heap_realloc(&h, 0x20, 10) == 0);           /* foreign pointer */
    CHECK(lift_heap_realloc(&h, s, 0) == s);               /* bare compatibility: kept */
    CHECK(lift_heap_check(&h) == 0);
    lift_heap_free(&h, guard);
    free(mem);
}

static void test_random(unsigned long ops, uint64_t max_size, int keep_target) {
    uint8_t *mem = (uint8_t *)calloc(1, ARENA);
    LiftHeap h;
    lift_heap_init(&h, mem, BASE, ARENA);
    enum { MAXL = 20000 };
    static Live live[MAXL];
    int nlive = 0;
    uint64_t peak_live = 0;
    for (unsigned long op = 0; op < ops; op++) {
        unsigned r = (unsigned)(rnd() % 100);
        if (nlive < keep_target / 2 || (r < 45 && nlive < MAXL)) {
            uint64_t n = rnd() % 8 ? 1 + rnd() % 300 : 1 + rnd() % max_size;
            uint64_t p;
            unsigned k = (unsigned)(rnd() % 10);
            if (k == 0) { uint64_t al = 32ull << (rnd() % 8); p = lift_heap_memalign(&h, al, n); CHECK(!p || p % al == 0); }
            else if (k == 1) { p = lift_heap_calloc(&h, 1, n); if (p) for (uint64_t i = 0; i < n; i += 1 + (i >> 5)) CHECK(mem[p + i] == 0); }
            else p = lift_heap_malloc(&h, n);
            if (!p) continue;
            CHECK(lift_heap_usable_size(&h, p) >= n);
            uint8_t seed = (uint8_t)rnd();
            fill(mem, p, n, seed);
            live[nlive++] = (Live){p, n, seed};
        } else if (r < 55 && nlive) {                                     /* realloc */
            int i = (int)(rnd() % (unsigned)nlive);
            uint64_t n = 1 + rnd() % (max_size / 2 + 1);
            uint64_t np = lift_heap_realloc(&h, live[i].p, n);
            if (np) {
                uint64_t keep = n < live[i].n ? n : live[i].n;
                CHECK(verify(mem, np, keep, live[i].seed));
                live[i].p = np; live[i].n = n; live[i].seed = (uint8_t)rnd();
                fill(mem, np, n, live[i].seed);
            }
        } else if (nlive) {                                               /* free */
            int i = (int)(rnd() % (unsigned)nlive);
            CHECK(verify(mem, live[i].p, live[i].n, live[i].seed));
            CHECK(lift_heap_free(&h, live[i].p));
            live[i] = live[--nlive];
        }
        if (h.live_bytes > peak_live) peak_live = h.live_bytes;
        if ((op & 255) == 0) {
            int c = lift_heap_check(&h);
            if (c) { printf("heap check code %d at op %lu\n", c, op); CHECK(c == 0); break; }
        }
    }
    CHECK(lift_heap_check(&h) == 0);
    for (int i = 0; i < nlive; i++) {                                      /* no overlap and contents intact */
        CHECK(verify(mem, live[i].p, live[i].n, live[i].seed));
        for (int j = i + 1; j < nlive && j < i + 64; j++)
            CHECK(live[i].p + live[i].n <= live[j].p - 0 || live[j].p + live[j].n <= live[i].p - 0);
    }
    printf("random ops=%lu live=%d peak_live=%llu top=%llu free_bytes=%llu fail=%llu bad_free=%llu\n", ops, nlive,
           (unsigned long long)peak_live, (unsigned long long)(h.peak_top - h.base), (unsigned long long)h.free_bytes,
           (unsigned long long)h.n_fail, (unsigned long long)h.n_bad_free);
    CHECK(h.n_bad_free == 0);
    CHECK((h.peak_top - h.base) < peak_live * 2 + (4ull << 20));           /* footprint stays near the live set */
    for (int i = 0; i < nlive; i++) CHECK(lift_heap_free(&h, live[i].p));
    CHECK(lift_heap_check(&h) == 0 && h.top == h.base && h.live_bytes == 0 && h.free_bytes == 0);
    free(mem);
}

/* The failure mode of the bare allocator: steady churn with a stable live set must not grow the heap. */
static void test_churn_bounded(void) {
    uint8_t *mem = (uint8_t *)calloc(1, ARENA);
    LiftHeap h;
    lift_heap_init(&h, mem, BASE, ARENA);
    enum { SLOTS = 4000 };
    static uint64_t slot[SLOTS];
    memset(slot, 0, sizeof slot);
    uint64_t live_max = 0;
    for (unsigned long i = 0; i < 2000000ul; i++) {
        unsigned s = (unsigned)(rnd() % SLOTS);
        if (slot[s]) lift_heap_free(&h, slot[s]);
        uint64_t n = (rnd() % 16) ? 16 + rnd() % 512 : 4096 + rnd() % 60000;
        slot[s] = lift_heap_malloc(&h, n);
        CHECK(slot[s] != 0);
        if (h.live_bytes > live_max) live_max = h.live_bytes;
    }
    CHECK(lift_heap_check(&h) == 0);
    printf("churn live_max=%llu footprint=%llu (bare first-fit would grow with the churn)\n",
           (unsigned long long)live_max, (unsigned long long)(h.peak_top - h.base));
    CHECK((h.peak_top - h.base) < live_max * 3 / 2 + (1ull << 20));
    free(mem);
}

static void test_oom(void) {
    enum { SMALL = 1 << 20 };
    uint8_t *mem = (uint8_t *)calloc(1, SMALL);
    LiftHeap h;
    lift_heap_init(&h, mem, BASE, SMALL);
    uint64_t ps[64]; int n = 0;
    while (n < 64) { uint64_t p = lift_heap_malloc(&h, 20000); if (!p) break; ps[n++] = p; }
    CHECK(n > 40 && n < 64);
    CHECK(lift_heap_malloc(&h, 20000) == 0 && h.n_fail > 0);
    CHECK(lift_heap_check(&h) == 0);
    for (int i = 0; i < n; i += 2) CHECK(lift_heap_free(&h, ps[i]));
    CHECK(lift_heap_check(&h) == 0);
    CHECK(lift_heap_malloc(&h, 20000) != 0);               /* a hole is reused after OOM */
    for (int i = 1; i < n; i += 2) CHECK(lift_heap_free(&h, ps[i]));
    CHECK(lift_heap_check(&h) == 0);
    CHECK(lift_heap_malloc(&h, SMALL / 2) != 0);           /* coalesced: a big block fits again */
    free(mem);
}

int main(void) {
    test_basic();
    test_memalign_realloc();
    test_random(300000, 4000, 800);
    test_random(300000, 200000, 300);
    test_churn_bounded();
    test_oom();
    printf(g_fail ? "HEAP_TEST FAIL (%d)\n" : "HEAP_TEST PASS\n", g_fail);
    return g_fail ? 1 : 0;
}
