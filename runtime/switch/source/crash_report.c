#include "lift_terminal_runtime.h"
/* Crash report for runtime-lift.nro: when any thread takes a CPU exception, libnx runs
 * __libnx_exception_handler on its own stack.  We write a plain-text report straight to the SD log fd
 * (write(2), no printf/malloc/stdio: the faulting thread may hold their locks) and terminate with
 * svcExitProcess.  NEVER svcReturnFromException (bad SVC, freezes the console).
 *
 * Pattern adapted from OpenBLOPS-NX src/nx/nx_main.cpp:406-533 (GPL-3.0; repo is GPL-3.0, decision #21).
 *
 * Output (sdmc:/<name>.log, via lift_log_fd): LIFT_CRASH header, error_desc name, pc/lr as elf+0x..., far,
 * esr, pstate, sp and 29 GPRs. No stack scan. elf+0x is relative to the start
 * of the memory block that holds this handler (the NRO text), so it matches `nm`/the linker map of the ELF. */
#include <switch.h>
#include "lift_session.h"
#include "lift_abort_context.h"
#include "lift_cpu_fault.h"
#include <stdalign.h>
#include <stdint.h>
#include <string.h>
#include <unistd.h>

extern int lift_log_fd(void);

/* Leave ample room for the formatter and the libnx exception entry itself. */
alignas(16) u8 __nx_exception_stack[0x20000];
u64 __nx_exception_stack_size = sizeof(__nx_exception_stack);
u32 __nx_exception_ignoredebug = 1;

static ThreadExceptionDump g_dump;
static volatile int g_in_handler;
static char g_line[512];
static u64 g_text_base, g_text_end;

static int g_fd = -1;

static void out_raw(const char *s, size_t n) {
    if (g_fd >= 0) { ssize_t w = write(g_fd, s, n); (void)w; }
    svcOutputDebugString(s, n);
    if (g_fd >= 0) fsync(g_fd);
}

/* tiny formatter: appends to g_line */
static size_t g_len;
static void put_s(const char *s) { while (*s && g_len < sizeof g_line - 1) g_line[g_len++] = *s++; }
static void put_hex(u64 v) {
    static const char d[] = "0123456789abcdef";
    char t[16];
    int n = 0;
    do { t[n++] = d[v & 15]; v >>= 4; } while (v);
    put_s("0x");
    while (n) { if (g_len < sizeof g_line - 1) g_line[g_len++] = t[--n]; }
}
static void put_elf(u64 a) {
    if (a >= g_text_base && a < g_text_end) { put_s("elf+"); put_hex(a - g_text_base); }
    else put_hex(a);
}
static void flush_line(void) { put_s("\n"); out_raw(g_line, g_len); g_len = 0; }

static const char *desc_name(u32 d) {
    switch (d) {
    case 0x100: return "InstructionAbort";
    case 0x101: return "Other(data abort etc.)";
    case 0x102: return "MisalignedPC";
    case 0x103: return "MisalignedSP";
    case 0x104: return "Trap/Uncategorized";
    case 0x106: return "SError";
    case 0x301: return "BadSVC";
    default: return "Unknown";
    }
}

__attribute__((used,noinline)) void __libnx_exception_handler(ThreadExceptionDump *ctx) {
    if (__atomic_exchange_n(&g_in_handler, 1, __ATOMIC_ACQ_REL)) {   /* re-entry: a fault inside the handler */
        lift_terminal_fault(ctx->pc.x,ctx->lr.x,ctx->far.x,ctx->esr);
        svcSleepThread(3000000000ll);
        svcExitProcess();
        for (;;) {}
    }
    lift_terminal_fault(ctx->pc.x,ctx->lr.x,ctx->far.x,ctx->esr);
    memcpy(&g_dump, ctx, sizeof g_dump);
    g_fd = lift_session_emergency_fd();
    (void)lift_session_failure("cpu_exception","__libnx_exception_handler",g_dump.error_desc,0,-1,0);

    /* Emit the identifying line before querying memory or scanning the faulting stack.  Those
     * operations are useful diagnostics but must not prevent the basic report from surviving a
     * damaged address space or a too-small exception stack. */
    put_s("LIFT_CRASH desc="); put_hex(g_dump.error_desc); put_s(" "); put_s(desc_name(g_dump.error_desc)); flush_line();

    MemoryInfo mi; u32 pi;
    g_text_base = g_text_end = 0;
    if (R_SUCCEEDED(svcQueryMemory(&mi, &pi, (u64)(uintptr_t)&__libnx_exception_handler))) {
        g_text_base = mi.addr;
        g_text_end = mi.addr + mi.size;
    }

    put_s("LIFT_CRASH text="); put_hex(g_text_base); put_s("-"); put_hex(g_text_end); flush_line();
    put_s("LIFT_CRASH pc="); put_elf(g_dump.pc.x); put_s(" lr="); put_elf(g_dump.lr.x);
    put_s(" far="); put_hex(g_dump.far.x); put_s(" esr="); put_hex(g_dump.esr);
    put_s(" pstate="); put_hex(g_dump.pstate); put_s(" sp="); put_hex(g_dump.sp.x);
    put_s(" fp="); put_elf(g_dump.fp.x); flush_line();
    for (int i = 0; i < 29; i += 4) {
        put_s("LIFT_CRASH x"); put_hex((u64)i); put_s(":");
        for (int j = i; j < i + 4 && j < 29; j++) { put_s(" "); put_hex(g_dump.cpu_gprs[j].x); }
        flush_line();
    }

    /* Do not walk an arbitrary faulting stack here: on Switch 2 that can re-fault the handler
     * before the report is closed.  The register dump above is sufficient to identify the PC. */
    put_s("LIFT_CRASH stack_scan=skipped"); flush_line();
    if (g_fd >= 0) fsync(g_fd);
    svcExitProcess();
    for (;;) {}
}

/* T4052: CPU/JIT faults (unsupported recompiled instruction, incomplete runtime
 * helper) only reached the weak no-op sink in lift_cpu_fault.c, so the process
 * exited with the record still in RAM. Persist it through the terminal sink
 * before svcExitProcess, like every other terminal cause. */
__attribute__((used)) void lift_cpu_fault_notify(const LiftCpuFault *fault) {
    if (!fault) return;
    lift_terminal_values("cpu_fault", fault->kind, fault->site, fault->function, fault->host_return);
    char detail[sizeof fault->helper + sizeof fault->message + 3];
    size_t n = 0;
    for (const char *s = fault->helper; s && *s && n + 3 < sizeof detail; ++s) detail[n++] = *s;
    if (n + 3 < sizeof detail) { detail[n++] = ' '; detail[n++] = '|'; detail[n++] = ' '; }
    for (const char *s = fault->message; s && *s && n + 1 < sizeof detail; ++s) detail[n++] = *s;
    lift_terminal_record("cpu_fault_detail", detail, n);
}

/* Abort is not a CPU exception: persist the entry snapshot explicitly before
 * libc terminates. Uses the existing formatter and preopened emergency fd.
 * Earlier cause records remain append-only, including upstream assert hooks. */
void lift_crash_report_abort(const LiftAbortContext *ctx) {
 lift_terminal_values("abort_context",ctx->pc,ctx->x[30],ctx->sp,0);
 if (__atomic_exchange_n(&g_in_handler,1,__ATOMIC_ACQ_REL)) return;
 g_fd=lift_session_emergency_fd();
 put_s("LIFT_ABORT schema=1 build=");put_s(lift_session_build());
 put_s(" run=");put_s(lift_session_run());
 put_s(" scope=abort_entry stack_scan=skipped gpr_valid=");put_hex(ctx->gpr_valid);flush_line();
 u64 tid=0;Result rc=svcGetThreadId(&tid,CUR_THREAD_HANDLE);
 Thread *self=threadGetSelf();
 put_s("LIFT_ABORT thread_id=");put_hex(tid);put_s(" tid_rc=");put_hex(rc);
 put_s(" handle=");put_hex(self?self->handle:0);
 put_s(" core=");put_hex((u64)svcGetCurrentProcessorNumber());flush_line();
 MemoryInfo mi;u32 pi;g_text_base=g_text_end=0;
 rc=svcQueryMemory(&mi,&pi,ctx->pc);
 if(R_SUCCEEDED(rc)){g_text_base=mi.addr;g_text_end=mi.addr+mi.size;}
 put_s("LIFT_ABORT anchor_pc=");put_hex(ctx->pc);put_s(" text_base=");put_hex(g_text_base);
 put_s(" text_end=");put_hex(g_text_end);put_s(" query_rc=");put_hex(rc);flush_line();
 put_s("LIFT_ABORT pc=");put_elf(ctx->pc);put_s(" caller_pc=");put_elf(ctx->x[30]);
 put_s(" caller_raw=");put_hex(ctx->x[30]);put_s(" sp=");put_hex(ctx->sp);
 put_s(" fp=");put_hex(ctx->x[29]);flush_line();
 if(ctx->gpr_valid) for(unsigned i=0;i<31;i+=4){
  put_s("LIFT_ABORT x");put_hex(i);put_s(":");
  for(unsigned j=i;j<i+4 && j<31;j++){put_s(" ");put_hex(ctx->x[j]);}flush_line();
 }
 put_s("LIFT_ABORT context_end=1\n");out_raw(g_line,g_len);g_len=0;
}
