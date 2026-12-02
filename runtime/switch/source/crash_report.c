/* Crash report for runtime-lift.nro: when any thread takes a CPU exception, libnx runs
 * __libnx_exception_handler on its own stack.  We write a plain-text report straight to the SD log fd
 * (write(2), no printf/malloc/stdio: the faulting thread may hold their locks) and terminate with
 * svcExitProcess.  NEVER svcReturnFromException (bad SVC, freezes the console).
 *
 * Pattern adapted from OpenBLOPS-NX src/nx/nx_main.cpp:406-533 (GPL-3.0; repo is GPL-3.0, decision #21).
 *
 * Output (sdmc:/<name>.log, via lift_log_fd): LIFT_CRASH header, error_desc name, pc/lr as elf+0x..., far,
 * esr, pstate, sp, 29 GPRs, then the first 32 words of the faulting thread's stack, from sp to the end of
 * its memory region, that point into the NRO .text block ("sp+0x.. elf+0x.."). elf+0x is relative to the start
 * of the memory block that holds this handler (the NRO text), so it matches `nm`/the linker map of the ELF. */
#include <switch.h>
#include <stdalign.h>
#include <stdint.h>
#include <string.h>
#include <unistd.h>

extern int lift_log_fd(void);

/* Leave ample room for the formatter and the libnx exception entry itself. */
alignas(16) u8 __nx_exception_stack[0x20000];
u64 __nx_exception_stack_size = sizeof(__nx_exception_stack);

static ThreadExceptionDump g_dump;
static volatile int g_in_handler;
static char g_line[512];
static u64 g_text_base, g_text_end;

static int g_fd = -1;

static void out_raw(const char *s, size_t n) {
    if (g_fd >= 0) { ssize_t w = write(g_fd, s, n); (void)w; }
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
        svcSleepThread(3000000000ll);
        svcExitProcess();
        for (;;) {}
    }
    memcpy(&g_dump, ctx, sizeof g_dump);
    g_fd = lift_log_fd();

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

    /* Melee patch 4603-4640: check permissions and mapping before each frame access. */
    u64 frame = g_dump.fp.x;
    for (unsigned depth = 0; depth < 32; depth++) {
        if ((frame & 15) || frame < g_dump.sp.x || frame - g_dump.sp.x > 0x200000ull ||
            R_FAILED(svcQueryMemory(&mi, &pi, frame)) || !(mi.perm & Perm_R) ||
            frame < mi.addr || frame - mi.addr > mi.size || mi.size - (frame - mi.addr) < 16) break;
        const u64 *words = (const u64 *)(uintptr_t)frame;
        u64 next = words[0], lr = words[1];
        put_s("LIFT_CRASH frame="); put_hex(depth); put_s(" fp="); put_hex(frame); put_s(" lr="); put_elf(lr); flush_line();
        if (next <= frame) break;
        frame = next;
    }
    if (g_fd >= 0) fsync(g_fd);
    svcExitProcess();
    for (;;) {}
}
