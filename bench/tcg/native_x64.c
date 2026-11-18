/* Native x86-64 (Windows) side of the TCG benchmark. Times bench_core.h with
 * QueryPerformanceCounter and prints the same lines as bare_a64.c. */
#include <stdio.h>
#include <stdlib.h>
#include <windows.h>
#include "bench_core.h"

static double secs(LARGE_INTEGER a, LARGE_INTEGER b, LARGE_INTEGER f) {
    return (double)(b.QuadPart - a.QuadPart) / (double)f.QuadPart;
}

int main(void) {
    LARGE_INTEGER f, t0, t1;
    QueryPerformanceFrequency(&f);
    uint64_t words = COPY_BYTES / 8;
    uint64_t *src = (uint64_t *)_aligned_malloc(COPY_BYTES, 64);
    uint64_t *dst = (uint64_t *)_aligned_malloc(COPY_BYTES, 64);
    if (!src || !dst) { fprintf(stderr, "alloc failed\n"); return 1; }
    bench_fill(src, words);
    bench_fill(dst, words);   /* touch every page before timing */

    QueryPerformanceCounter(&t0);
    uint64_t ra = bench_arith(N_ITERS, 12345);
    QueryPerformanceCounter(&t1);
    double sa = secs(t0, t1, f);

    QueryPerformanceCounter(&t0);
    uint64_t rc = bench_copy(dst, src, words, COPY_REPS);
    QueryPerformanceCounter(&t1);
    double sc = secs(t0, t1, f);

    printf("platform=native-x86_64 iters=%llu copy_bytes=%llu reps=%u\n",
           (unsigned long long)N_ITERS, (unsigned long long)COPY_BYTES, COPY_REPS);
    printf("arith_us=%llu arith_check=0x%016llx\n", (unsigned long long)(sa * 1e6), (unsigned long long)ra);
    printf("copy_us=%llu copy_check=0x%016llx\n", (unsigned long long)(sc * 1e6), (unsigned long long)rc);
    _aligned_free(src); _aligned_free(dst);
    return 0;
}
