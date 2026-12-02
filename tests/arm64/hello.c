/* Bare-metal ARM64 smoke test: no libc, no OS. Prints over the PL011 UART of the QEMU
 * 'virt' machine, then spins. Built with the same clang we use for the NRO (23.x). */

#define UART_DR (*(volatile unsigned int *)0x09000000)
#define UART_FR (*(volatile unsigned int *)0x09000018)

static void putc_uart(char c) {
    while (UART_FR & (1u << 5)) { /* TX FIFO full */ }
    UART_DR = (unsigned int)(unsigned char)c;
}

static void puts_uart(const char *s) {
    while (*s) putc_uart(*s++);
}

static void puthex(unsigned long v) {
    static const char *digits = "0123456789abcdef";
    puts_uart("0x");
    for (int i = 60; i >= 0; i -= 4) putc_uart(digits[(v >> i) & 0xF]);
    puts_uart("\n");
}

/* x86-64 style helper translated by hand: the kind of thing the lifter emits. */
static unsigned long add_mul(unsigned long a, unsigned long b) {
    return (a + b) * 3;
}

void _start(void) {
    puts_uart("ME1 ARM64 OK\n");
    puts_uart("add_mul(7,5)*3 = ");
    puthex(add_mul(7, 5));
    puts_uart("spinning (kill qemu to stop)\n");
    for (;;) { __asm__ volatile("nop"); }
}
