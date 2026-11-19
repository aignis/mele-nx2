#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

extern void lift_entry(void) __asm__("_fn_0xb3ded0");

static void host_fault(int signal_number, siginfo_t *info, void *context) {
    (void)context;
    dprintf(STDOUT_FILENO, "HOST_BLOCK_FAULT signal=%d address=%p\n",
            signal_number, info ? info->si_addr : NULL);
    _exit(128 + signal_number);
}

int main(void) {
    struct sigaction action = {0};
    action.sa_sigaction = host_fault;
    action.sa_flags = SA_SIGINFO;
    sigemptyset(&action.sa_mask);
    sigaction(SIGSEGV, &action, NULL);
    sigaction(SIGBUS, &action, NULL);

    printf("HOST_LINK_OK\n");
    printf("HOST_BLOCK_ENTER guest=0xb3ded0 entry=%p\n", (void *)&lift_entry);
    fflush(stdout);
    lift_entry();
    puts("HOST_BLOCK_RETURN");
    return 0;
}
