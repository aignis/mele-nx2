/* Diagnostic-only crumbs for the 0x42310 crash (not part of the standard runtime-lift).
 * lift_crumb_c is called from tools/instrument_crumbs.py sequences via lift_crumb_asm.
 * Disarmed until the strstr(rsi=0x1cf74cb) return that precedes the crash in run12, so the
 * thousands of earlier passes through the instrumented functions cost no SD writes.
 * Each crumb is a fixed 96-byte text line written at offset (seq % SLOTS) * 96 with fsync,
 * in sdmc:/<LIFT_NAME>.c42.txt.  The line with the highest seq is the last one that ran. */
#include <switch.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

#define LIFT_STR2(x) #x
#define LIFT_STR(x) LIFT_STR2(x)
#define SLOTS 8192u

u32 __nx_exception_ignoredebug = 1;

extern int me1_current_slot(void);
static volatile int g_armed;
static int g_fd = -1;
static unsigned long long g_seq;
static Mutex g_lock;

static void put(unsigned id, unsigned long long sp, unsigned long long a, unsigned long long b) {
    char line[128];
    mutexLock(&g_lock);
    unsigned long long seq = ++g_seq;
    int n = snprintf(line, sizeof line, "%09llu id=%05u t=%02d sp=%010llx x16=%010llx x26=%010llx",
                     seq, id, me1_current_slot() + 1, sp, a, b);
    if (n < 0) n = 0;
    if (n > 95) n = 95;
    memset(line + n, ' ', 95 - (unsigned)n);
    line[95] = '\n';
    if (lseek(g_fd, (off_t)((seq % SLOTS) * 96u), SEEK_SET) >= 0) {
        (void)write(g_fd, line, 96);
        fsync(g_fd);
    }
    mutexUnlock(&g_lock);
}

static void arm(unsigned id, unsigned long long a) {
    if (g_armed) return;
    mutexInit(&g_lock);
    g_fd = open("sdmc:/" LIFT_STR(LIFT_NAME) ".c42.txt", O_RDWR | O_CREAT | O_TRUNC, 0666);
    if (g_fd < 0) return;
    g_armed = 1;
    put(id, 0, a, 0);
}

/* id 65535 = armed (x16 field = site), id 0 = indirect dispatch (x16 field = guest block). */
void lift_crumb_c(unsigned id, unsigned long long sp, unsigned long long x16, unsigned long long x26) {
    if (g_armed) put(id, sp, x16, x26);
}

void lift_crumb_hle(uint64_t site, const uint64_t *a) {
    if (!g_armed && site == 0x1cf4b70u && a[4] == 0x1cf74cbu) arm(65535u, site);
}

void lift_crumb_block(uint64_t block) {
    if (g_armed) put(0, (unsigned long long)(uintptr_t)__builtin_frame_address(0), block, 0);
}
