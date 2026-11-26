/* T257 fixture: exercises the first-touch census on a 256-page arena under qemu-aarch64.
 * Page plan (checked by run.py from the snapshot):
 *   0 untouched after begin (pre-begin memset excluded)   1 read          2 write only
 *   3 read then write                                    4 atomic add    5-6 read() into the arena
 *   7 write() from the arena                             8-71 four threads: reads + atomic adds
 *   100 memcpy source, 101 memcpy destination            110-125 memset 0 (DC ZVA path)
 *   130 compare-and-swap                                 131 128-bit load    rest untouched */
#define _GNU_SOURCE
#include "t257_page_census.h"
#include <fcntl.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>

uint8_t *guest;
#define PG 4096u
#define NPAGES 256u
static uint8_t *A;

static void *worker(void *arg) {
    const unsigned k = (unsigned)(uintptr_t)arg;
    uint64_t sum = 0;
    for (unsigned i = 0; i < 64; i++) {
        uint8_t *p = A + (8u + ((i + k * 16u) & 63u)) * PG;
        sum += *(volatile uint64_t *)(void *)(p + k * 8u);
        __atomic_fetch_add((uint64_t *)(void *)(p + 512u + k * 8u), 1, __ATOMIC_SEQ_CST);
    }
    return (void *)(uintptr_t)sum;
}

int main(int argc, char **argv) {
    if (argc < 3) return 2;
    const char *dir = argv[1], *data = argv[2];
    A = mmap(NULL, NPAGES * PG, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0);
    if (A == MAP_FAILED) return 3;
    guest = A;
    memset(A, 0x11, NPAGES * PG); /* models arena zeroing + image load: must not be counted */
    for (unsigned p = 8; p < 72; p++) memset(A + p * PG + 512, 0, 4 * 8);
    if (t257_begin_range(A, NPAGES * PG, dir)) return 4;
    if (argc > 3 && !strcmp(argv[3], "zva")) { /* documents the QEMU 8.2 internal fault */
        __asm__ volatile("dc zva, %0" ::"r"(A + 140 * PG) : "memory");
        return 0;
    }

    unsigned bad = 0;
    if (*(volatile uint8_t *)(A + 1 * PG + 100) != 0x11) bad |= 1;
    *(volatile uint8_t *)(A + 2 * PG + 200) = 0x22;
    uint8_t v = *(volatile uint8_t *)(A + 3 * PG + 300);
    *(volatile uint8_t *)(A + 3 * PG + 301) = (uint8_t)(v + 1);
    __atomic_fetch_add((uint32_t *)(void *)(A + 4 * PG + 64), 5u, __ATOMIC_SEQ_CST);

    int fd = open(data, O_RDONLY);
    if (fd < 0) return 5;
    uint8_t expect[6000];
    if (read(fd, A + 5 * PG + 2000, 6000) != 6000) bad |= 2; /* crosses page 5 -> 6 */
    close(fd);
    fd = open(data, O_RDONLY);
    if (fd < 0 || pread(fd, expect, 6000, 0) != 6000) return 6;
    close(fd);
    if (memcmp(A + 5 * PG + 2000, expect, 6000)) bad |= 4;

    memset(A + 7 * PG, 0, 0); /* no access */
    char out[700];
    snprintf(out, sizeof out, "%s/write.out", dir);
    fd = open(out, O_WRONLY | O_CREAT | O_TRUNC, 0644);
    if (fd < 0 || write(fd, A + 7 * PG + 10, 100) != 100) bad |= 8;
    close(fd);

    pthread_t t[4];
    for (unsigned k = 0; k < 4; k++) pthread_create(&t[k], NULL, worker, (void *)(uintptr_t)k);
    for (unsigned k = 0; k < 4; k++) pthread_join(t[k], NULL);
    memcpy(A + 101 * PG, A + 100 * PG, PG);
    memset(A + 110 * PG, 0, 16 * PG);
    uint64_t expect_cas = 0x1111111111111111ull;
    if (!__atomic_compare_exchange_n((uint64_t *)(void *)(A + 130 * PG), &expect_cas, 7ull, 0, __ATOMIC_SEQ_CST, __ATOMIC_SEQ_CST)) bad |= 256;
    __uint128_t wide = *(volatile __uint128_t *)(void *)(A + 131 * PG + 16);
    if ((uint64_t)wide != 0x1111111111111111ull) bad |= 512;

    t257_snapshot("final", 0);
    t257_stop("fixture");
    for (unsigned p = 8; p < 72; p++)
        for (unsigned k = 0; k < 4; k++)
            if (*(uint64_t *)(void *)(A + p * PG + 512 + k * 8) != 1) bad |= 16;
    if (A[2 * PG + 200] != 0x22 || A[3 * PG + 301] != 0x12 || *(uint32_t *)(void *)(A + 4 * PG + 64) != 0x11111116u) bad |= 32;
    for (unsigned p = 72; p < NPAGES; p++)
        if (p != 101 && p != 130 && (p < 110 || p > 125) && A[p * PG + 7] != 0x11) bad |= 64;
    for (unsigned p = 110; p <= 125; p++)
        if (A[p * PG + 99]) bad |= 1024;
    if (*(uint64_t *)(void *)(A + 130 * PG) != 7) bad |= 2048;
    if (memcmp(A + 101 * PG, A + 100 * PG, PG)) bad |= 128;
    T257Totals tot;
    t257_totals(&tot);
    printf("T257_FIXTURE bad=0x%x faults=%llu esr=%llu esr_missing=%llu inferred_write_only=%llu\n", bad,
           (unsigned long long)tot.faults, (unsigned long long)tot.esr_seen, (unsigned long long)tot.esr_missing,
           (unsigned long long)tot.inferred_write_only);
    return bad ? 1 : 0;
}
