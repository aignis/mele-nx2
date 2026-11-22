/* Executes the blocks emitted by the real lifter (probe_emitted.s) with a real GuestContext
 * prefix: x28 = guest base, x27 = FS, context pointer at base+0x70, MMX state at 0x2f0.
 * Bare metal under QEMU; semihosting stdout. */
#include <stdint.h>

extern void p0(void), p1(void), p2(void), p3(void), p4(void), p5(void), p6(void);

static uint8_t mem[0x3000] __attribute__((aligned(16)));
static uint8_t ctx[0x1000] __attribute__((aligned(16)));

#define MMX(i) (*(volatile uint64_t *)(ctx + 0x2f0 + (i) * 8))

static uint64_t mulhi(uint64_t x, uint64_t y, int sgn) {
    uint64_t r = 0;
    for (int i = 0; i < 4; i++) {
        uint64_t u = (x >> (16 * i)) & 0xffff, v = (y >> (16 * i)) & 0xffff, hi;
        if (sgn) {
            int64_t su = (int16_t)(u & 0xffff), sv = (int16_t)(v & 0xffff);
            hi = ((uint64_t)(su * sv) >> 16) & 0xffff;
        } else {
            hi = ((u * v) >> 16) & 0xffff;
        }
        r |= hi << (16 * i);
    }
    return r;
}

static void sh_write0(const char *s) {
    register uint64_t x0 __asm__("x0") = 4;
    register const char *x1 __asm__("x1") = s;
    __asm__ volatile("hlt #0xf000" :: "r"(x0), "r"(x1) : "memory");
}
static void sh_exit(void) {
    register uint64_t x0 __asm__("x0") = 0x18;
    register uint64_t x1 __asm__("x1") = 0x20026;
    __asm__ volatile("hlt #0xf000" :: "r"(x0), "r"(x1));
}

#define CLB "x0","x1","x2","x3","x4","x5","x6","x7","x8","x9","x10","x11","x12","x13","x14","x15","x16","x17","x18","x19","x27","x28","x30","memory"

static void call_block(void (*f)(void), uint64_t rax) {
    *(uint64_t *)(mem + 0x70) = (uint64_t)ctx;
    __asm__ volatile("mov x19, %0\n\tmov x27, #0\n\tmov x28, %1\n\tblr %2\n\t"
                     :: "r"(rax), "r"((uint64_t)mem), "r"(f) : CLB);
}

static int run_ymm_sentinel(void) {
    *(uint64_t *)(mem + 0x70) = (uint64_t)ctx;
    uint64_t lo = 0x1111111111111111ULL, hi = 0x2222222222222222ULL;
    uint64_t want_lo = lo, want_hi = hi;
    __asm__ volatile(
        "fmov d16, %0\n\tins v16.d[1], %1\n\t"
        "mov x19, #0\n\tmov x27, #0\n\tmov x28, %2\n\tblr %3\n\t"
        "fmov %0, d16\n\tumov %1, v16.d[1]\n\t"
        : "+r"(lo), "+r"(hi)
        : "r"((uint64_t)mem), "r"(p6)
        : CLB, "v16");
    return lo == want_lo && hi == want_hi;
}

__attribute__((naked)) void _start(void) {
    __asm__ volatile("ldr x0, =0x41000000\n\tmov sp, x0\n\tmov x0, #0x300000\n\t"
                     "msr cpacr_el1, x0\n\tisb\n\tb run");
}

void run(void) {
    const uint64_t a = 0xffff80007fff0001ULL, b = 0xffff80008000ffffULL;
    int ok[7];
    *(uint64_t *)(mem + 0x1000) = b;

    MMX(0) = a; MMX(1) = b; call_block(p0, 0);      ok[0] = MMX(0) == mulhi(a, b, 0);
    MMX(1) = a;             call_block(p1, 0);      ok[1] = MMX(1) == mulhi(a, a, 0);
    MMX(0) = a;             call_block(p2, 0x1000); ok[2] = MMX(0) == mulhi(a, b, 0);
    MMX(7) = a;             call_block(p3, 0x1000); ok[3] = MMX(7) == mulhi(a, b, 0);
    MMX(0) = a; MMX(1) = b; call_block(p4, 0);      ok[4] = MMX(0) == mulhi(a, b, 1);
    MMX(1) = a;             call_block(p5, 0);      ok[5] = MMX(1) == mulhi(a, a, 1);
    MMX(0) = a; MMX(1) = b; ok[6] = run_ymm_sentinel() && MMX(0) == mulhi(a, b, 0);

    const char *names[7] = {"p0 huw rr\n", "p1 huw alias\n", "p2 huw mem\n", "p3 huw mem7\n",
                            "p4 hw rr\n", "p5 hw alias\n", "p6 huw ymm\n"};
    int all = 1;
    for (int i = 0; i < 7; i++) {
        sh_write0(ok[i] ? "PASS " : "FAIL ");
        sh_write0(names[i]);
        all &= ok[i];
    }
    sh_write0(all ? "MMX_EMITTED_PASS\n" : "MMX_EMITTED_FAIL\n");
    sh_exit();
    for (;;) {}
}
