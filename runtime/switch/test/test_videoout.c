/* Host test for runtime/switch/source/lift_videoout.c (no console, no corpus).
 *   gcc -O1 -Wall -Wextra -DLIFT_VIDEOOUT_TEST test_videoout.c ../source/lift_videoout.c -o t && ./t
 * Exercises Open -> RegisterBuffers -> GetBufferLabelAddress -> InsertWaitFlipDone -> SubmitFlip
 * checks that SubmitFlip sets each label and releases the previous label one flip later,
 * that WaitVblank returns, and that nothing blocks (alarm(10) fails the test on a hang). */
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

uint8_t *guest;
uint64_t lift_videoout_test_tsc(void) { return 0xabc; }
static uint64_t heap = 0x100000;
static unsigned gnm_calls, flip_signals, yields;
static uint64_t render_labels;
static int render_label_bad;
void lift_render_flip(int32_t index, int64_t arg) {
    (void)arg;
    if (index >= 0 && render_labels) {
        uint64_t v; memcpy(&v, guest + render_labels + 8u * (unsigned)index, sizeof v);
        if (v != 1) render_label_bad = 1;
    }
}
#ifdef LIFT_VIDEOCORE
extern int lift_vc_active;
#endif

uint64_t hle_dispatch(const char *name, const uint64_t *a) {
    if (strcmp(name, "malloc") == 0) { uint64_t p = heap; heap += (a[5] + 15) & ~15ull; return p; }
    return 0;
}
int me1_gnm_dispatch(const char *name, const uint64_t *a, uint64_t *ret) { (void)name; (void)a; gnm_calls++; *ret = 0; return 1; }
void lift_equeue_trigger_flip(int32_t handle, uint64_t arg) { (void)handle; (void)arg; flip_signals++; }
void me1_yield(void) { yields++; }
int lift_videoout_dispatch(const char *name, const uint64_t *a, uint64_t *ret);

static int fails, checks;
#define CHECK(c, msg) do { checks++; if (!(c)) { fails++; printf("FAIL %s (line %d)\n", msg, __LINE__); } } while (0)

static uint64_t call(const char *name, uint64_t rdi, uint64_t rsi, uint64_t rdx, uint64_t rcx, uint64_t r8) {
    uint64_t a[38] = {0}, r = 0xdead;
    a[5] = rdi; a[4] = rsi; a[3] = rdx; a[2] = rcx; a[10] = r8;
    if (!lift_videoout_dispatch(name, a, &r)) { printf("NOT HANDLED %s\n", name); fails++; }
    return r;
}
static uint64_t g64(uint64_t p) { uint64_t v; memcpy(&v, guest + p, 8); return v; }
static uint32_t g32(uint64_t p) { uint32_t v; memcpy(&v, guest + p, 4); return v; }
static void s64(uint64_t p, uint64_t v) { memcpy(guest + p, &v, 8); }
static void s32(uint64_t p, uint32_t v) { memcpy(guest + p, &v, 4); }
static void on_alarm(int s) { (void)s; printf("FAIL hang (alarm)\n"); _exit(2); }

int main(void) {
    signal(SIGALRM, on_alarm);
    alarm(10);
    guest = calloc(1, 64u << 20);
    const uint64_t ATTR = 0x1000, ADDRS = 0x2000, CMD = 0x3000, STATUS = 0x4000, OUT = 0x5000;
    const uint64_t FB0 = 0xb520000, FB1 = 0xb520000 + 1920ull * 1080ull * 4ull;

    CHECK(call("sceVideoOutSubmitFlip", 1, 0, 1, 0, 0) == 0x8029000Bu, "flip before Open: invalid handle");
    CHECK(call("sceVideoOutOpen", 0xff, 1, 0, 0, 0) == 0x80290001u, "Open on a non-main bus rejected");
    uint64_t h = call("sceVideoOutOpen", 0xff, 0, 0, 0, 0);
    CHECK(h == 1, "Open returns handle 1");
    CHECK(call("sceVideoOutOpen", 0xff, 0, 0, 0, 0) == 0x80290009u, "second Open busy");

    CHECK(call("sceVideoOutGetResolutionStatus", h, STATUS, 0, 0, 0) == 0, "GetResolutionStatus ok");
    #if defined(LIFT_VIDEOOUT_REQUEST_720P) && LIFT_VIDEOOUT_REQUEST_720P
    CHECK(g32(STATUS) == 1280 && g32(STATUS + 4) == 720, "720p request");
#else
    CHECK(g32(STATUS) == 1920 && g32(STATUS + 4) == 1080, "default 1080p");
#endif
    CHECK(g32(STATUS+8)==g32(STATUS) && g32(STATUS+12)==g32(STATUS+4), "full/pane coherent");
    CHECK(g64(STATUS+16)==3, "refresh unchanged");
    CHECK(call("sceVideoOutGetResolutionStatus", 99, STATUS, 0, 0, 0)==0x8029000Bu, "resolution invalid handle");
    CHECK(call("sceVideoOutGetResolutionStatus", h, (64u<<20)-43, 0, 0, 0)==0x80290002u, "resolution short address");
    CHECK(call("sceVideoOutConfigureOutputMode_", h, 0, 0x6000, 0, 0) == 0, "ConfigureOutputMode_");
    CHECK(call("sceVideoOutModeSetAny_", 0x6000, 0x30, 0, 0, 0) == 0 && g32(0x6000) == 0x30 &&
          guest[0x6004] == 0xff, "ModeSetAny_ fills 0xff and size");

    /* attribute as sceVideoOutSetBufferAttribute leaves it: A8R8G8B8 sRGB, tiled, 1920x1080 */
    s32(ATTR + 0, 0x80000000u); s32(ATTR + 4, 0); s32(ATTR + 8, 0); s32(ATTR + 12, 1920);
    s32(ATTR + 16, 1080); s32(ATTR + 20, 1920);
    s64(ADDRS, FB0); s64(ADDRS + 8, FB1);
    CHECK(call("sceVideoOutRegisterBuffers", h, 0, ADDRS, 2, ATTR) == 0, "RegisterBuffers -> group 0");
    CHECK(gnm_calls == 1, "RegisterBuffers forwarded to the gnm observer");
#ifdef LIFT_VIDEOCORE
    extern unsigned vc_register_calls;
    CHECK(vc_register_calls==1, "backend registration attempted even on error");
    s32(ATTR+12,1280); s32(ATTR+16,720);
    CHECK(call("sceVideoOutSubmitChangeBufferAttribute",h,0,ATTR,0,0)==0, "change attribute");
    CHECK(vc_register_calls==3, "changed attributes forwarded to both slots");
#endif
    CHECK(call("sceVideoOutRegisterBuffers", h, 1, ADDRS, 1, ATTR) == 0x80290010u, "slot occupied");

    CHECK(call("sceVideoOutGetBufferLabelAddress", h, OUT, 0, 0, 0) == 16, "GetBufferLabelAddress = 16");
    uint64_t labels = g64(OUT);
    render_labels = labels;
    CHECK(labels >= 0x100000 && labels < 0x200000, "labels in guest heap");
    CHECK(g64(labels) == 0 && g64(labels + 8) == 0, "labels cleared by RegisterBuffers");

    CHECK(call("sceGnmInsertWaitFlipDone", CMD, 7, h, 1, 0) == 0, "InsertWaitFlipDone ok");
    CHECK(g32(CMD) == 0xC0053C00u && g32(CMD + 4) == 0x13u, "WAIT_REG_MEM header, mem ==");
    CHECK(((uint64_t)g32(CMD + 12) << 32 | g32(CMD + 8)) == labels + 8, "polls labels[1]");
    CHECK(g32(CMD + 16) == 0 && g32(CMD + 20) == 0xffffffffu && g32(CMD + 24) == 10, "waits for 0, full mask, poll 10");
    CHECK(call("sceGnmInsertWaitFlipDone", CMD, 6, h, 1, 0) == (uint64_t)-1, "bad size -> -1");
    CHECK(call("sceGnmInsertWaitFlipDone", CMD, 7, h + 1, 1, 0) == (uint64_t)-1, "bad handle cannot fall back to fake label");

    /* Each submit locks its own label and completes the previous flip. */
    CHECK(call("sceVideoOutSubmitFlip", h, 0, 1, 111, 0) == 0, "SubmitFlip buf 0");
    #ifdef LIFT_VIDEOCORE
    CHECK(g64(labels) == 0, "synchronous videocore completes label after present");
#else
    CHECK(g64(labels) == 1, "label of the buffer on screen stays locked");
#endif
    CHECK(call("sceVideoOutIsFlipPending", h, 0, 0, 0, 0) == 0, "no pending flip (synchronous)");
    CHECK(call("sceVideoOutGetFlipStatus", h, STATUS, 0, 0, 0) == 0, "GetFlipStatus ok");
    CHECK(g64(STATUS) == 1 && (int64_t)g64(STATUS + 24) == 111 && (int32_t)g32(STATUS + 56) == 0,
          "flip count 1, arg 111, current 0");
    /* frame 2 shows buffer 1: the previous lock (buffer 0) must be released */
    CHECK(call("sceVideoOutSubmitFlip", h, 1, 1, 222, 0) == 0, "SubmitFlip buf 1");
    CHECK(g64(labels) == 0, "labels[0] released one flip later");
    #ifdef LIFT_VIDEOCORE
    CHECK(g64(labels + 8) == 0, "videocore releases label 1 immediately");
#else
    CHECK(g64(labels + 8) == 1, "labels[1] locked while on screen");
#endif
    /* Evaluate the generated WAIT_REG_MEM against guest memory before and after completion. */
    uint64_t wait_addr = ((uint64_t)g32(CMD + 12) << 32) | g32(CMD + 8);
    #ifdef LIFT_VIDEOCORE
    CHECK((g32(wait_addr) & g32(CMD + 20)) == (g32(CMD + 16) & g32(CMD + 20)), "videocore wait condition already satisfied");
#else
    CHECK((g32(wait_addr) & g32(CMD + 20)) != (g32(CMD + 16) & g32(CMD + 20)), "wait condition is pending while buffer 1 is displayed");
#endif
    CHECK(call("sceVideoOutSubmitEopFlip", h, 0, 1, 333, 0) == 0, "SubmitEopFlip buf 0");
    unsigned polls = 0;
    while ((g32(wait_addr) & g32(CMD + 20)) != (g32(CMD + 16) & g32(CMD + 20)) && polls < 1000) polls++;
    CHECK(polls == 0, "WaitFlipDone(1) condition true after the next flip");
    CHECK(!render_label_bad, "label remains locked throughout render sink");
    CHECK(flip_signals == 3 && gnm_calls == 3, "every flip triggers flip events; SubmitFlip forwards to gnm");
#ifdef LIFT_VIDEOCORE
    lift_vc_active = 0;
    CHECK(call("sceVideoOutSubmitFlip", h, 1, 1, 444, 0) == 0 && g64(labels + 8) == 1, "inactive backend keeps current label locked");
    CHECK(call("sceVideoOutSubmitFlip", h, 0, 1, 555, 0) == 0 && g64(labels + 8) == 0 && g64(labels) == 1, "inactive backend clears previous label on next flip");
    lift_vc_active = 1;
#endif
    CHECK(call("sceVideoOutGetFlipStatus", h, STATUS, 0, 0, 0) == 0 && g64(STATUS) ==
#ifdef LIFT_VIDEOCORE
          5 &&
#else
          3 &&
#endif
          (int32_t)g32(STATUS + 56) == 0, "flip count 3, current 0");
    CHECK(call("sceVideoOutSubmitFlip", h, 5, 1, 0, 0) == 0x8029000Au, "unregistered slot rejected");
    CHECK(call("sceVideoOutSubmitFlip", h, -1, 1, 0, 0) == 0, "blank flip (index -1)");

    /* vblank: WaitVblank returns at the next 59.94 Hz boundary */
    struct timespec t0, t1;
    clock_gettime(CLOCK_MONOTONIC, &t0);
    CHECK(call("sceVideoOutGetVblankStatus", h, STATUS, 0, 0, 0) == 0, "GetVblankStatus ok");
    uint64_t v0 = g64(STATUS);
    CHECK(call("sceVideoOutWaitVblank", h, 0, 0, 0, 0) == 0, "WaitVblank ok");
    CHECK(call("sceVideoOutGetVblankStatus", h, STATUS, 0, 0, 0) == 0 && g64(STATUS) > v0, "vblank count advanced");
    clock_gettime(CLOCK_MONOTONIC, &t1);
    double ms = (t1.tv_sec - t0.tv_sec) * 1e3 + (t1.tv_nsec - t0.tv_nsec) / 1e6;
    CHECK(ms < 40.0, "WaitVblank <= ~1 vblank");

    CHECK(call("sceVideoOutUnregisterBuffers", h, 0, 0, 0, 0) == 0, "UnregisterBuffers group 0");
    CHECK(call("sceVideoOutSubmitFlip", h, 0, 1, 0, 0) == 0x8029000Au, "flip after unregister rejected");
    CHECK(call("sceVideoOutClose", h, 0, 0, 0, 0) == 0, "Close");
    CHECK(call("sceVideoOutGetFlipStatus", h, STATUS, 0, 0, 0) == 0x8029000Bu, "closed handle invalid");
    CHECK(call("sceVideoOutOpen", 0xff, 0, 0, 0, 0) == 1, "reopen after Close");
    CHECK(call("sceVideoOutGetBufferLabelAddress", 1, OUT, 0, 0, 0) == 16 && g64(OUT) == labels, "labels reused");
    { uint64_t a[38] = {0}, r; CHECK(!lift_videoout_dispatch("sceVideoOutSetBufferAttribute", a, &r) &&
                                    !lift_videoout_dispatch("sceVideoOutAddFlipEvent", a, &r) &&
                                    !lift_videoout_dispatch("malloc", a, &r), "other names not taken"); }

    printf("videoout: %d/%d checks passed, WaitVblank %.1f ms, yields %u\n", checks - fails, checks, ms, yields);
    printf(fails ? "FAILED\n" : "PASSED\n");
    return fails ? 1 : 0;
}
