/* Native AArch64 Linux probe, run under qemu-aarch64 with the selected CPU. */
#define _GNU_SOURCE
#include <signal.h>
#include <setjmp.h>
#include <stdint.h>
#include <stdio.h>

static sigjmp_buf trap;
static volatile sig_atomic_t signal_seen;
static void on_signal(int sig) { signal_seen = sig; siglongjmp(trap, 1); }

int main(int argc, char **argv) {
    (void)argv;
    struct sigaction sa = {0};
    sa.sa_handler = on_signal;
    sigemptyset(&sa.sa_mask);
    sigaction(SIGBUS, &sa, 0);
    sigaction(SIGILL, &sa, 0);
    _Alignas(16) uint8_t buf[16] = {0};
    uint32_t value;
    if (sigsetjmp(trap, 1)) {
        printf("PROBE_SIGNAL=%d\n", (int)signal_seen);
        return signal_seen == SIGBUS ? 0 : 2;
    }
    if (argc == 1) __asm__ volatile("cfinv" ::: "cc");
    __asm__ volatile("ldapr %w0, [%1]" : "=r"(value) : "r"(buf + 1) : "memory");
    printf("PROBE_UNALIGNED_OK=%u\n", value);
    return 1;
}
