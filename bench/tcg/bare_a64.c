/* Bare-metal AArch64 side of the TCG benchmark, booted like the runtime
 * (qemu-system-aarch64 -M virt -cpu max -kernel, semihosting). Enables FP/SIMD and the MMU
 * with RAM as Normal write-back (same 1 GB block layout as runtime/bare/pd3_entry.c), times
 * bench_core.h with CNTVCT_EL0 / CNTFRQ_EL0, prints the result through semihosting
 * SYS_WRITE0 and stops QEMU with SYS_EXIT. Buffers live at fixed RAM addresses past the
 * image (QEMU -m 512: RAM is 0x40000000..0x60000000). */
#include <stdint.h>
#include "bench_core.h"

#define SRC_ADDR 0x44000000ull
#define DST_ADDR 0x48000000ull

static long semi(long op, void *arg) {
    register long x0 __asm__("x0") = op;
    register void *x1 __asm__("x1") = arg;
    __asm__ volatile("hlt #0xf000" : "+r"(x0) : "r"(x1) : "memory");
    return x0;
}
static void puts_s(const char *s) { semi(0x04, (void *)s); }        /* SYS_WRITE0 */
static void put_u(uint64_t v) {
    char b[24]; int k = 23; b[k] = 0;
    do { b[--k] = (char)('0' + v % 10); v /= 10; } while (v);
    puts_s(b + k);
}
static void put_hex(uint64_t v) {
    char b[19]; b[0] = '0'; b[1] = 'x'; b[18] = 0;
    for (int i = 0; i < 16; i++) b[17 - i] = "0123456789abcdef"[(v >> (4 * i)) & 15];
    puts_s(b);
}
static uint64_t cntvct(void) { uint64_t c; __asm__ volatile("isb\nmrs %0, cntvct_el0" : "=r"(c)); return c; }
static uint64_t cntfrq(void) { uint64_t f; __asm__ volatile("mrs %0, cntfrq_el0" : "=r"(f)); return f; }
static uint64_t to_us(uint64_t ticks, uint64_t f) { return ticks / f * 1000000u + ticks % f * 1000000u / f; }

static unsigned long mmu_l1[512] __attribute__((aligned(4096)));
static void mmu_enable(void) {
    for (int i = 0; i < 512; i++) mmu_l1[i] = 0;
    mmu_l1[0] = 0x00000000UL | 0x1UL | (1UL << 2) | (1UL << 10);           /* Device */
    mmu_l1[1] = 0x40000000UL | 0x1UL | (1UL << 10) | (3UL << 8);           /* Normal WB */
    unsigned long mair = (0xFFUL) | (0x00UL << 8);
    unsigned long tcr = (25UL) | (1UL << 8) | (1UL << 10) | (3UL << 12) | (1UL << 23);
    __asm__ volatile("msr mair_el1, %0" ::"r"(mair));
    __asm__ volatile("msr tcr_el1, %0" ::"r"(tcr));
    __asm__ volatile("msr ttbr0_el1, %0" ::"r"((unsigned long)mmu_l1));
    __asm__ volatile("dsb sy\nisb\ntlbi vmalle1\ndsb sy\nisb");
    unsigned long sctlr;
    __asm__ volatile("mrs %0, sctlr_el1" : "=r"(sctlr));
    sctlr |= (1UL << 0) | (1UL << 2) | (1UL << 12);   /* M, C, I */
    sctlr &= ~(1UL << 1);                             /* A off */
    __asm__ volatile("msr sctlr_el1, %0\nisb" ::"r"(sctlr));
}

void bench_main(void) {
    mmu_enable();
    uint64_t f = cntfrq();
    uint64_t tstart = cntvct();                       /* whole run, to compare with wall time */
    uint64_t words = COPY_BYTES / 8;
    uint64_t *src = (uint64_t *)(uintptr_t)SRC_ADDR, *dst = (uint64_t *)(uintptr_t)DST_ADDR;
    bench_fill(src, words);
    bench_fill(dst, words);

    uint64_t t0 = cntvct();
    uint64_t ra = bench_arith(N_ITERS, 12345);
    uint64_t t1 = cntvct();
    uint64_t ua = to_us(t1 - t0, f);

    t0 = cntvct();
    uint64_t rc = bench_copy(dst, src, words, COPY_REPS);
    t1 = cntvct();
    uint64_t uc = to_us(t1 - t0, f);

    puts_s("platform=qemu-aarch64 iters="); put_u(N_ITERS);
    puts_s(" copy_bytes="); put_u(COPY_BYTES);
    puts_s(" reps="); put_u(COPY_REPS);
    puts_s(" cntfrq="); put_u(f); puts_s("\n");
    puts_s("arith_us="); put_u(ua); puts_s(" arith_check="); put_hex(ra); puts_s("\n");
    puts_s("copy_us="); put_u(uc); puts_s(" copy_check="); put_hex(rc); puts_s("\n");
    puts_s("total_us="); put_u(to_us(cntvct() - tstart, f)); puts_s("\n");
    uint64_t ex[2] = {0x20026, 0};                    /* ADP_Stopped_ApplicationExit */
    semi(0x18, ex);                                   /* SYS_EXIT */
    for (;;) __asm__ volatile("wfi");
}

/* entry: no prologue before SP exists; set a stack, enable FP/SIMD (CPACR_EL1.FPEN) */
__attribute__((naked, section(".text.start"))) void _start(void) {
    __asm__ volatile(
        "ldr x0, =0x43f00000\n"
        "mov sp, x0\n"
        "mov x0, #(3 << 20)\n"
        "msr cpacr_el1, x0\n"
        "isb\n"
        "bl bench_main\n"
        "1: wfi\n"
        "b 1b\n");
}
