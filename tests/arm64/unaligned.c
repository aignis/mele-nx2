/* Does this target accept unaligned 128-bit stores? x86 does (SSE movups); ARM64 may
 * fault depending on SCTLR.A and the access size. This decides whether the lifter must
 * split q-register stores into two 8-byte stores. */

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

static unsigned char buf[64] __attribute__((aligned(64)));

void _start(void) {
    /* FP/SIMD on */
    __asm__ volatile("mrs x0, cpacr_el1\norr x0, x0, #(3 << 20)\nmsr cpacr_el1, x0\nisb" ::: "x0");
    /* report SCTLR.A */
    unsigned long sctlr;
    __asm__ volatile("mrs %0, sctlr_el1" : "=r"(sctlr));
    puts_uart(sctlr & 2 ? "SCTLR.A=1\n" : "SCTLR.A=0\n");

    /* aligned 16-byte store */
    unsigned long *a = (unsigned long *)(buf + 0);
    __asm__ volatile("movi v0.16b, #0x42\nstr q0, [%0]" ::"r"(a) : "memory");
    puts_uart("aligned q store: OK\n");

    /* unaligned 16-byte store (x86 movups equivalent) */
    unsigned long *u = (unsigned long *)(buf + 8);
    __asm__ volatile("str q0, [%0]" ::"r"(u) : "memory");
    puts_uart("unaligned q store: OK\n");

    /* unaligned 8-byte store, for comparison */
    unsigned long *u8 = (unsigned long *)(buf + 4);
    __asm__ volatile("str x0, [%0]" ::"r"(u8) : "memory");
    puts_uart("unaligned x store: OK\n");

    puts_uart("RESULT: all unaligned stores accepted\n");
    for (;;) {
        __asm__ volatile("nop");
    }
}
