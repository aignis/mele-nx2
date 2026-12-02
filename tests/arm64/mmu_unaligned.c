/* Does enabling the MMU with Normal (cacheable) memory make unaligned 128-bit stores legal?
 *
 * Bare metal with the MMU off treats every access as Device, where unaligned accesses are
 * UNPREDICTABLE - that is why `str q0, [addr+8]` faults even with SCTLR.A=0. On the console
 * the MMU is on and RAM is Normal memory, where unaligned SIMD accesses are allowed.
 *
 * This maps, with 1 GB block entries (4 KB granule, 39-bit VA):
 *   0x00000000  Device-nGnRnE   (UART at 0x09000000)
 *   0x40000000  Normal WB, inner shareable (RAM)
 */

#define UART_DR (*(volatile unsigned int *)0x09000000)
#define UART_FR (*(volatile unsigned int *)0x09000018)

static void putc_uart(char c) {
    while (UART_FR & (1u << 5)) {
    }
    UART_DR = (unsigned int)(unsigned char)c;
}
static void puts_uart(const char *s) {
    while (*s) putc_uart(*s++);
}

/* 512 x 8 B = 4 KB, 4 KB aligned: level 1, 1 GB block descriptors. */
static unsigned long l1_table[512] __attribute__((aligned(4096)));
static unsigned char buf[64] __attribute__((aligned(64)));

static void mmu_enable(void) {
    for (int i = 0; i < 512; i++) {
        l1_table[i] = 0; /* fault */
    }
    /* index 0: 0x00000000..0x3FFFFFFF -> Device, AF, AttrIndx=1 */
    l1_table[0] = 0x00000000UL | 0x1UL | (1UL << 2) | (1UL << 10);
    /* index 1: 0x40000000..0x7FFFFFFF -> Normal WB, inner shareable, AF, AttrIndx=0 */
    l1_table[1] = 0x40000000UL | 0x1UL | (1UL << 10) | (3UL << 8);

    unsigned long mair = (0xFFUL << 0) | (0x00UL << 8); /* attr0 Normal WBWA, attr1 Device nGnRnE */
    /* T0SZ=25 (39-bit VA), TG0=4KB, IRGN0=1 WB, ORGN0=1 WB, SH0=3 inner, EPD1=1 */
    unsigned long tcr = (25UL << 0) | (0UL << 14) | (1UL << 8) | (1UL << 10) | (3UL << 12) | (1UL << 23);

    __asm__ volatile("msr mair_el1, %0" ::"r"(mair));
    __asm__ volatile("msr tcr_el1, %0" ::"r"(tcr));
    __asm__ volatile("msr ttbr0_el1, %0" ::"r"((unsigned long)l1_table));
    __asm__ volatile("dsb sy\nisb");
    __asm__ volatile("tlbi vmalle1\ndsb sy\nisb");

    unsigned long sctlr;
    __asm__ volatile("mrs %0, sctlr_el1" : "=r"(sctlr));
    sctlr |= (1UL << 0);  /* M: MMU on */
    sctlr |= (1UL << 2);  /* C: data cache */
    sctlr |= (1UL << 12); /* I: instruction cache */
    sctlr &= ~(1UL << 1); /* A: no alignment checking */
    __asm__ volatile("msr sctlr_el1, %0\nisb" ::"r"(sctlr));
}

void _start(void) {
    __asm__ volatile("mrs x0, cpacr_el1\norr x0, x0, #(3 << 20)\nmsr cpacr_el1, x0\nisb" ::: "x0");
    puts_uart("before MMU: ");
    unsigned long s0;
    __asm__ volatile("mrs %0, sctlr_el1" : "=r"(s0));
    puts_uart((s0 & 1) ? "M=1\n" : "M=0\n");

    mmu_enable();
    puts_uart("after MMU: M=1 (Normal RAM at 0x40000000)\n");

    unsigned long *u = (unsigned long *)(buf + 8); /* deliberately 16-byte misaligned */
    __asm__ volatile("movi v0.16b, #0x42\nstr q0, [%0]" ::"r"(u) : "memory");
    puts_uart("unaligned q store with MMU on: OK\n");
    puts_uart("RESULT: PASS\n");
    for (;;) {
        __asm__ volatile("nop");
    }
}
