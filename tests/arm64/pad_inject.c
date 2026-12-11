#include "../../runtime/bare/hle_call.h"
/* ARM64 runtime test for the virtual-pad mailbox (P-D41).
 *
 * The program runs under QEMU with a gdbstub. tools/send_pad_input.py writes a button
 * mask into the mailbox at LIBC_TABLES_OFF + 0x3000; the test then calls scePadRead
 * through the same HLE dispatcher the game uses and prints the returned ScePadData.
 * Output is read by the script, which asserts that the injected mask comes back.
 *
 *   python tools/send_pad_input.py --demo
 */
#include <stdint.h>

#define UART_DR (*(volatile uint32_t *)0x09000000)
#define UART_FR (*(volatile uint32_t *)0x09000018)

#define GUEST_SIZE   (0x10000000u)   /* 256 MiB: covers LIBC_TABLES_OFF + 0x3000 */
#define PAD_DATA_OFF 0x1000u

uint8_t guest[GUEST_SIZE] __attribute__((aligned(4096)));
const uint8_t toc_blob_start[1] = {0}, toc_blob_end[1] = {0};
const char filelist_start[1] = {0}, filelist_end[1] = {0};

extern uint64_t hle_dispatch(const char *name, const uint64_t *a);

static void putc_uart(char c) {
    while (UART_FR & (1u << 5)) {
    }
    UART_DR = (uint32_t)(unsigned char)c;
}
static void puts_uart(const char *s) {
    while (*s) putc_uart(*s++);
}
static void puthex(uint64_t v) {
    static const char *d = "0123456789abcdef";
    puts_uart("0x");
    for (int i = 60; i >= 0; i -= 4) putc_uart(d[(v >> i) & 0xF]);
}

/* Runtime services that libc_shims.c expects (same contracts as the host stubs). */
unsigned me1_trace_budget;
void me1_yield(void) {}
int me1_current_slot(void) { return 0; }
void me1_puts(const char *s) { puts_uart(s); }
void me1_log(const char *s, uint64_t v) { puts_uart(s); puthex(v); putc_uart('\n'); }
int me1_thread_create(uint64_t fn, uint64_t arg) { (void)fn; (void)arg; return -1; }
int me1_thread_join(int idx) { (void)idx; return 0; }
int me1_thread_detach(int idx) { (void)idx; return 0; }
void me1_switch_to(int idx) { (void)idx; }
int me1_key_create(void) { return 0; }
void me1_key_set(int key, uint64_t value) { (void)key; (void)value; }
uint64_t me1_key_get(int key) { (void)key; return 0; }
int me1_sema_create(int initial) { (void)initial; return 0; }
int me1_sema_signal(int id) { (void)id; return 0; }
int me1_sema_wait(int id, int tries) { (void)id; (void)tries; return 0; }
int me1_gnm_dispatch(const char *n, const uint64_t *a, uint64_t *r) {
    (void)n; (void)a; (void)r; return 0;
}
int me1_math_dispatch_frame(const char *n, const uint64_t *a, uint64_t *r, uint64_t g,LiftHleResult *out) { (void)out;
    (void)n; (void)a; (void)r; (void)g; return 0;
}
void me1_heapwatch_memcpy(uint64_t dst, uint64_t n, uint64_t ra) {
    (void)dst; (void)n; (void)ra;
}
void *recomp_lookup_guest(uint64_t rip) { (void)rip; return 0; }
uint64_t call_guest_cb(void *fn, uint64_t base, uint64_t fs, uint64_t gsp,
                       uint64_t rdi, uint64_t rsi, uint64_t rdx) {
    (void)fn; (void)base; (void)fs; (void)gsp; (void)rdi; (void)rsi; (void)rdx;
    return 0;
}

static uint8_t guest_stack[32 * 1024] __attribute__((aligned(16)));

static uint32_t pad_read(uint64_t *ret) {
    uint64_t a[16] = {0};
    a[5] = 1;                   /* RDI: pad handle */
    a[4] = PAD_DATA_OFF;        /* RSI: ScePadData* */
    *ret = hle_dispatch("scePadRead", a);
    return *(const uint32_t *)(const void *)(guest + PAD_DATA_OFF);
}

static void print_pad(uint64_t ret, uint32_t buttons) {
    const uint8_t *d = guest + PAD_DATA_OFF;
    puts_uart("PAD_READ ret="); puthex(ret);
    puts_uart(" buttons="); puthex(buttons);
    puts_uart(" l2="); puthex(d[8]);
    puts_uart(" r2="); puthex(d[9]);
    puts_uart(" connected="); puthex(d[76]);
    puts_uart("\n");
}

void main(void) {
    uint64_t ret;
    /* Deterministic neutral sample before announcing readiness, so the host script
     * always sees the 4-state sequence (neutral -> injected -> injected -> release). */
    uint32_t buttons = pad_read(&ret);
    print_pad(ret, buttons);
    puts_uart("PAD_INJECT_READY\n");
    for (;;) {
        uint32_t next = pad_read(&ret);
        if (next != buttons) {
            buttons = next;
            print_pad(ret, buttons);
        }
        for (volatile unsigned spin = 0; spin < 200000u; spin++) {
        }
    }
}

__attribute__((noreturn)) void _start(void) {
    __asm__ volatile(
        "mrs x0, cpacr_el1\n"
        "orr x0, x0, #(3 << 20)\n"
        "msr cpacr_el1, x0\n"
        "isb\n" ::: "x0");
    __asm__ volatile("mov sp, %0" ::"r"(guest_stack + sizeof(guest_stack)));
    __asm__ volatile("b main");
    __builtin_unreachable();
}
