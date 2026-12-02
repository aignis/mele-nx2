#include <sys/syscall.h>
#define _GNU_SOURCE
#include <signal.h>
#include <ucontext.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/time.h>
#include <time.h>
#include <unistd.h>
#include "lift_guest_arena.h"

#include "witness.h"

/* lift_dispatch.c traces every HLE through lift_trace/lift_trace_hle, which live in the NRO's
 * lift_nro_io.c.  The bench has its own HOST_HLE_CALL log, so these are no-ops here (weak, in
 * case a host trace sink is linked later). */
__attribute__((weak)) void lift_trace(const char *kind, const char *name, uint64_t a, uint64_t b) {
    (void)kind; (void)name; (void)a; (void)b;
}
__attribute__((weak)) void lift_trace_hle(const char *name, uint64_t site, const uint64_t *a, uint64_t ret) {
    if (name && (strstr(name,"Fios") || !strncmp(name,"sceSaveData",11) || !strncmp(name,"scePad",6) || !strncmp(name,"sceKernel",9))) {
 dprintf(1,"T1943_HLE %s site=0x%llx ret=0x%llx rsp=0x%llx a3=0x%llx a4=0x%llx a5=0x%llx\n",name,(unsigned long long)site,(unsigned long long)ret,(unsigned long long)a[7],(unsigned long long)a[3],(unsigned long long)a[4],(unsigned long long)a[5]);
    if (!strcmp(name,"sceKernelOpen") || !strcmp(name,"sceFiosFHOpenSync")) {
        uint64_t off=!strcmp(name,"sceKernelOpen")?a[5]:a[3];
        if(off && off<LIFT_GUEST_SIZE) {
            size_t cap=LIFT_GUEST_SIZE-off;if(cap>511)cap=511;
            char path[512];memcpy(path,guest+off,cap);path[cap]=0;
            dprintf(1,"T1943_FILE api=%s path=%s ret=0x%llx\n",name,path,(unsigned long long)ret);
        }
    }
    if (!strcmp(name,"scePadRead") || !strcmp(name,"scePadReadState")) {
        uint64_t dst=a[4]; uint32_t buttons=0;
        if (dst && dst<=LIFT_GUEST_SIZE-sizeof buttons) {
            memcpy(&buttons,guest+dst,sizeof buttons);
            if(t1948_done && buttons==0)t1984_state(0,0);
            if(t1948_done && buttons==0) { ++t1957_neutral; if(t1957_neutral==1 || t1957_neutral==100){t1957_snapshot(0,0);dprintf(1,"T1948_RELEASE observed=0 script=disabled neutral_count=%u\n",t1957_neutral);} if(t1957_neutral>=100 && t1957_neutral%100==0)t1966_check_stability(); }
            dprintf(1,"T1943_PAD_BUFFER api=%s dst=0x%llx buttons=0x%x ret=0x%llx\n",name,
                    (unsigned long long)dst,buttons,(unsigned long long)ret);
        }
    }
}
}

extern void _fn_0xb3ded0(void);
extern int lift_patch_imports(void);
/* F1 observer reads the calling native thread TLS only; switches remain global. */
extern _Thread_local unsigned lift_hle_calls;
extern unsigned lift_thread_switches;
extern _Thread_local const char *lift_last_shim;
extern void me1_host_dump_threads(uint64_t flag, unsigned reads, unsigned changes);
extern uint64_t me1_host_loop_probe_blocks(int slot) __attribute__((weak));
extern void me1_host_loop_probe_dump(void) __attribute__((weak));
#ifdef ME1_HLE_HISTORY
extern void lift_host_hle_history_dump(void) __attribute__((weak));
#endif
extern int me1_current_slot(void);
extern uint64_t call_guest_cb(void *fn, uint64_t base, uint64_t fs, uint64_t gsp,
                              uint64_t rdi, uint64_t rsi, uint64_t rdx);

/* oodle_hle.S needs this; real ooz is linked with OODLE=1 (Makefile: lift_hle_oodle.c + ooz_glue.cpp, as in the NRO).
 * Without it the bench makes the failure visible and Oodle-compressed packages come out empty. */
#ifndef ME1_HOST_REAL_OODLE
uint64_t me1_oodle_decompress_guest(uint64_t a, uint64_t b, uint64_t c, uint64_t d) {
    (void)a; (void)b; (void)c; (void)d;
    dprintf(STDOUT_FILENO, "HOST_HLE_UNIMPL me1_oodle_decompress_guest\n");
    return 0;
}
#endif

static void host_fault(int signal_number, siginfo_t *info, void *context) {
    ucontext_t *uc = (ucontext_t *)context;
    uint64_t pc = uc ? uc->uc_mcontext.pc : 0;
    uint64_t base = (uint64_t)(uintptr_t)guest;
    uint64_t addr = (uint64_t)(uintptr_t)(info ? info->si_addr : NULL);
#ifdef ME1_HLE_HISTORY
    if (lift_host_hle_history_dump) lift_host_hle_history_dump();
#endif
    /* Host PC is lifted code; x26 = guest RSP, x28 = base. Report guest-relative fault address. */
    dprintf(STDOUT_FILENO, "HOST_BLOCK_FAULT signal=%d addr=0x%llx host_pc=0x%llx x28=0x%llx x26=0x%llx guest_rel=0x%llx\n",
            signal_number, (unsigned long long)addr, (unsigned long long)pc,
            uc ? (unsigned long long)uc->uc_mcontext.regs[28] : 0ull,
            uc ? (unsigned long long)uc->uc_mcontext.regs[26] : 0ull,
            (unsigned long long)(addr - base));
    if (uc) {
        uint64_t x26 = uc->uc_mcontext.regs[26];
        for(int i=0;i<31;i++) dprintf(1,"T1937_REG x%d=0x%llx\n",i,(unsigned long long)uc->uc_mcontext.regs[i]);
        dprintf(1,"T1937_OBJECT global=0x%llx vtable=0x%llx method=0x%llx last=%s\n",*(unsigned long long*)(guest+0x2777c00),*(unsigned long long*)(guest+0x23dab98),*(unsigned long long*)(guest+0x23daba0),lift_last_shim);

        dprintf(STDOUT_FILENO, "HOST_FAULT_REGS x0=0x%llx x16=0x%llx x19=0x%llx x20=0x%llx x24=0x%llx ret0=0x%llx ret1=0x%llx\n",
                (unsigned long long)uc->uc_mcontext.regs[0], (unsigned long long)uc->uc_mcontext.regs[16],
                (unsigned long long)uc->uc_mcontext.regs[19], (unsigned long long)uc->uc_mcontext.regs[20],
                (unsigned long long)uc->uc_mcontext.regs[24],
                (unsigned long long)*(uint64_t *)(uintptr_t)(base + x26), (unsigned long long)*(uint64_t *)(uintptr_t)(base + x26 + 8));
        if (x26 + 24u * 8u <= LIFT_GUEST_SIZE) {
            dprintf(STDOUT_FILENO, "HOST_FAULT_STACK");
            for (unsigned i = 0; i < 24; i++)
                dprintf(STDOUT_FILENO, " [%u]=0x%llx", i, (unsigned long long)*(uint64_t *)(uintptr_t)(base + x26 + i * 8u));
            dprintf(STDOUT_FILENO, "\n");
        }
        if (x26 + 512u * 8u <= LIFT_GUEST_SIZE) {
            dprintf(STDOUT_FILENO, "HOST_FAULT_CODEPTRS");
            for (unsigned i = 0; i < 512; i++) {
                uint64_t v = *(uint64_t *)(uintptr_t)(base + x26 + i * 8u);
                if (v >= 0x1000u && v < 0x1d00000u) dprintf(STDOUT_FILENO, " [%u]=0x%llx", i, (unsigned long long)v);
            }
            dprintf(STDOUT_FILENO, "\n");
        }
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
    t1948_timeout();
    me1_host_dump_threads(host_flag_last, (unsigned)host_flag_reads, (unsigned)host_flag_changes);
    if (me1_host_loop_probe_dump) me1_host_loop_probe_dump();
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
    uint64_t blocks_main = me1_host_loop_probe_blocks ? me1_host_loop_probe_blocks(-1) : 0;
    uint64_t blocks_workers = 0;
    if (me1_host_loop_probe_blocks)
        for (int slot = 0; slot < 48; slot++) blocks_workers += me1_host_loop_probe_blocks(slot);
    dprintf(STDOUT_FILENO,
            "HOST_SAMPLE n=%d slot=%d blocks_main=%llu blocks_workers=%llu host_pc=0x%llx x19=0x%llx x26=0x%llx x27=0x%llx x28=0x%llx\n",
            ++host_sample_count, me1_current_slot(), (unsigned long long)blocks_main,
            (unsigned long long)blocks_workers, (unsigned long long)uc->uc_mcontext.pc,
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
    dprintf(1,"T2039_TLS_SCOPE native_tid=%ld hle_calls=current_native_thread last_shim=current_native_thread other_threads=unobserved global_aggregate=unavailable\n",(long)syscall(SYS_gettid));
    /* Preserve the final HLE/FIOS records when QEMU reports a guest brk/SIGTRAP. */
    setvbuf(stdout, NULL, _IONBF, 0);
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
    /* T1938 has no sampling or synthetic navigation. */
    if (getenv("ME1_SAMPLE_MS")) return 8;
    const char *pad=getenv("ME1_PAD_SCRIPT");
    if(!pad || !*pad)return 8;
    { const char *p=pad;unsigned intervals=0;
      while(*p) {char *e;double start=strtod(p,&e);if(e==p||*e!='-')return 8;p=e+1;
        double end=strtod(p,&e);if(e==p||*e!=':'||start<0||end<=start||end-start>0.301||end>600)return 8;p=e+1;
        unsigned long mask=strtoul(p,&e,0);if(e==p||mask!=0x4000||(*e&&*e!='+'))return 8;
        if(++intervals>120)return 8;p=*e?e+1:e;
      }
    }
    extern int t1938_configure_roots(void);
    extern int t1943_preflight_savedata(void);
    if (t1938_configure_roots() || t1943_preflight_savedata()) return 9;

    printf("T1957_HEAP_READY provider=wrapped_retained_core rejection_walk=bounded readonly=1\n");
    printf("HOST_LINK_OK\n");
    int rc = lift_arena_map();
    printf("HOST_ARENA_MAP rc=%d base=%p size=0x%llx\n", rc, (void *)guest, (unsigned long long)LIFT_GUEST_SIZE);
    if (rc) return 2;
    const char *img = getenv("ME1_GUEST_IMAGE");
    long n = lift_arena_load_image(img ? img : "out/lift/guest_image.bin");
    printf("HOST_IMAGE_LOAD bytes=%ld\n", n);
    if (n < 0) return 3;
    lift_arena_init_state();
#ifdef ME1_HOST_VC_MOCK
    { extern int lift_vc_bridge_start(void *,uint32_t,uint32_t,void *,size_t);
      extern void lift_vc_bridge_attach(const uint8_t *,uint64_t);
      if (lift_vc_bridge_start(NULL,1920,1080,guest,LIFT_GUEST_SIZE)) return 4;
      lift_vc_bridge_attach(guest,LIFT_GUEST_SIZE); }
#endif
    {
        extern int lift_heap_stats_on __attribute__((weak));
        const char *hs = getenv("ME1_HEAP_STATS");
        if (&lift_heap_stats_on && hs && *hs && *hs != '0') lift_heap_stats_on = 1;
        extern int lift_heap_enabled __attribute__((weak));
        const char *ha = getenv("ME1_HEAP_ALLOC");               /* 0 = bare's allocator (baseline) */
        if (&lift_heap_enabled && ha && *ha == '0') lift_heap_enabled = 0;
    }
    {
        extern void lift_render_set_guest(const uint8_t *, uint64_t) __attribute__((weak));
        extern void lift_render_enable_stats(int) __attribute__((weak));
        const char *rs = getenv("ME1_RENDER_STATS");
        if (lift_render_set_guest && lift_render_enable_stats && rs && *rs && *rs != '0') {
            lift_render_set_guest(guest, LIFT_GUEST_SIZE);
            lift_render_enable_stats(1);
        }
    }
    printf("HOST_PATCH_IMPORTS rc=%d\n", lift_patch_imports());
    if(t1948_install()) return 48;
    t1964_cut("entry");
#ifdef ME1_HOST_VC_MOCK
    if (getenv("ME1_VC_DISPATCH_TEST")) {
        extern int vc_dispatch_test(void); extern void lift_vc_bridge_stop(void);
        int test=vc_dispatch_test(); lift_vc_bridge_stop(); return test;
    }
#endif
    extern int lift_stop_on_placeholder; extern unsigned lift_hle_limit;
    const char *e;
    if ((e = getenv("ME1_STOP_AT_PLACEHOLDER"))) lift_stop_on_placeholder = atoi(e);
    if ((e = getenv("ME1_HLE_LIMIT"))) lift_hle_limit = (unsigned)atoi(e);
    e = getenv("ME1_ENTRY");
    if (e && !strcmp(e, "0x80")) {
        extern void _fn_0x80(void);
        extern uint64_t call_guest_prologue(void *fn, uint64_t base, uint64_t sp, uint64_t fs, uint64_t rdi, uint64_t rsi);
        printf("HOST_ENTRY _fn_0x80 stop_at_placeholder=%d hle_limit=%u\n", lift_stop_on_placeholder, lift_hle_limit);
        fflush(stdout);
        extern int me1_native_main_start(void);
        if(me1_native_main_start())return 42;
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
