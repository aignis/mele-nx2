#include "partial-mode.h"
#include "lift_terminal_runtime.h"
#include "lift_session.h"
#include "capture.h"
#include "lift_overlay.h"
/* runtime-lift.nro entry: boots the lifted ME1 corpus (PIE/RELR, linked into this NRO) on the
 * real runtime/bare HLE, with the Switch-side platform layer in lift_*.c / lift_nro_io.c.
 *
 * Decision #13: no consoleInit anywhere (it retains the GSV root and zeroes
 * vkEnumeratePhysicalDevices on Switch 2).  Log = sdmc:/<name>.log (flushed every second, works with no
 * PC) + nxlink stdio (TCP 28771) when launched through nxlink.  EVERY mark of main is also appended,
 * open+close, to sdmc:/<name>.partial and sent to svcOutputDebugString, so a crash loses nothing.
 *
 * Bisect family: `make -f Makefile.runtime-lift STOP=n` builds runtime-lift-sN.nro, which runs the
 * steps up to N and then exits cleanly (own <name>.log / .partial):
 *   STOP=1 after the guest arena      STOP=2 after reading guest_image.bin
 *   STOP=3 after init_state+patch_imports
 *   STOP=4 after creating and starting the runtime thread, WITHOUT jumping to the guest
 *   (no STOP) the full run: jump to _fn_0x80.
 *
 * Run: SD card needs  /me1/guest_image.bin  (out/lift/guest_image.bin) and the dump's ME1
 * folder copied to  /me1/ME1/  (BIOGame/..., Binaries/...).  See PROGRESS.md. */
#include <switch.h>
#include "lift_capture_context.h"
#include "lift_capture_exit.h"
#include "lift_off_bench.h"
#include "lift_vc_profile.h"
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#ifdef LIFT_SHEPARD_TRACE
#include <time.h>
#endif
#include <unistd.h>
#include "lift_guest_arena.h"
#include "lift_hle_io.h"
#include "lift_rumble.h"
#include "lift_exit_chord.h"
#include "lift_diag.h"
#include "lift_session.h"

/* AppletDisplay launch order follows switchbrew/switch-examples,
 * applet/libapplets/software-keyboard. libounce supplies the same API. */
static SwkbdInline g_name_keyboard;
enum { NAME_KEYBOARD_CAP = sizeof g_name_keyboard.calcArg.inputText / sizeof(uint16_t) - 1 };
static uint16_t g_name_edit[NAME_KEYBOARD_CAP + 1];
static uint32_t g_name_limit;
static int g_name_reply, g_name_shown;
static uint64_t g_name_started, g_name_update;

static void name_keyboard_accept(const char *text, SwkbdDecidedEnterArg *arg) {
    (void)arg;
    ssize_t units = utf8_to_utf16(g_name_edit, (const uint8_t *)text, g_name_limit);
    if (units < 0 || (size_t)units > g_name_limit) g_name_reply = ME1_SWKBD_FAILED;
    else {
        g_name_edit[units] = 0;
        g_name_reply = ME1_SWKBD_ACCEPTED;
    }
}

static void name_keyboard_cancel(void) { g_name_reply = ME1_SWKBD_CANCELLED; }

int me1_swkbd_open(const uint16_t *text, uint32_t max_units) {
    uint8_t initial[NAME_KEYBOARD_CAP * 3 + 1];
    g_name_limit = max_units < NAME_KEYBOARD_CAP ? max_units : NAME_KEYBOARD_CAP;
    uint32_t length = 0;
    while (length <= g_name_limit && text[length]) ++length;
    if (length > g_name_limit) return 0;
    ssize_t bytes = utf16_to_utf8(initial, text, sizeof initial - 1);
    if (bytes < 0 || (size_t)bytes >= sizeof initial) return 0;
    initial[bytes] = 0;

    Result rc = swkbdInlineCreate(&g_name_keyboard);
    if (R_FAILED(rc)) {
        fprintf(stderr, "IME_NAME swkbd create rc=0x%x\n", (unsigned)rc);
        return 0;
    }
    rc = swkbdInlineLaunchForLibraryApplet(&g_name_keyboard, SwkbdInlineMode_AppletDisplay, 0);
    if (R_FAILED(rc)) {
        fprintf(stderr, "IME_NAME swkbd launch rc=0x%x\n", (unsigned)rc);
        swkbdInlineClose(&g_name_keyboard);
        return 0;
    }
    g_name_reply = ME1_SWKBD_RUNNING;
    g_name_shown = 0;
    g_name_started = armGetSystemTick();
    g_name_update = 0;
    swkbdInlineSetDecidedEnterCallback(&g_name_keyboard, name_keyboard_accept);
    swkbdInlineSetDecidedCancelCallback(&g_name_keyboard, name_keyboard_cancel);
    swkbdInlineSetInputText(&g_name_keyboard, (const char *)initial);
    swkbdInlineSetCursorPos(&g_name_keyboard, (s32)length);
    SwkbdAppearArg appear;
    swkbdInlineMakeAppearArg(&appear, SwkbdType_Normal);
    swkbdInlineAppearArgSetStringLenMax(&appear, (s32)g_name_limit);
    swkbdInlineAppearArgSetOkButtonText(&appear, "Done");
    swkbdInlineAppear(&g_name_keyboard, &appear);
    return 1;
}

int me1_swkbd_poll(uint16_t *text, uint32_t max_units) {
    uint64_t tick = armGetSystemTick();
    if (g_name_update && armTicksToNs(tick - g_name_update) < 8000000) return ME1_SWKBD_RUNNING;
    g_name_update = tick;
    SwkbdState state = SwkbdState_Inactive;
    Result rc = swkbdInlineUpdate(&g_name_keyboard, &state);
    if (R_FAILED(rc)) {
        fprintf(stderr, "IME_NAME swkbd update rc=0x%x\n", (unsigned)rc);
        return ME1_SWKBD_FAILED;
    }
    if (!g_name_shown && state == SwkbdState_Shown) {
        g_name_shown = 1;
        LIFT_DIAG_PUTS("IME_NAME swkbd shown");
    }
    if (g_name_reply == ME1_SWKBD_ACCEPTED) {
        size_t length = 0;
        while (g_name_edit[length]) ++length;
        if (length > max_units) return ME1_SWKBD_FAILED;
        memcpy(text, g_name_edit, (length + 1) * sizeof *text);
    }
    if (g_name_reply != ME1_SWKBD_RUNNING) return g_name_reply;
    if (!appletHolderActive(&g_name_keyboard.holder) ||
        (g_name_shown && state == SwkbdState_Initialized) ||
        (!g_name_shown && armTicksToNs(tick - g_name_started) > 8000000000ull)) return ME1_SWKBD_FAILED;
    return ME1_SWKBD_RUNNING;
}

uint32_t me1_swkbd_close(void) {
    Result rc = swkbdInlineClose(&g_name_keyboard);
    if (R_FAILED(rc)) fprintf(stderr, "IME_NAME swkbd close rc=0x%x\n", (unsigned)rc);
    return rc;
}

/* Real controller -> guest. The host main thread (idle loop below) samples libnx every ~8 ms into this snapshot; the guest
 * thread reads it from scePadReadState/scePadRead (lift_hle_io.c sample_pad -> sampler). Buttons use Nintendo semantics
 * for confirm/back (Switch A = Cross = accept, B = Circle = back, X = Triangle, Y = Square); everything else is positional
 * (me1_pad_buttons_from_hid). '+' also reaches the guest as OPTIONS but still closes the NRO. */
static volatile uint64_t g_hid_buttons;
static volatile int32_t g_hid_lx, g_hid_ly, g_hid_rx, g_hid_ry;
static int nro_pad_sampler(Me1PadSample *s) {
    uint64_t h = g_hid_buttons;
    uint64_t swapped = h & ~(ME1_HID_A | ME1_HID_B);
    if (h & ME1_HID_A) swapped |= ME1_HID_B;       /* A -> Cross */
    if (h & ME1_HID_B) swapped |= ME1_HID_A;       /* B -> Circle */
    me1_pad_sample_from_hid(s, swapped, g_hid_lx, g_hid_ly, g_hid_rx, g_hid_ry);
    return 1;
}

#ifndef LIFT_NAME
#define LIFT_NAME runtime-lift
#endif
#ifndef LIFT_STOP
#define LIFT_STOP 0
#endif
#define LIFT_STR2(x) #x
#define LIFT_STR(x) LIFT_STR2(x)
#define LIFT_BUILD_HASH "8594597"
#if LIFT_TRACE_RING
#define LIFT_TRACE_MODE "trace_ring"
#else
#define LIFT_TRACE_MODE "no_ring"
#endif

extern void _fn_0x80(void);
extern int lift_patch_imports(void);
extern uint64_t call_guest_prologue(void *fn, uint64_t base, uint64_t sp, uint64_t fs, uint64_t rdi, uint64_t rsi);
extern _Thread_local unsigned lift_hle_calls;
extern unsigned lift_thread_switches;
extern _Thread_local const char *lift_last_shim;
extern void lift_log_early(const char *s);
extern int lift_early_mark(const char *tag);
extern void lift_log_open_sd(const char *path);
extern int lift_log_attach_nxlink(void);
extern void lift_log_flush(void);
#ifdef LIFT_GFX
extern void lift_gfx_install(const uint8_t *guest, uint64_t guest_size, uint32_t present_frames);
#ifndef LIFT_GFX_PRESENT_FRAMES
#define LIFT_GFX_PRESENT_FRAMES 3u /* perf2: the swapchain is persistent now, the last presented image stays on screen; 120 frames blocked the guest 2 s per job */
#endif
#endif
extern int lift_sampler_start(void);
extern void lift_fios_selfcheck(void);
extern void lift_sampler_stop(void);
extern void lift_trace_open(void);
extern void lift_trace(const char *kind, const char *name, uint64_t a, uint64_t b);
extern void lift_trace_tail_flush(void);
#ifndef LIFT_FAULT
#define LIFT_FAULT 0
#endif

#define RUNTIME_STACK (32u * 1024u * 1024u)
static volatile int g_entry_done, g_thread_ran;
static uint64_t g_entry_rax;

/* Every mark: SD .partial (open+append+close), debug string, stdout (ring -> .log / nxlink). */
static void mark(const char *s) {
    if (!lift_diag_enabled()) {
        if (strstr(s, "FAIL") || strstr(s, "ERROR")) fprintf(stderr, "%s\n", s);
        return;
    }
    lift_early_mark(s);
    printf("%s\n", s);
    fflush(stdout);
    lift_log_flush();
}
/* fmt takes up to two %ld */
static void markf(const char *fmt, long a, long b) {
    if (!lift_diag_enabled()) return;
    char m[160];
    snprintf(m, sizeof m, fmt, a, b);
    mark(m);
}

void userAppInit(void) { lift_log_early("LIFT_APPINIT_OK"); }

/* The lifted code recurses on the host stack: run it on its own big thread (the cooperative
 * guest threads are fibers on this OS thread, switched by lift_threads.c). */
extern void me1_threads_activate_main(void);
static void runtime_thread(void *arg) {
    me1_threads_activate_main();
    (void)arg;
    g_thread_ran = 1;
    mark("LIFT_RUNTIME_THREAD_RUNNING");
#if LIFT_STOP == 4
    g_entry_done = 1;
    return;
#else
#if LIFT_FAULT == 1
    mark("LIFT_FAULT_TEST runtime thread: writing to address 0 now");
    *(volatile int *)0 = 1;
    mark("LIFT_FAULT_TEST NOT REACHED");
    g_entry_done = 1;
    return;
#endif
    {
        mark("LIFT_REGS_BEGIN");
        char m[240];
        uint64_t sp_now; __asm__ volatile("mov %0, sp" : "=r"(sp_now));
        snprintf(m, sizeof m, "LIFT_REGS x28(base)=%p x26(guest sp off)=0x%llx x27(FS off)=0x%llx rdi=0x%llx rsi=0x%llx host_sp=0x%llx tpidr_el0=%p fn=%p",
                 (void *)guest, (unsigned long long)LIFT_STACK_OFF, (unsigned long long)LIFT_TLS_OFF,
                 (unsigned long long)LIFT_ARGS_OFF, (unsigned long long)(LIFT_ARGS_OFF + 0x40), (unsigned long long)sp_now,
                 armGetTls(), (void *)&_fn_0x80);
        mark(m);
        mark("LIFT_REGS_END");
    }
    mark("LIFT_TRACE_JUMP_BEGIN");
    lift_trace("JUMP", "_fn_0x80", (uint64_t)(uintptr_t)&_fn_0x80, (uint64_t)(uintptr_t)guest);
    mark("LIFT_TRACE_JUMP_END");
    mark("LIFT_JUMP_FN80 (call_guest_prologue)");
    { extern int me1_native_main_start(void);
      if(me1_native_main_start()){mark("LIFT_NATIVE_MAIN_FAILED");g_entry_done=1;return;} }
    mark("LIFT_CALL_PROLOGUE_BEGIN");
    pf_switch_principal();
    pf_event(PF_ROOT,0,0);
    lift_terminal_record("guest_main_enter",NULL,0);
#if defined(LIFT_SAFE_PARTIAL_MODE) && LIFT_SAFE_PARTIAL_MODE
    if(!lift_partial_enter())lift_partial_park();
#endif
    g_entry_rax = call_guest_prologue((void *)&_fn_0x80, (uint64_t)(uintptr_t)guest, LIFT_STACK_OFF, LIFT_TLS_OFF,
                                      LIFT_ARGS_OFF, LIFT_ARGS_OFF + 0x40);
    lift_partial_leave();
    pf_event(PF_END,0,0);
    lift_terminal_values("guest_main_return",g_entry_rax,(uintptr_t)__builtin_return_address(0),0,0);
    g_entry_done = 1;
#endif
}

#ifdef LIFT_CEILING_SINK
#include <fcntl.h>
#include <errno.h>
#include "lift_ceiling.h"
#include "lift_render_job.h"
static void ceiling_noop_sink(const LiftRenderJob *job, void *user) {
    (void)job; (void)user;
    lift_ceiling_record(armTicksToNs(armGetSystemTick()));
}
#endif

static int stop_here(int n) {
    if (LIFT_STOP != n) return 0;
#if !defined(LIFT_SAFE_PARTIAL_MODE) || !LIFT_SAFE_PARTIAL_MODE
    markf("LIFT_STOP_%ld clean exit (build s%ld)", n, n);
#endif
#if defined(LIFT_SAFE_PARTIAL_MODE) && LIFT_SAFE_PARTIAL_MODE
    (void)lift_partial_service();lift_partial_park();
#endif
    lift_rumble_shutdown();
    lift_sampler_stop();
#ifdef LIFT_VIDEOCORE
    { extern void lift_vc_bridge_stop(void); lift_vc_bridge_stop(); }
#endif
    { extern void lift_profile_final(void); lift_profile_final(); }
    lift_terminal_record("main_return",NULL,0);
    lift_terminal_stop_heartbeat();
    { extern void lift_session_end(void); if(!lift_capture_exit_active())lift_session_end(); }
    lift_trace_tail_flush();
    mark("LIFT_EXIT");
    lift_trace_tail_flush();
    lift_log_flush();
    return 1;
}

/* Run once while the render bridge is still alive. The normal epilogue below
 * remains idempotent; none of these closers reopens a failed SD destination. */
static unsigned capture_finalized;
void lift_capture_exit_finalize(void) {
    if(lift_capture_exit_active()&&!lift_capture_exit_closed())return;
    if(__atomic_exchange_n(&capture_finalized,1,__ATOMIC_ACQ_REL))return;
    lift_sampler_stop();
    { extern void lift_profile_final(void); lift_profile_final(); }
    { extern void lift_session_end(void); lift_session_end(); }
    lift_log_flush();
    { extern void lift_overlay_shutdown(void) __attribute__((weak)); if(lift_overlay_shutdown)lift_overlay_shutdown(); }
    { extern void lift_log_close(void) __attribute__((weak)); if(lift_log_close)lift_log_close(); }
    { extern void lift_session_close_files(void) __attribute__((weak)); if(lift_session_close_files)lift_session_close_files(); }
}

/* Automatic exit watchdog if submits and presentation_sequence stop advancing
 * for >= 60 s with presentation_completed == 0 after boot/warm-up begins. */
static void stall_watchdog_poll(uint64_t now_ms) {
    extern void t8_phase0_counters(uint64_t *, size_t) __attribute__((weak));
    extern int lift_vc_presentation_snapshot(LiftVcPresentationSnapshot *) __attribute__((weak));
    extern void lift_videoout_watchdog_snapshot(uint64_t out[8]) __attribute__((weak));
    if (!t8_phase0_counters || !lift_vc_presentation_snapshot) return;

    static int poll_init, armed;
    static uint64_t last_poll_ms, last_progress_ms, last_submits, last_seq;
    if (poll_init && now_ms >= last_poll_ms && now_ms - last_poll_ms < 250ull) return;
    poll_init = 1;
    last_poll_ms = now_ms;

    uint64_t counts[11] = {0};
    t8_phase0_counters(counts, 11);
    uint64_t submits = counts[0];

    LiftVcPresentationSnapshot ps = {0};
    ps.size = sizeof ps;
    ps.version = 1;
    (void)lift_vc_presentation_snapshot(&ps);
    uint64_t seq = ps.last_sequence;
    uint64_t completed = ps.completed;

    uint64_t vo_snap[8] = {0};
    if (lift_videoout_watchdog_snapshot) lift_videoout_watchdog_snapshot(vo_snap);

    if (!armed) {
        /* Arm only once rendering or flip admission begins, so cold shader
         * compilation at startup cannot trigger a premature exit. */
        if (submits > 0 || seq > 0 || vo_snap[0] > 0) {
            armed = 1;
            last_submits = submits;
            last_seq = seq;
            last_progress_ms = now_ms;
        }
        return;
    }
    if (completed != 0 || submits != last_submits || seq != last_seq) {
        last_submits = submits;
        last_seq = seq;
        last_progress_ms = now_ms;
        return;
    }
    if (now_ms < last_progress_ms || now_ms - last_progress_ms < 60000ull) return;

    uint64_t elapsed_ms = now_ms - last_progress_ms;
    lift_terminal_values("stall_watchdog_vo1", vo_snap[0], vo_snap[1], vo_snap[2], vo_snap[3]);
    lift_terminal_values("stall_watchdog_vo2", vo_snap[4], vo_snap[5], vo_snap[6], vo_snap[7]);
    lift_terminal_values("stall_watchdog_vc", seq, submits, completed, elapsed_ms);
    mark("LIFT_STALL_WATCHDOG_EXIT");
    lift_trace_tail_flush();
    if (lift_capture_exit_active() && !lift_capture_exit_closed()) {
        lift_off_bench_finish(now_ms);
        lift_capture_sequence_abort(now_ms, "stall_watchdog");
    }
    lift_terminal_stop_heartbeat();
    lift_capture_exit_finalize();
    lift_log_flush();
    fflush(NULL);
    _exit(0);
}

int main(void) {
    lift_session_boot_trace("main.enter",0,0,NULL);
    lift_log_open_sd("sdmc:/" LIFT_STR(LIFT_NAME) ".log");
    { char terminal_path[512];
      if(lift_session_path(terminal_path,sizeof terminal_path,"terminal.log") && lift_terminal_init(terminal_path,lift_session_build(),lift_session_run())) (void)lift_terminal_start_heartbeat();
      else (void)lift_session_failure("terminal","open_failed",-1,0,-1,0); } /* reserve identity before any file mark */
    lift_session_boot_trace("main.session.ready",1,0,lift_session_directory());
    pf_switch_init();
    lift_early_mark("LIFT_MAIN");                         /* first line of main, straight to the SD */
    lift_log_early("LIFT_MAIN");
    lift_trace_open();
    /* Session/log already reserved before LIFT_MAIN. */
    mark("LIFT_BUILD " LIFT_BUILD_HASH " " LIFT_TRACE_MODE " time_yield");
    int nx = lift_log_attach_nxlink();
    mark(nx ? "LIFT_NXLINK_OK (stdio -> PC, TCP 28771)" : "LIFT_NXLINK_FAIL (SD log only)");
    mark("LIFT_NO_CONSOLEINIT");
    lift_fios_selfcheck();                                 /* directory rejection, see lift_fs_guard.c */
    PadState pad;
    mark("LIFT_PAD_BEGIN");
    padConfigureInput(8, HidNpadStyleSet_NpadStandard);
    padInitializeAny(&pad);
    mark("LIFT_PAD_OK");
    me1_io_set_pad_sampler(nro_pad_sampler);
    mark("LIFT_PAD_SAMPLER");
#ifdef LIFT_SHEPARD_TRACE
    mark("SHEPARD_TRACE active");
#endif
#ifdef LIFT_VIDEOCORE
    { extern void lift_profile_integration_register(void); lift_profile_integration_register(); }
#endif
#ifdef LIFT_T73_SIX_CORE
    { extern void lift_2c0_bind(const char *,int); lift_2c0_bind("input",0); }
#endif
    int sr = lift_sampler_start();
    markf("LIFT_SAMPLER rc=%ld", sr, 0);

    /* ---- step 1: guest arena */
    mark("LIFT_ARENA_BEGIN");
    int arc = lift_arena_map();
    {
        char m[160];
        snprintf(m, sizeof m, "LIFT_ARENA %s rc=%d base=%p size=0x%llx", arc ? "FAIL" : "OK", arc, (void *)guest,
                 (unsigned long long)LIFT_GUEST_SIZE);
        mark(m);
    }
    if (arc) goto idle;
    /* Arena must be all zero (QEMU hands the guest zeroed RAM and the crt relies on it).  Done in 256 MiB steps with
     * a mark and a timestamp each, so a fault here (page not backed) is localised; also proves every page is mapped. */
    {
        const uint64_t t0 = armGetSystemTick();
        for (uint64_t off = 0; off < LIFT_GUEST_SIZE; off += 0x10000000ull) {
            uint64_t len = LIFT_GUEST_SIZE - off < 0x10000000ull ? LIFT_GUEST_SIZE - off : 0x10000000ull;
            memset(guest + off, 0, len);
            char m[120];
            snprintf(m, sizeof m, "LIFT_ARENA_ZERO off=0x%llx len=0x%llx t=%llu ms", (unsigned long long)off,
                     (unsigned long long)len, (unsigned long long)armTicksToNs(armGetSystemTick() - t0) / 1000000ull);
            mark(m);
        }
    }
    if (stop_here(1)) return 0;

    /* ---- step 2: guest image */
    mark("LIFT_IMAGE_BEGIN");
    long n = lift_arena_load_image("sdmc:/me1/guest_image.bin");
    markf("LIFT_IMAGE bytes=%ld", n, 0);                   /* bytes<0 = -errno */
    mark(n > 0 ? "LIFT_IMAGE OK" : "LIFT_IMAGE FAIL");
    if (n <= 0) goto idle;
    if (stop_here(2)) return 0;

    /* ---- step 3: init state + import patching */
    mark("LIFT_INIT_STATE_BEGIN");
    lift_arena_init_state();
    mark("LIFT_INIT_STATE_END");
    mark("LIFT_PATCH_IMPORTS_BEGIN");
    markf("LIFT_PATCH_IMPORTS rc=%ld", lift_patch_imports(), 0);
    if (stop_here(3)) return 0;
#ifdef LIFT_GFX
    /* GFX variant: every VideoOut flip becomes a render job replayed and shown by renderer/replay (opt-in, GFX=1) */
#ifdef LIFT_CEILING_SINK
    lift_render_set_guest(guest, LIFT_GUEST_SIZE);
    lift_render_set_sink(ceiling_noop_sink, NULL);
    mark("LIFT_CEILING_NOOP_SINK_ON");
#else
    lift_gfx_install(guest, LIFT_GUEST_SIZE, LIFT_GFX_PRESENT_FRAMES);
    mark("LIFT_GFX_SINK_ON");
#endif
#endif

#if LIFT_FAULT == 2
    mark("LIFT_FAULT_TEST main thread: writing to address 0 now");
    *(volatile int *)0 = 1;
    mark("LIFT_FAULT_TEST NOT REACHED");
#endif
    lift_overlay_runtime_init();
    { extern void lift_perf_boost_start(void); lift_perf_boost_start(); }
    /* ---- step 4: runtime thread (32 MiB host stack), and in the full build the jump to the guest */
    {
#if defined(LIFT_SAFE_PARTIAL_MODE) && LIFT_SAFE_PARTIAL_MODE
        if(!lift_partial_start_linked())lift_partial_park();
#endif
        static Thread t;
        mark("LIFT_THREAD_CREATE_BEGIN");
        Result tr = threadCreate(&t, runtime_thread, NULL, NULL, RUNTIME_STACK, 0x2E, -2);
        markf("LIFT_THREAD_CREATE rc=0x%lx", (long)tr, 0);
        if (R_SUCCEEDED(tr)) {
            tr = threadStart(&t);
            markf("LIFT_THREAD_START rc=0x%lx", (long)tr, 0);
        }
        if (LIFT_STOP == 4) {
            for (int i = 0; i < 100 && !g_entry_done; i++) svcSleepThread(50000000ll);
            markf("LIFT_THREAD_RAN=%ld done=%ld", g_thread_ran, g_entry_done);
            if (R_SUCCEEDED(tr)) { threadWaitForExit(&t); threadClose(&t); }
            mark("LIFT_THREAD_JOINED");
            if (stop_here(4)) return 0;
        }
    }

idle:
    mark("LIFT_READY (press + and - to exit)");
    mark("LIFT_IDLE_LOOP_BEGIN");
    int reported = 0;
#ifdef LIFT_SHEPARD_TRACE
    uint64_t last_hid = 0;
#endif
#ifdef LIFT_GFX
    int diag_chord = 0;
#endif
    while (appletMainLoop()) {
        padUpdate(&pad);
        /* Select only an active source; never use PadState's aggregate style
         * when initializing actuators for a particular controller. */
        HidNpadIdType rumble_id = padIsHandheld(&pad) ? HidNpadIdType_Handheld : HidNpadIdType_No1;
        bool rumble_connected = padIsConnected(&pad) && padIsNpadActive(&pad, rumble_id);
        lift_rumble_tick(rumble_id, rumble_connected ? hidGetNpadStyleSet(rumble_id) : 0,
                         rumble_connected);
        uint64_t hid = padGetButtons(&pad);
        {
            const uint64_t masks[] = {HidNpadButton_ZL,HidNpadButton_ZR,HidNpadButton_Minus,HidNpadButton_Up,HidNpadButton_Down,HidNpadButton_Left,HidNpadButton_Right,HidNpadButton_A,HidNpadButton_B};
            uint32_t bits=0; for(unsigned i=0;i<9;i++) if(hid&masks[i]) bits|=1u<<i;
            /* Input witness for the loading request, not proof of guest readiness. */
            if(padGetButtonsDown(&pad)&HidNpadButton_A) {
                extern unsigned lift_overlay_is_open(void);
                if(!lift_overlay_is_open())lift_capture_observe_phase(1,armTicksToNs(armGetSystemTick()));
            }
            (void)lift_overlay_runtime_input(bits,armTicksToNs(armGetSystemTick()));
            extern void lift_perf_overlay_tick(void); extern void lift_overlay_sample_system(void);
            lift_perf_overlay_tick(); lift_overlay_sample_system();
        }
        { extern void lift_off_bench_poll(uint64_t) __attribute__((weak)); if(lift_off_bench_poll)lift_off_bench_poll(armTicksToNs(armGetSystemTick())/1000000ull); }
        stall_watchdog_poll(armTicksToNs(armGetSystemTick())/1000000ull);
        /* Joint capture opts in only after admission. The HUD must confirm an
         * actual final-result draw; all registered streams must be closed. */
        { extern int lift_capture_exit_poll(uint64_t) __attribute__((weak));
          if (lift_capture_exit_poll && lift_capture_exit_poll(armTicksToNs(armGetSystemTick())/1000000ull)) break;
        }
        if (lift_exit_chord_update(hid, padGetButtonsDown(&pad),
                                   HidNpadButton_Plus, HidNpadButton_Minus,
                                   padIsConnected(&pad))) {
            if(lift_capture_exit_active()&&!lift_capture_exit_closed()){
                uint64_t now=armTicksToNs(armGetSystemTick())/1000000ull;
                lift_off_bench_finish(now);lift_capture_sequence_abort(now,"premature_user_exit");
            } else break;
        }
        {
            HidAnalogStickState l = padGetStickPos(&pad, 0), r = padGetStickPos(&pad, 1);
            lift_overlay_runtime_filter_pad(&hid,&l.x,&l.y,&r.x,&r.y);
            g_hid_lx = l.x; g_hid_ly = l.y; g_hid_rx = r.x; g_hid_ry = r.y;
#ifdef LIFT_GFX
            const uint64_t diag_buttons = HidNpadButton_StickL | HidNpadButton_StickR;
            if (!me1_ime_active() && (hid & diag_buttons) == diag_buttons && !diag_chord) {
                diag_chord = 1;
                lift_diag_toggle();
            }
            if (diag_chord) {
                if (!(hid & diag_buttons)) diag_chord = 0;
                hid &= ~diag_buttons;
            }
#endif
#ifdef LIFT_SHEPARD_TRACE
            if (hid != last_hid) {
                struct timespec ts;
                clock_gettime(CLOCK_MONOTONIC, &ts); /* same clock as OrbisPadData's timestamp */
                g_hid_buttons = hid;
                LIFT_DIAG_PRINTF("SHEPARD_HID us=%llu from=0x%llx to=0x%llx\n",
                       (unsigned long long)ts.tv_sec * 1000000ull + (unsigned long long)ts.tv_nsec / 1000u,
                       (unsigned long long)last_hid, (unsigned long long)hid);
                last_hid = hid;
            } else
#endif
            g_hid_buttons = hid;
        }
        if (g_entry_done && !reported) {
            reported = 1;
            mark("LIFT_ENTRY_DONE_MARK_BEGIN");
            char m[200];
            unsigned hle = __atomic_load_n(&lift_hle_calls, __ATOMIC_RELAXED);
            unsigned switches = __atomic_load_n(&lift_thread_switches, __ATOMIC_RELAXED);
            const char *last_shim = __atomic_load_n(&lift_last_shim, __ATOMIC_RELAXED);
            snprintf(m, sizeof m, "LIFT_ENTRY_DONE rax=0x%llx thread_hle=%u switches=%u thread_last_shim=%s",
                     (unsigned long long)g_entry_rax, hle, switches, last_shim ? last_shim : "-");
            mark(m);
            mark("LIFT_ENTRY_DONE_MARK_END");
        }
        (void)lift_partial_service();
#if defined(LIFT_SAFE_PARTIAL_MODE) && LIFT_SAFE_PARTIAL_MODE
        if(lift_partial_stopped()){for(;;){(void)lift_partial_service();svcSleepThread(8000000ll);}}
#endif
        svcSleepThread(8000000ll);
    }
#if defined(LIFT_SAFE_PARTIAL_MODE) && LIFT_SAFE_PARTIAL_MODE
    (void)lift_partial_service();lift_partial_park();
#endif
    lift_rumble_shutdown();
#ifdef LIFT_CEILING_SINK
    {
        char result[256]; size_t n=lift_ceiling_format(result,sizeof result);
        for(unsigned run=0;run<10000;run++) {
            char path[80]; snprintf(path,sizeof path,"sdmc:/e2-t4-cpu-ceiling-%04u.txt",run);
            int fd=open(path,O_WRONLY|O_CREAT|O_EXCL,0666);
            if(fd>=0) { FILE *f=fdopen(fd,"w"); if(f) { if(n) fwrite(result,1,n,f); fflush(f); fclose(f); } else close(fd); break; }
            if(errno!=EEXIST) break;
        }
    }
#endif
#ifdef LIFT_GFX
    lift_incident_dump();
    lift_perf_dump();
#endif
    mark("LIFT_EXIT");
    mark("LIFT_TRACE_TAIL_BEGIN");
    lift_trace_tail_flush();
    mark("LIFT_TRACE_TAIL_END");
    if(lift_capture_exit_active()&&!lift_capture_exit_closed()){
        uint64_t begin=armTicksToNs(armGetSystemTick())/1000000ull;
        lift_off_bench_finish(begin);lift_capture_sequence_abort(begin,"premature_applet_exit");
        /* Bounded wait: never publish RUN_END while a registered writer lives. */
        while(!lift_capture_exit_closed()){
            uint64_t now=armTicksToNs(armGetSystemTick())/1000000ull;
            lift_capture_sequence_poll(now);
            if(now<begin||now-begin>=10000)break;
            svcSleepThread(8000000ll);
        }
    }
    lift_capture_exit_finalize();
#ifdef LIFT_VIDEOCORE
    if(!lift_capture_exit_active()||lift_capture_exit_closed()) { extern void lift_vc_bridge_stop(void); lift_vc_bridge_stop(); }
#endif
    return 0;
}
