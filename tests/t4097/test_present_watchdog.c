/* T4097 host test: LIFT_PRESENT_TRACE watchdog of the async present.
 *
 * Proves the two acceptance points without a console:
 *  - TRACE=1: with the present worker blocked (the "CP/driver parado" case) a
 *    thread of its own keeps writing present_watchdog/present_watchdog_vo lines,
 *    so a terminal log can show the process is alive.
 *  - TRACE=0: the same run never calls lift_terminal_values from this path.
 *
 * Compiles against runtime/switch/source/{lift_async_present,lift_videoout,lift_sync}.c
 * with -DLIFT_VIDEOOUT_TEST -DLIFT_EXPERIMENT_ASYNC_PRESENT=1 and the trace value
 * under test. The runner also compares the AArch64 objects of TRACE=0 against the
 * base revision (strip-debug sha256).
 */
#include "lift_async_present.h"
#include "lift_overlap.h"
#include <assert.h>
#include <errno.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#ifndef LIFT_PRESENT_TRACE
#define LIFT_PRESENT_TRACE 0
#endif

#define VO_OK 0u
#define VO_E_INVALID_INDEX 0x8029000Au

int lift_videoout_dispatch(const char *name, const uint64_t *a, uint64_t *ret);
uint64_t lift_videoout_test_tsc(void) { return 0x1234ull; }

uint8_t *guest;
static _Thread_local int tls_is_cp;
int lift_vc_is_cp_thread(void) { return tls_is_cp; }

static uint64_t heap_ptr = 0x100000ull;
uint64_t hle_dispatch(const char *name, const uint64_t *a) {
    if (strcmp(name, "malloc") == 0) {
        uint64_t p = heap_ptr;
        heap_ptr += (a[5] + 15ull) & ~15ull;
        return p;
    }
    return 0;
}

int me1_gnm_dispatch(const char *name, const uint64_t *a, uint64_t *ret) {
    (void)name; (void)a;
    *ret = 0;
    return 1;
}

static int flip_events;
void lift_equeue_trigger_flip(int32_t handle, uint64_t flip_arg) {
    (void)handle; (void)flip_arg;
    flip_events++;
}

void me1_yield(void) { usleep(50); }

static pthread_mutex_t render_mu = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t render_cv = PTHREAD_COND_INITIALIZER;
static int hold_render, render_entered, render_calls;
void lift_render_flip_at(int32_t index, int64_t arg, uint64_t addr) {
    (void)index; (void)arg; (void)addr;
    lift_async_present_handoff();
    pthread_mutex_lock(&render_mu);
    render_calls++;
    render_entered = 1;
    pthread_cond_broadcast(&render_cv);
    while (hold_render) pthread_cond_wait(&render_cv, &render_mu);
    pthread_mutex_unlock(&render_mu);
}

/* Capture of every terminal event. The watchdog line is the one under test. */
static pthread_mutex_t cap_mu = PTHREAD_MUTEX_INITIALIZER;
struct ev { uint64_t a, b, c, d; };
static struct ev last_wd, last_vo;
static int wd_count, vo_count, other_count;
void lift_terminal_values(const char *event, uint64_t a, uint64_t b, uint64_t c, uint64_t d) {
    pthread_mutex_lock(&cap_mu);
    if (strcmp(event, "present_watchdog") == 0) {
        wd_count++; last_wd = (struct ev){a, b, c, d};
    } else if (strcmp(event, "present_watchdog_vo") == 0) {
        vo_count++; last_vo = (struct ev){a, b, c, d};
    } else {
        other_count++;
    }
    pthread_mutex_unlock(&cap_mu);
}

static uint64_t vo_call(const char *name, uint64_t rdi, uint64_t rsi, uint64_t rdx,
                        uint64_t rcx, uint64_t r8, uint64_t r9, uint64_t sp) {
    uint64_t a[38] = {0}, r = 0xdeadbeefull;
    a[5] = rdi; a[4] = rsi; a[3] = rdx; a[2] = rcx; a[10] = r8; a[11] = r9; a[7] = sp;
    assert(lift_videoout_dispatch(name, a, &r) == 1);
    return r;
}

static void s32(uint64_t p, uint32_t v) { memcpy(guest + p, &v, 4); }
static void s64(uint64_t p, uint64_t v) { memcpy(guest + p, &v, 8); }

static int wait_render_entered(int ms) {
    for (int i = 0; i < ms; i++) {
        pthread_mutex_lock(&render_mu);
        int seen = render_entered;
        pthread_mutex_unlock(&render_mu);
        if (seen) return 1;
        usleep(1000);
    }
    return 0;
}
static void release_render(void) {
    pthread_mutex_lock(&render_mu);
    hold_render = 0;
    pthread_cond_broadcast(&render_cv);
    pthread_mutex_unlock(&render_mu);
}
#if LIFT_PRESENT_TRACE
static int wait_wd_at_least(int n, int ms) {
    for (int i = 0; i < ms; i++) {
        pthread_mutex_lock(&cap_mu);
        int seen = wd_count;
        pthread_mutex_unlock(&cap_mu);
        if (seen >= n) return 1;
        usleep(1000);
    }
    return 0;
}
static int wait_completed(uint64_t n, int ms) {
    for (int i = 0; i < ms; i++) {
        pthread_mutex_lock(&cap_mu);
        int ok = wd_count > 0 && last_wd.b >= n;
        pthread_mutex_unlock(&cap_mu);
        if (ok) return 1;
        usleep(1000);
    }
    return 0;
}
#endif /* LIFT_PRESENT_TRACE */

int main(void) {
    guest = (uint8_t *)calloc(1, 64ull * 1024ull * 1024ull);
    assert(guest);

    assert(vo_call("sceVideoOutOpen", 0, 0, 0, 0, 0, 0, 0) == 1);
    /* BufferAttribute at 0x100: 1920x1080, pitch 1920, linear, aspect 0. */
    s32(0x100 + 0, 0); s32(0x100 + 4, 0); s32(0x100 + 8, 0);
    s32(0x100 + 12, 1920); s32(0x100 + 16, 1080); s32(0x100 + 20, 1920);
    s32(0x100 + 24, 0); s32(0x100 + 28, 0); s64(0x100 + 32, 0);
    s64(0x200, 0x01000000ull);
    s64(0x208, 0x02000000ull);
    uint64_t group = vo_call("sceVideoOutRegisterBuffers", 1, 0, 0x200, 2, 0x100, 0, 0);
    assert(group < 4);

    /* First flip: the worker blocks inside the present hook until released. */
    pthread_mutex_lock(&render_mu);
    hold_render = 1; render_entered = 0;
    pthread_mutex_unlock(&render_mu);
    assert(vo_call("sceVideoOutSubmitFlip", 1, 0, 0, 7, 0, 0, 0) == VO_OK);
    assert(wait_render_entered(2000));

    /* 1,3 s blocked: the watchdog must have ticked at least twice on its own. */
#if LIFT_PRESENT_TRACE
    assert(wait_wd_at_least(2, 1500));
#else
    usleep(1300 * 1000);
#endif

#if LIFT_PRESENT_TRACE
    pthread_mutex_lock(&cap_mu);
    struct ev wd = last_wd, v = last_vo;
    int wds = wd_count, vos = vo_count;
    pthread_mutex_unlock(&cap_mu);
    printf("blocked watchdog lines=%d vo_lines=%d admitted=%llu completed=%llu queued=%llu active=%llu "
           "flips=%llu flip_pending=%llu inflight=%llu mask=0x%llx\n",
           wds, vos, (unsigned long long)wd.a, (unsigned long long)wd.b,
           (unsigned long long)wd.c, (unsigned long long)wd.d,
           (unsigned long long)v.a, (unsigned long long)v.b,
           (unsigned long long)v.c, (unsigned long long)v.d);
    assert(wds >= 2 && vos >= 2);
    assert(wd.a >= 1);          /* admitted */
    assert(wd.b == 0);          /* nothing completed while blocked */
    assert(wd.d == 1);          /* the request is being serviced */
    assert(v.a == 0);           /* no flip counted yet */
    assert(v.b == 1);           /* flip_pending */
    assert(v.c == 1);           /* async inflight */
    assert(v.d & 1ull);         /* slot 0 masked while in flight */
#else
    pthread_mutex_lock(&cap_mu);
    int wds = wd_count, vos = vo_count;
    pthread_mutex_unlock(&cap_mu);
    assert(wds == 0 && vos == 0);
    printf("blocked: no watchdog output with LIFT_PRESENT_TRACE=0 (as expected)\n");
#endif

    release_render();
#if LIFT_PRESENT_TRACE
    assert(wait_completed(1, 2000));
    pthread_mutex_lock(&cap_mu);
    v = last_vo; wd = last_wd;
    pthread_mutex_unlock(&cap_mu);
    assert(v.a >= 1);           /* flip_count advanced on completion */
    assert(v.b == 0);           /* no pending flips left */
    printf("released flips=%llu pending=%llu inflight=%llu completed=%llu\n",
           (unsigned long long)v.a, (unsigned long long)v.b,
           (unsigned long long)v.c, (unsigned long long)wd.b);
#endif

    lift_async_present_close();
    free(guest);
    printf("PASS test_present_watchdog trace=%d\n", LIFT_PRESENT_TRACE);
    return 0;
}
