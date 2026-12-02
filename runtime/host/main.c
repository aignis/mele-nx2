#define _GNU_SOURCE
#include <signal.h>
#include <ucontext.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/time.h>
#include <unistd.h>
#include "lift_guest_arena.h"

/* lift_dispatch.c traces every HLE through lift_trace/lift_trace_hle, which live in the NRO's
 * lift_nro_io.c.  In the bench they are silent unless ME1_TRACE_FROM=<HLE name> is set: from the
 * first call of that HLE on, the next ME1_TRACE_MAX (default 4000) HLE calls and returns are
 * printed with the current fiber slot, so thread switches show up as slot changes. */
extern int me1_current_slot(void);
static const char *tr_from;
static int tr_on;
static unsigned tr_n, tr_max = 4000, tr_skip;   /* ME1_TRACE_SKIP: ignore the first N calls of the trigger */
void lift_trace(const char *kind, const char *name, uint64_t a, uint64_t b) {
    if (!tr_from) return;
    if (!tr_on && name && strcmp(kind, "HLE") == 0 && strcmp(name, tr_from) == 0) { if (tr_skip) tr_skip--; else tr_on = 1; }
    if (tr_on && tr_n < tr_max) {
        tr_n++;
        printf("TR slot=%d %s %s 0x%llx 0x%llx\n", me1_current_slot(), kind, name ? name : "-",
               (unsigned long long)a, (unsigned long long)b);
    }
}
void lift_trace_hle(const char *name, uint64_t site, const uint64_t *a, uint64_t ret) {
    if (tr_on && tr_n < tr_max) {
        tr_n++;
        printf("TR slot=%d HLE_RET %s site=0x%llx rdi=0x%llx rsi=0x%llx rdx=0x%llx ret=0x%llx\n", me1_current_slot(),
               name, (unsigned long long)site, (unsigned long long)a[5], (unsigned long long)a[4],
               (unsigned long long)a[3], (unsigned long long)ret);
    }
}
extern void _fn_0xb3ded0(void);
extern int lift_patch_imports(void);
extern unsigned lift_hle_calls, lift_thread_switches;
extern const char *lift_last_shim;
extern void me1_host_dump_threads(uint64_t flag, unsigned reads, unsigned changes);
extern uint64_t call_guest_cb(void *fn, uint64_t base, uint64_t fs, uint64_t gsp,
                              uint64_t rdi, uint64_t rsi, uint64_t rdx);

/* oodle_hle.S needs this; real ooz is only linked in the NRO. Host bench: visible failure. */
uint64_t me1_oodle_decompress_guest(uint64_t a, uint64_t b, uint64_t c, uint64_t d) {
    (void)a; (void)b; (void)c; (void)d;
    dprintf(STDOUT_FILENO, "HOST_HLE_UNIMPL me1_oodle_decompress_guest\n");
    return 0;
}

static void host_fault(int signal_number, siginfo_t *info, void *context) {
    ucontext_t *uc = (ucontext_t *)context;
    uint64_t pc = uc ? uc->uc_mcontext.pc : 0;
    uint64_t base = (uint64_t)(uintptr_t)guest;
    uint64_t addr = (uint64_t)(uintptr_t)(info ? info->si_addr : NULL);
    /* Host PC is lifted code; x26 = guest RSP, x28 = base. Report guest-relative fault address. */
    dprintf(STDOUT_FILENO, "HOST_BLOCK_FAULT signal=%d addr=0x%llx host_pc=0x%llx x28=0x%llx x26=0x%llx guest_rel=0x%llx\n",
            signal_number, (unsigned long long)addr, (unsigned long long)pc,
            uc ? (unsigned long long)uc->uc_mcontext.regs[28] : 0ull,
            uc ? (unsigned long long)uc->uc_mcontext.regs[26] : 0ull,
            (unsigned long long)(addr - base));
    if (uc) {
        uint64_t x26 = uc->uc_mcontext.regs[26];
        dprintf(STDOUT_FILENO, "HOST_FAULT_REGS x0=0x%llx x16=0x%llx x19=0x%llx x20=0x%llx x24=0x%llx ret0=0x%llx ret1=0x%llx\n",
                (unsigned long long)uc->uc_mcontext.regs[0], (unsigned long long)uc->uc_mcontext.regs[16],
                (unsigned long long)uc->uc_mcontext.regs[19], (unsigned long long)uc->uc_mcontext.regs[20],
                (unsigned long long)uc->uc_mcontext.regs[24],
                (unsigned long long)*(uint64_t *)(uintptr_t)(base + x26), (unsigned long long)*(uint64_t *)(uintptr_t)(base + x26 + 8));
    }
    _exit(128 + signal_number);
}

/* Sampling is opt-in so the ordinary bench retains its exact execution path.  The
 * lifted corpus has no architectural guest RIP register: its current lifted host
 * PC identifies the guest block through the ELF symbol table. */
static volatile sig_atomic_t host_sample_count;
static volatile sig_atomic_t host_flag_reads;
static volatile sig_atomic_t host_flag_changes;
static uint32_t host_flag_last;
static int host_flag_seen;
static void host_flag_observe(void) {
    uint32_t value = *(volatile uint32_t *)(guest + 0x26012b8u);
    host_flag_reads++;
    if (host_flag_seen && value != host_flag_last) {
        host_flag_changes++;
        dprintf(STDOUT_FILENO, "HOST_FLAG_CHANGE n=%d old=0x%08x new=0x%08x\n",
                (int)host_flag_changes, host_flag_last, value);
    }
    host_flag_last = value;
    host_flag_seen = 1;
}
static void host_stop(int signal_number) {
    (void)signal_number;
    me1_host_dump_threads(host_flag_last, (unsigned)host_flag_reads, (unsigned)host_flag_changes);
    _exit(124);
}
static void host_sample_guest_stack(uint64_t base, uint64_t sp) {
    if (sp >= LIFT_GUEST_SIZE || sp + 8u > LIFT_GUEST_SIZE) return;
    dprintf(STDOUT_FILENO, "HOST_GUEST_STACK");
    for (unsigned i = 0; i < 8; i++) {
        uint64_t off = sp + (uint64_t)i * 8u;
        if (off + 8u > LIFT_GUEST_SIZE) break;
        dprintf(STDOUT_FILENO, " [%u]=0x%llx", i,
                (unsigned long long)*(uint64_t *)(uintptr_t)(base + off));
    }
    dprintf(STDOUT_FILENO, "\n");
}
static void host_sample(int signal_number, siginfo_t *info, void *context) {
    (void)signal_number; (void)info;
    ucontext_t *uc = (ucontext_t *)context;
    if (!uc) return;
    host_flag_observe();
    dprintf(STDOUT_FILENO,
            "HOST_SAMPLE n=%d host_pc=0x%llx x19=0x%llx x26=0x%llx x27=0x%llx x28=0x%llx\n",
            ++host_sample_count, (unsigned long long)uc->uc_mcontext.pc,
            (unsigned long long)uc->uc_mcontext.regs[19],
            (unsigned long long)uc->uc_mcontext.regs[26],
            (unsigned long long)uc->uc_mcontext.regs[27],
            (unsigned long long)uc->uc_mcontext.regs[28]);
    if (uc->uc_mcontext.regs[28] == (uint64_t)(uintptr_t)guest)
        host_sample_guest_stack(uc->uc_mcontext.regs[28], uc->uc_mcontext.regs[26]);
}

static void host_enable_samples(void) {
    const char *e = getenv("ME1_SAMPLE_MS");
    if (!e || !*e) return;
    long ms = strtol(e, NULL, 10);
    if (ms <= 0) return;
    struct sigaction action = {0};
    action.sa_sigaction = host_sample;
    action.sa_flags = SA_SIGINFO | SA_RESTART;
    sigemptyset(&action.sa_mask);
    sigaction(SIGALRM, &action, NULL);
    struct itimerval timer = {0};
    timer.it_value.tv_sec = ms / 1000;
    timer.it_value.tv_usec = (ms % 1000) * 1000;
    timer.it_interval = timer.it_value;
    if (!timer.it_value.tv_sec && !timer.it_value.tv_usec) timer.it_value.tv_usec = timer.it_interval.tv_usec = 1000;
    setitimer(ITIMER_REAL, &timer, NULL);
    printf("HOST_SAMPLING interval_ms=%ld\n", ms);
}

int main(void) {
    struct sigaction action = {0};
    action.sa_sigaction = host_fault;
    action.sa_flags = SA_SIGINFO;
    sigemptyset(&action.sa_mask);
    sigaction(SIGSEGV, &action, NULL);
    sigaction(SIGBUS, &action, NULL);
    struct sigaction stop_action = {0};
    stop_action.sa_handler = host_stop;
    sigemptyset(&stop_action.sa_mask);
    sigaction(SIGINT, &stop_action, NULL);
    host_enable_samples();

    printf("HOST_LINK_OK\n");
    int rc = lift_arena_map();
    printf("HOST_ARENA_MAP rc=%d base=%p size=0x%llx\n", rc, (void *)guest, (unsigned long long)LIFT_GUEST_SIZE);
    if (rc) return 2;
    const char *img = getenv("ME1_GUEST_IMAGE");
    long n = lift_arena_load_image(img ? img : "out/lift/guest_image.bin");
    printf("HOST_IMAGE_LOAD bytes=%ld\n", n);
    if (n < 0) return 3;
    lift_arena_init_state();
    printf("HOST_PATCH_IMPORTS rc=%d\n", lift_patch_imports());
    extern int lift_stop_on_placeholder; extern unsigned lift_hle_limit;
    const char *e;
    if ((e = getenv("ME1_STOP_AT_PLACEHOLDER"))) lift_stop_on_placeholder = atoi(e);
    if ((e = getenv("ME1_HLE_LIMIT"))) lift_hle_limit = (unsigned)atoi(e);
    tr_from = getenv("ME1_TRACE_FROM");
    if ((e = getenv("ME1_TRACE_MAX"))) tr_max = (unsigned)atoi(e);
    if ((e = getenv("ME1_TRACE_SKIP"))) tr_skip = (unsigned)atoi(e);
    e = getenv("ME1_ENTRY");
    if (e && !strcmp(e, "0x80")) {
        extern void _fn_0x80(void);
        extern uint64_t call_guest_prologue(void *fn, uint64_t base, uint64_t sp, uint64_t fs, uint64_t rdi, uint64_t rsi);
        printf("HOST_ENTRY _fn_0x80 stop_at_placeholder=%d hle_limit=%u\n", lift_stop_on_placeholder, lift_hle_limit);
        fflush(stdout);
        uint64_t r = call_guest_prologue((void *)&_fn_0x80, (uint64_t)(uintptr_t)guest, LIFT_STACK_OFF, LIFT_TLS_OFF,
                                         LIFT_ARGS_OFF, LIFT_ARGS_OFF + 0x40);
        printf("HOST_ENTRY_DONE rax=0x%llx\n", (unsigned long long)r);
        printf("HOST_SUMMARY hle_calls=%u last_shim=%s switches=%u\n", lift_hle_calls, lift_last_shim ? lift_last_shim : "-", lift_thread_switches);
        return 0;
    }
    printf("HOST_BLOCK_ENTER guest=0xb3ded0 entry=%p\n", (void *)&_fn_0xb3ded0);
    fflush(stdout);
    /* rdi = args block like _fn_0x80; fs = TLS; stack = STACK_OFF. call_guest_cb saves all callee-saved regs. */
    uint64_t rax = call_guest_cb((void *)&_fn_0xb3ded0, (uint64_t)(uintptr_t)guest, LIFT_TLS_OFF,
                                 LIFT_STACK_OFF, LIFT_ARGS_OFF, LIFT_ARGS_OFF + 0x40, 0);
    printf("HOST_BLOCK_DONE rax=0x%llx\n", (unsigned long long)rax);
    printf("HOST_SUMMARY hle_calls=%u last_shim=%s\n", lift_hle_calls, lift_last_shim ? lift_last_shim : "-");
    return 0;
}
