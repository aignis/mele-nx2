/* Host test for runtime/switch/source/lift_equeue.c together with lift_videoout.c (flip and
 * vblank sources).  No console, no corpus.
 *   aarch64-linux-gnu-gcc -static -O1 -Wall -Wextra -DLIFT_VIDEOOUT_TEST test_equeue.c \
 *       ../source/lift_equeue.c ../source/lift_videoout.c -o t && qemu-aarch64-static ./t
 * Covers: create/delete/errors, poll and timed waits, the deadlock guard of an infinite wait,
 * level vs edge user events, several events per wait (order and `num`), a blocking wait
 * released by another (simulated) fiber, flip events with count/data/sign extension on two
 * queues, vblank events from the 59.94 Hz clock, DeleteFlipEvent.  alarm(10) fails on a hang. */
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
static unsigned yields, hook_at;
static int runnable_other;
static uint64_t hook_eq;

int lift_videoout_dispatch(const char *name, const uint64_t *a, uint64_t *ret);
int lift_equeue_dispatch(const char *name, const uint64_t *a, uint64_t *ret);
extern unsigned lift_equeue_deadlocks;

uint64_t hle_dispatch(const char *name, const uint64_t *a) {
    if (strcmp(name, "malloc") == 0) { uint64_t p = heap; heap += (a[5] + 15) & ~15ull; return p; }
    return 0;
}
int me1_gnm_dispatch(const char *name, const uint64_t *a, uint64_t *ret) { (void)name; (void)a; *ret = 0; return 1; }
int me1_has_runnable_other(void) { return runnable_other; }
/* Another fiber: on the hook_at-th yield it triggers user event 42 on hook_eq. */
void me1_yield(void) {
    if (++yields == hook_at) {
        uint64_t a[38] = {0}, r;
        a[5] = hook_eq; a[4] = 42; a[3] = 0x4242;
        lift_equeue_dispatch("sceKernelTriggerUserEvent", a, &r);
    }
}

static int fails, checks;
#define CHECK(c, msg) do { checks++; if (!(c)) { fails++; printf("FAIL %s (line %d)\n", msg, __LINE__); } } while (0)

static uint64_t call(const char *name, uint64_t rdi, uint64_t rsi, uint64_t rdx, uint64_t rcx, uint64_t r8) {
    uint64_t a[38] = {0}, r = 0xdead;
    a[5] = rdi; a[4] = rsi; a[3] = rdx; a[2] = rcx; a[10] = r8;
    if (!lift_videoout_dispatch(name, a, &r) && !lift_equeue_dispatch(name, a, &r)) { printf("NOT HANDLED %s\n", name); fails++; }
    return r;
}
static uint64_t g64(uint64_t p) { uint64_t v; memcpy(&v, guest + p, 8); return v; }
static uint32_t g32(uint64_t p) { uint32_t v; memcpy(&v, guest + p, 4); return v; }
static int16_t gfilter(uint64_t p) { int16_t v; memcpy(&v, guest + p + 8, 2); return v; }
static void s64(uint64_t p, uint64_t v) { memcpy(guest + p, &v, 8); }
static void s32(uint64_t p, uint32_t v) { memcpy(guest + p, &v, 4); }
static void sstr(uint64_t p, const char *s) { memcpy(guest + p, s, strlen(s) + 1); }
static double ms_since(const struct timespec *t0) {
    struct timespec t1; clock_gettime(CLOCK_MONOTONIC, &t1);
    return (t1.tv_sec - t0->tv_sec) * 1e3 + (t1.tv_nsec - t0->tv_nsec) / 1e6;
}
static void on_alarm(int s) { (void)s; printf("FAIL hang (alarm)\n"); _exit(2); }

#define EBADF 0x80020009u
#define ENOENT 0x80020002u
#define EINVAL 0x80020016u
#define EFAULT 0x8002000Eu
#define ETIMEDOUT 0x8002003Cu

int main(void) {
    signal(SIGALRM, on_alarm);
    alarm(10);
    guest = calloc(1, 64u << 20);
    const uint64_t EQP = 0x1000, NAME = 0x1100, EV = 0x2000, OUT = 0x3000, TMO = 0x3010, DATA = 0x3020;
    const uint64_t ATTR = 0x4000, ADDRS = 0x4100;

    /* create / errors */
    sstr(NAME, "flipQueue");
    CHECK(call("sceKernelCreateEqueue", 0, NAME, 0, 0, 0) == EINVAL, "null eq pointer");
    sstr(NAME + 0x80, "0123456789abcdef0123456789abcdef0");
    CHECK(call("sceKernelCreateEqueue", EQP, NAME + 0x80, 0, 0, 0) == 0x8002003Fu, "name > 32");
    CHECK(call("sceKernelCreateEqueue", EQP, NAME, 0, 0, 0) == 0, "create q1");
    uint64_t q1 = g64(EQP);
    CHECK(call("sceKernelCreateEqueue", EQP, NAME, 0, 0, 0) == 0, "create q2");
    uint64_t q2 = g64(EQP);
    CHECK(q1 == 0xEA00 && q2 == 0xEA01, "handles 0xEA00, 0xEA01");
    CHECK(call("sceKernelWaitEqueue", 0x1234, EV, 1, OUT, 0) == EBADF, "wait bad handle");
    CHECK(call("sceKernelWaitEqueue", q1, 0, 1, OUT, 0) == EFAULT, "wait null ev");
    s32(OUT, 7);
    CHECK(call("sceKernelWaitEqueue", q1, EV, 0, OUT, 0) == EINVAL && g32(OUT) == 0, "num 0 -> EINVAL, out 0");

    /* poll, timed wait, deadlock guard */
    s32(TMO, 0); s32(OUT, 7);
    CHECK(call("sceKernelWaitEqueue", q1, EV, 1, OUT, TMO) == ETIMEDOUT && g32(OUT) == 0, "poll empty");
    struct timespec t0; clock_gettime(CLOCK_MONOTONIC, &t0);
    s32(TMO, 3000);
    CHECK(call("sceKernelWaitEqueue", q1, EV, 1, OUT, TMO) == ETIMEDOUT, "3 ms timeout");
    double ms = ms_since(&t0);
    CHECK(ms >= 2.9 && ms < 500, "timeout honoured");
    CHECK(call("sceKernelWaitEqueue", q1, EV, 1, OUT, 0) == ETIMEDOUT && lift_equeue_deadlocks == 1,
          "infinite wait with nothing to trigger returns (deadlock guard)");

    /* level user event: stays triggered */
    CHECK(call("sceKernelTriggerUserEvent", q1, 5, 0x77, 0, 0) == ENOENT, "trigger unknown -> ENOENT");
    CHECK(call("sceKernelAddUserEvent", q1, 5, 0, 0, 0) == 0, "AddUserEvent 5");
    s32(TMO, 0);
    CHECK(call("sceKernelWaitEqueue", q1, EV, 1, OUT, TMO) == ETIMEDOUT, "not triggered yet");
    CHECK(call("sceKernelTriggerUserEvent", q1, 5, 0x77, 0, 0) == 0, "trigger 5");
    CHECK(call("sceKernelWaitEqueue", q1, EV, 1, OUT, TMO) == 0 && g32(OUT) == 1, "level event delivered");
    CHECK(g64(EV) == 5 && gfilter(EV) == -11 && g64(EV + 24) == 0x77, "ident 5, EVFILT_USER, udata");
    CHECK(call("sceKernelGetEventId", EV, 0, 0, 0, 0) == 5, "GetEventId");
    CHECK((int16_t)call("sceKernelGetEventFilter", EV, 0, 0, 0, 0) == -11, "GetEventFilter");
    CHECK(call("sceKernelGetEventUserData", EV, 0, 0, 0, 0) == 0x77, "GetEventUserData");
    CHECK(call("sceKernelWaitEqueue", q1, EV, 1, OUT, TMO) == 0, "level event delivered again");
    CHECK(call("sceKernelDeleteUserEvent", q1, 5, 0, 0, 0) == 0, "DeleteUserEvent");
    CHECK(call("sceKernelDeleteUserEvent", q1, 5, 0, 0, 0) == ENOENT, "delete twice -> ENOENT");
    CHECK(call("sceKernelWaitEqueue", q1, EV, 1, OUT, TMO) == ETIMEDOUT, "gone after delete");

    /* edge user events, several per wait, order and num */
    for (int i = 1; i <= 3; i++) CHECK(call("sceKernelAddUserEventEdge", q1, i, 0, 0, 0) == 0, "AddUserEventEdge");
    for (int i = 3; i >= 1; i--) call("sceKernelTriggerUserEvent", q1, i, 0x100 + i, 0, 0);
    CHECK(call("sceKernelWaitEqueue", q1, EV, 2, OUT, TMO) == 0 && g32(OUT) == 2, "num 2 -> 2 events");
    CHECK(g64(EV) == 1 && g64(EV + 32) == 2 && g64(EV + 24) == 0x101, "insertion order 1, 2");
    CHECK(call("sceKernelWaitEqueue", q1, EV, 4, OUT, TMO) == 0 && g32(OUT) == 1 && g64(EV) == 3, "then 3");
    CHECK(call("sceKernelWaitEqueue", q1, EV, 4, OUT, TMO) == ETIMEDOUT, "edge events cleared");

    /* blocking infinite wait released by another fiber */
    CHECK(call("sceKernelAddUserEventEdge", q1, 42, 0, 0, 0) == 0, "AddUserEventEdge 42");
    runnable_other = 1; hook_eq = q1; hook_at = yields + 50;
    CHECK(call("sceKernelWaitEqueue", q1, EV, 4, OUT, 0) == 0 && g32(OUT) == 1 && g64(EV) == 42 &&
          g64(EV + 24) == 0x4242, "infinite wait released by TriggerUserEvent from another fiber");
    CHECK(yields == hook_at, "waited by yielding");
    runnable_other = 0;
    call("sceKernelDeleteUserEvent", q1, 42, 0, 0, 0);
    for (int i = 1; i <= 3; i++) call("sceKernelDeleteUserEvent", q1, i, 0, 0, 0);

    /* flip events */
    CHECK(call("sceVideoOutAddFlipEvent", q1, 1, 0xabc, 0, 0) == 0x8029000Bu, "AddFlipEvent before Open");
    uint64_t h = call("sceVideoOutOpen", 0xff, 0, 0, 0, 0);
    CHECK(h == 1, "Open");
    CHECK(call("sceVideoOutAddFlipEvent", 0x1234, h, 0xabc, 0, 0) == 0x8029000Cu, "bad queue");
    CHECK(call("sceVideoOutAddFlipEvent", q1, h, 0xabc, 0, 0) == 0, "AddFlipEvent q1");
    CHECK(call("sceVideoOutAddFlipEvent", q2, h, 0xdef, 0, 0) == 0, "AddFlipEvent q2");
    s32(ATTR + 12, 1920); s32(ATTR + 16, 1080); s32(ATTR + 20, 1920);
    s64(ADDRS, 0xb520000); s64(ADDRS + 8, 0xb520000 + 1920ull * 1080 * 4);
    CHECK(call("sceVideoOutRegisterBuffers", h, 0, ADDRS, 2, ATTR) == 0, "RegisterBuffers");
    CHECK(call("sceVideoOutSubmitFlip", h, 0, 1, 0x1111, 0) == 0, "flip 1");
    CHECK(call("sceVideoOutSubmitEopFlip", h, 1, 1, 0x1234, 0) == 0, "EOP flip 2");
    CHECK(call("sceKernelWaitEqueue", q1, EV, 4, OUT, TMO) == 0 && g32(OUT) == 1, "one flip event (coalesced)");
    CHECK(g64(EV) == 6 && gfilter(EV) == -13 && g64(EV + 24) == 0xabc, "ident 6, EVFILT_VIDEO_OUT, udata");
    CHECK(g64(EV + 16) == (0xabcull | (2ull << 12) | (0x1234ull << 16)), "flip event packs tsc, count and flipArg");
    CHECK(call("sceVideoOutGetEventId", EV, 0, 0, 0, 0) == 0, "GetEventId -> FLIP (0)");
    CHECK(call("sceVideoOutGetEventCount", EV, 0, 0, 0, 0) == 2, "GetEventCount -> 2 flips");
    CHECK(call("sceVideoOutGetEventData", EV, DATA, 0, 0, 0) == 0 && g64(DATA) == 0x1234, "GetEventData -> last flip arg");
    CHECK(call("sceKernelWaitEqueue", q1, EV, 4, OUT, TMO) == ETIMEDOUT, "flip event cleared on delivery");
    CHECK(call("sceKernelWaitEqueue", q2, EV, 4, OUT, TMO) == 0 && g64(EV + 24) == 0xdef, "q2 got it too");
    CHECK(call("sceVideoOutSubmitFlip", h, 0, 1, (uint64_t)-1, 0) == 0, "flip arg -1");
    CHECK(call("sceKernelWaitEqueue", q1, EV, 4, OUT, TMO) == 0 &&
          call("sceVideoOutGetEventData", EV, DATA, 0, 0, 0) == 0 && (int64_t)g64(DATA) == -1, "negative arg sign-extended");
    CHECK(call("sceVideoOutGetEventCount", EV, 0, 0, 0, 0) == 1, "count restarts after clear");
    s32(EV + 8, 0xfff5);   /* EVFILT_USER */
    CHECK(call("sceVideoOutGetEventId", EV, 0, 0, 0, 0) == (uint64_t)(int64_t)-22, "GetEventId on non-VideoOut event");

    /* mixed sources in one wait */
    call("sceKernelAddUserEvent", q1, 9, 0, 0, 0);
    call("sceKernelTriggerUserEvent", q1, 9, 0x99, 0, 0);
    call("sceVideoOutSubmitFlip", h, 1, 1, 0x22, 0);
    CHECK(call("sceKernelWaitEqueue", q1, EV, 4, OUT, TMO) == 0 && g32(OUT) == 2 && g64(EV) == 6 && g64(EV + 32) == 9,
          "flip + user in one wait");
    call("sceKernelDeleteUserEvent", q1, 9, 0, 0, 0);

    /* DeleteFlipEvent */
    CHECK(call("sceVideoOutDeleteFlipEvent", q1, h, 0, 0, 0) == 0, "DeleteFlipEvent");
    call("sceVideoOutSubmitFlip", h, 0, 1, 0x33, 0);
    CHECK(call("sceKernelWaitEqueue", q1, EV, 4, OUT, TMO) == ETIMEDOUT, "no flip event after delete");

    /* vblank: an infinite wait is released by the clock even with no other fiber */
    CHECK(call("sceVideoOutAddVblankEvent", q1, h, 0x55, 0, 0) == 0, "AddVblankEvent");
    clock_gettime(CLOCK_MONOTONIC, &t0);
    unsigned dl = lift_equeue_deadlocks;
    CHECK(call("sceKernelWaitEqueue", q1, EV, 4, OUT, 0) == 0 && g32(OUT) == 1 && g64(EV) == 7 &&
          g64(EV + 24) == 0x55, "vblank event delivered");
    double vms = ms_since(&t0);
    CHECK(dl == lift_equeue_deadlocks && vms < 40.0, "within ~1 vblank, no deadlock guard");
    CHECK(call("sceVideoOutGetEventId", EV, 0, 0, 0, 0) == 1, "GetEventId -> VBLANK (1)");
    CHECK(call("sceVideoOutGetEventCount", EV, 0, 0, 0, 0) >= 1, "vblank count >= 1");
    CHECK(call("sceVideoOutDeleteVblankEvent", q1, h, 0, 0, 0) == 0, "DeleteVblankEvent");

    /* Internal VideoOut identifiers map to public event IDs. */
    s32(EV + 8, (uint16_t)-13);
    s64(EV, 0x6); CHECK(call("sceVideoOutGetEventId", EV, 0, 0, 0, 0) == 0, "map 0x6");
    s64(EV, 0x7); CHECK(call("sceVideoOutGetEventId", EV, 0, 0, 0, 0) == 1, "map 0x7");
    s64(EV, 0x51); CHECK(call("sceVideoOutGetEventId", EV, 0, 0, 0, 0) == 8, "map 0x51");
    s64(EV, 0x54); CHECK(call("sceVideoOutGetEventId", EV, 0, 0, 0, 0) == 12, "map 0x54");
    s32(EV + 8, (uint16_t)-11);
    CHECK(call("sceVideoOutGetEventId", EV, 0, 0, 0, 0) == (uint64_t)(int64_t)-22, "invalid filter returns -EINVAL");

    /* teardown */
    CHECK(call("sceKernelDeleteEqueue", q1, 0, 0, 0, 0) == 0, "DeleteEqueue");
    CHECK(call("sceKernelDeleteEqueue", q1, 0, 0, 0, 0) == EBADF, "delete twice -> EBADF");
    CHECK(call("sceKernelWaitEqueue", q1, EV, 1, OUT, TMO) == EBADF, "wait on deleted queue");
    { uint64_t a[38] = {0}, r; CHECK(!lift_equeue_dispatch("malloc", a, &r) &&
                                    !lift_equeue_dispatch("sceKernelCreateEventFlag", a, &r) &&
                                    !lift_equeue_dispatch("sceVideoOutSubmitFlip", a, &r), "other names not taken"); }

    printf("equeue: %d/%d checks passed, timeout %.1f ms, vblank wait %.1f ms, yields %u\n",
           checks - fails, checks, ms, vms, yields);
    printf(fails ? "FAILED\n" : "PASSED\n");
    return fails ? 1 : 0;
}
