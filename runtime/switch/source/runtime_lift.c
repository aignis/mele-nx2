/* runtime-lift.nro entry: boots the lifted ME1 corpus (PIE/RELR, linked into this NRO) on the
 * real runtime/bare HLE, with the Switch-side platform layer in lift_*.c / lift_nro_io.c.
 *
 * Decision #13: no consoleInit anywhere (it retains the GSV root and zeroes
 * vkEnumeratePhysicalDevices on Switch 2).  Log = sdmc:/runtime-lift.log (flushed every second,
 * works with no PC) + nxlink stdio (TCP 28771) when launched through nxlink.
 * Decision #4: marks before and at the top of main (LIFT_APPINIT_OK / LIFT_MAIN) so a hang in the
 * sm/applet/hid/fs window is visible: the SD log is only opened after fsdevMountSdmc, so earlier
 * marks are kept in RAM and written as soon as the file exists.
 *
 * Run: SD card needs  /me1/guest_image.bin  (out/lift/guest_image.bin) and the dump's ME1
 * folder copied to  /me1/ME1/  (BIOGame/..., Binaries/...).  See PROGRESS.md. */
#include <switch.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include "lift_guest_arena.h"

extern void _fn_0x80(void);
extern int lift_patch_imports(void);
extern uint64_t call_guest_prologue(void *fn, uint64_t base, uint64_t sp, uint64_t fs, uint64_t rdi, uint64_t rsi);
extern unsigned lift_hle_calls, lift_thread_switches;
extern const char *lift_last_shim;
extern void lift_log_early(const char *s);
extern void lift_log_open_sd(const char *path);
extern int lift_log_attach_nxlink(void);
extern void lift_log_flush(void);
extern int lift_sampler_start(void);

#define RUNTIME_STACK (32u * 1024u * 1024u)
static volatile int g_entry_done;
static uint64_t g_entry_rax;

static void mark(const char *s) { printf("%s\n", s); fflush(stdout); }

void userAppInit(void) { lift_log_early("LIFT_APPINIT_OK"); }

/* The lifted code recurses on the host stack: run it on its own big thread (the cooperative
 * guest threads are fibers on this OS thread, switched by lift_threads.c). */
static void runtime_thread(void *arg) {
    (void)arg;
    mark("LIFT_ENTRY _fn_0x80");
    g_entry_rax = call_guest_prologue((void *)&_fn_0x80, (uint64_t)(uintptr_t)guest, LIFT_STACK_OFF, LIFT_TLS_OFF,
                                      LIFT_ARGS_OFF, LIFT_ARGS_OFF + 0x40);
    g_entry_done = 1;
}

int main(void) {
    lift_log_early("LIFT_MAIN");                           /* first line of main */
    char buf[160];
    Result rc = fsdevMountSdmc();
    if (R_SUCCEEDED(rc)) lift_log_open_sd("sdmc:/runtime-lift.log");
    lift_log_early(R_SUCCEEDED(rc) ? "LIFT_FS_OK" : "LIFT_FS_FAIL");
    int nx = lift_log_attach_nxlink();
    mark(nx ? "LIFT_NXLINK_OK (stdio -> PC, TCP 28771)" : "LIFT_NXLINK_FAIL (SD log only)");
    mark("LIFT_NO_CONSOLEINIT");
    PadState pad;
    padConfigureInput(8, HidNpadStyleSet_NpadStandard);
    padInitializeAny(&pad);
    mark("LIFT_PAD_OK");
    int sr = lift_sampler_start();
    snprintf(buf, sizeof buf, "LIFT_SAMPLER rc=%d", sr); mark(buf);

    int arc = lift_arena_map();
    snprintf(buf, sizeof buf, "LIFT_ARENA %s rc=%d base=%p size=0x%llx", arc ? "FAIL" : "OK", arc, (void *)guest,
             (unsigned long long)LIFT_GUEST_SIZE);
    mark(buf);
    int ok = 0;
    if (!arc) {
        long n = lift_arena_load_image("sdmc:/me1/guest_image.bin");
        snprintf(buf, sizeof buf, "LIFT_IMAGE %s bytes=%ld", n < 0 ? "FAIL" : "OK", n); mark(buf);
        if (n > 0) {
            lift_arena_init_state();
            snprintf(buf, sizeof buf, "LIFT_PATCH_IMPORTS rc=%d", lift_patch_imports()); mark(buf);
            ok = 1;
        }
    }
    if (ok) {
        static Thread t;
        Result tr = threadCreate(&t, runtime_thread, NULL, NULL, RUNTIME_STACK, 0x2C, -2);
        if (R_SUCCEEDED(tr)) tr = threadStart(&t);
        snprintf(buf, sizeof buf, "LIFT_RUNTIME_THREAD rc=0x%x", (unsigned)tr); mark(buf);
    }
    mark("LIFT_READY (press + to exit)");
    int reported = 0;
    for (;;) {
        padUpdate(&pad);
        if (padGetButtonsDown(&pad) & HidNpadButton_Plus) break;
        if (g_entry_done && !reported) {
            reported = 1;
            snprintf(buf, sizeof buf, "LIFT_ENTRY_DONE rax=0x%llx hle=%u switches=%u last_shim=%s",
                     (unsigned long long)g_entry_rax, lift_hle_calls, lift_thread_switches,
                     lift_last_shim ? lift_last_shim : "-");
            mark(buf);
        }
        svcSleepThread(50000000ll);
    }
    mark("LIFT_EXIT");
    lift_log_flush();
    return 0;
}
