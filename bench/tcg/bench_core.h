/* Shared benchmark kernels: the exact same C source is compiled for the x86-64 host
 * (native_x64.c) and for bare-metal AArch64 under QEMU (bare_a64.c), with the same clang
 * and -O2, so both run the same algorithm with the same iteration counts.
 *
 *   arith: N iterations of a 64-bit LCG + xor/shift/add mix (one dependency chain, so the
 *          loop cannot be collapsed or vectorised). An empty asm barrier per iteration keeps
 *          the compiler from rewriting the loop differently per target.
 *   copy:  COPY_REPS passes of a 64-bit word copy over COPY_BYTES (64 MiB), written as an
 *          explicit loop (built with -fno-builtin, so it is not turned into a libc memcpy:
 *          the bare target has none and the comparison must stay like for like).
 */
#ifndef BENCH_CORE_H
#define BENCH_CORE_H
#include <stdint.h>

#ifndef N_ITERS
#define N_ITERS 300000000ull
#endif
#define COPY_BYTES (64ull * 1024ull * 1024ull)
#define COPY_REPS 4u

static inline uint64_t bench_arith(uint64_t n, uint64_t seed) {
    uint64_t x = seed, y = 0x9e3779b97f4a7c15ull;
    for (uint64_t i = 0; i < n; i++) {
        x = x * 6364136223846793005ull + 1442695040888963407ull;
        y ^= x >> 29;
        y += x << 7;
        __asm__ volatile("" : "+r"(x), "+r"(y));
    }
    return x ^ y;
}

/* returns a checksum of dst so the copy cannot be elided */
static inline uint64_t bench_copy(uint64_t *dst, const uint64_t *src, uint64_t words,
                                  unsigned reps) {
    uint64_t sum = 0;
    for (unsigned r = 0; r < reps; r++) {
        for (uint64_t i = 0; i < words; i++) dst[i] = src[i];
        __asm__ volatile("" ::: "memory");
        sum += dst[(r * 7919u) % words];
    }
    return sum;
}

static inline void bench_fill(uint64_t *p, uint64_t words) {
    uint64_t v = 1;
    for (uint64_t i = 0; i < words; i++) { v = v * 2862933555777941757ull + 3037000493ull; p[i] = v; }
}
#endif
