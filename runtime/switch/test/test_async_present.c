/* Directed multithreaded test for F1 minimum async overlap (T3941).
 * Compiles against runtime/switch/source/{lift_async_present,lift_videoout,lift_sync}.c
 * in both LIFT_EXPERIMENT_ASYNC_PRESENT=0 (default OFF) and =1 (ON). */
#include "lift_async_present.h"
#include "lift_overlap.h"
#ifndef LIFT_EXPERIMENT_ASYNC_EARLY_FLIP
#define LIFT_EXPERIMENT_ASYNC_EARLY_FLIP 0
#endif
#include <assert.h>
#include <errno.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#define VO_OK 0u
#define VO_E_INVALID_VALUE 0x80290001u
#define VO_E_INVALID_INDEX 0x8029000Au
#define VO_E_INVALID_HANDLE 0x8029000Bu

int lift_videoout_dispatch(const char *name, const uint64_t *a, uint64_t *ret);
uint64_t lift_videoout_test_tsc(void) { return 0x1234ull; }
extern int lift_videoout_test_early_override;   /* T4091 host seam in lift_videoout.c */
#if LIFT_EXPERIMENT_ASYNC_EARLY_FLIP
void lift_videoout_wait_previous_frame_at_submit(void);
void lift_videoout_watchdog_snapshot(uint64_t out[8]);
#endif

uint8_t *guest;
static uint64_t heap_ptr = 0x100000ull;
static _Thread_local int tls_is_cp;
int lift_vc_is_cp_thread(void) { return tls_is_cp; }

static pthread_mutex_t render_mu = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t render_cv = PTHREAD_COND_INITIALIZER;
static int hold_render;
static int hold_output;
static int wait_pending_done;
static int output_entered;
static int use_split_complete;
static int render_entered;
static int render_sleep_us;
static atomic_int render_calls;
static atomic_int flip_events;
static atomic_long last_event_arg;
static atomic_int gnm_calls;
static atomic_int direct_done_calls;
static atomic_int direct_done_fail;

uint64_t hle_dispatch(const char *name, const uint64_t *a) {
    if (strcmp(name, "malloc") == 0) {
        uint64_t p = heap_ptr;
        heap_ptr += (a[5] + 15ull) & ~15ull;
        return p;
    }
    return 0;
}

int me1_gnm_dispatch(const char *name, const uint64_t *a, uint64_t *ret) {
    (void)name;
    (void)a;
    atomic_fetch_add(&gnm_calls, 1);
    *ret = 0;
    return 1;
}

void lift_equeue_trigger_flip(int32_t handle, uint64_t flip_arg) {
    (void)handle;
    atomic_store(&last_event_arg, (long)(int64_t)flip_arg);
    atomic_fetch_add(&flip_events, 1);
}

void me1_yield(void) { usleep(50); }

void lift_render_flip_at(int32_t index, int64_t arg, uint64_t addr) {
    (void)index;
    (void)arg;
    (void)addr;
    atomic_fetch_add(&render_calls, 1);
    lift_async_present_handoff();
    pthread_mutex_lock(&render_mu);
    render_entered++;
    pthread_cond_broadcast(&render_cv);
    while (hold_render) pthread_cond_wait(&render_cv, &render_mu);
    int split = use_split_complete;
    pthread_mutex_unlock(&render_mu);
    if (split) {
        lift_async_present_complete_flip();
        pthread_mutex_lock(&render_mu);
        wait_pending_done++;
        output_entered++;
        pthread_cond_broadcast(&render_cv);
        while (hold_output) pthread_cond_wait(&render_cv, &render_mu);
        pthread_mutex_unlock(&render_mu);
    }
    pthread_mutex_lock(&render_mu);
    int delay = render_sleep_us;
    pthread_mutex_unlock(&render_mu);
    if (delay > 0) usleep((useconds_t)delay);
}

static uint64_t vo_call(const char *name, uint64_t rdi, uint64_t rsi, uint64_t rdx,
                        uint64_t rcx, uint64_t r8, uint64_t r9, uint64_t sp) {
    uint64_t a[38] = {0}, r = 0xdeadbeefull;
    a[5] = rdi;
    a[4] = rsi;
    a[3] = rdx;
    a[2] = rcx;
    a[10] = r8;
    a[11] = r9;
    a[7] = sp;
    assert(lift_videoout_dispatch(name, a, &r) == 1);
    return r;
}

static uint64_t g64(uint64_t p) {
    uint64_t v;
    memcpy(&v, guest + p, 8);
    return v;
}

static uint32_t g32(uint64_t p) {
    uint32_t v;
    memcpy(&v, guest + p, 4);
    return v;
}

static void s64(uint64_t p, uint64_t v) { memcpy(guest + p, &v, 8); }
static void s32(uint64_t p, uint32_t v) { memcpy(guest + p, &v, 4); }

static void direct_done(const LiftAsyncPresent *p, int rc) {
    (void)p;
    if (rc) atomic_store(&direct_done_fail, rc);
    atomic_fetch_add(&direct_done_calls, 1);
}

typedef struct {
    int id;
    int count;
} DirectSubmitArgs;

static void *direct_submit_worker(void *arg) {
    const DirectSubmitArgs *cfg = (const DirectSubmitArgs *)arg;
    for (int i = 0; i < cfg->count; i++) {
        LiftAsyncPresent p = {1, i % 2, (int64_t)(cfg->id * 1000 + i), 0x200000ull, (uint64_t)i, 0};
        int rc = lift_async_present_submit(&p, direct_done);
        assert(rc == 0);
    }
    return NULL;
}

typedef struct {
    uint64_t handle;
    int32_t index;
    int64_t arg;
    atomic_int entered;
    atomic_int done;
    uint64_t rc;
} SingleFlipArgs;

static void *single_flip_worker(void *arg) {
    SingleFlipArgs *st = (SingleFlipArgs *)arg;
    atomic_store(&st->entered, 1);
    st->rc = vo_call("sceVideoOutSubmitFlip", st->handle, (uint64_t)st->index, 1, (uint64_t)st->arg, 0, 0, 0);
    atomic_store(&st->done, 1);
    return NULL;
}

#if LIFT_EXPERIMENT_ASYNC_EARLY_FLIP
typedef struct {
    atomic_int entered;
    atomic_int done;
} SubmitGateArgs;

static void *submit_gate_worker(void *arg) {
    SubmitGateArgs *st = (SubmitGateArgs *)arg;
    atomic_store(&st->entered, 1);
    lift_videoout_wait_previous_frame_at_submit();
    atomic_store(&st->done, 1);
    return NULL;
}

typedef struct {
    uint64_t handle;
    uint64_t rc;
} CloseArgs;

static void *close_worker(void *arg) {
    CloseArgs *st = (CloseArgs *)arg;
    st->rc = vo_call("sceVideoOutClose", st->handle, 0, 0, 0, 0, 0, 0);
    return NULL;
}

typedef struct {
    uint64_t wait_cmd_addr;
    uint64_t gen;
} P98CpJob;

static pthread_mutex_t p98_mu = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t p98_cv = PTHREAD_COND_INITIALIZER;
static int p98_cp_mode;
static int p98_cp_stop;
static int p98_hold_cp_done;
static int p98_render_waiting_hold;
static uint64_t p98_submit_gen;
static uint64_t p98_cp_completed_gen;
static P98CpJob p98_jobs[64];
static unsigned p98_q_head, p98_q_tail, p98_q_count;
static atomic_int p98_cp_wait_timed_out;

uint64_t lift_vc_presentation_generation(void) {
    return __atomic_load_n(&p98_submit_gen, __ATOMIC_ACQUIRE);
}

void lift_render_flip_at_gen(int32_t index, int64_t arg, uint64_t addr, uint64_t wait_gen) {
    if (!__atomic_load_n(&p98_cp_mode, __ATOMIC_ACQUIRE)) {
        lift_render_flip_at(index, arg, addr);
        return;
    }
    (void)index;
    (void)arg;
    (void)addr;
    lift_async_present_handoff();
    pthread_mutex_lock(&p98_mu);
    if (wait_gen != UINT64_MAX) {
        while (p98_cp_completed_gen < wait_gen && !p98_cp_stop) {
            pthread_cond_wait(&p98_cv, &p98_mu);
        }
    }
    p98_render_waiting_hold = 1;
    pthread_cond_broadcast(&p98_cv);
    while (p98_hold_cp_done && !p98_cp_stop) {
        pthread_cond_wait(&p98_cv, &p98_mu);
    }
    p98_render_waiting_hold = 0;
    pthread_mutex_unlock(&p98_mu);
    lift_async_present_complete_flip();
}

static void *p98_cp_worker(void *unused) {
    (void)unused;
    for (;;) {
        pthread_mutex_lock(&p98_mu);
        while (p98_q_count == 0 && !p98_cp_stop) {
            pthread_cond_wait(&p98_cv, &p98_mu);
        }
        if (p98_q_count == 0 && p98_cp_stop) {
            pthread_mutex_unlock(&p98_mu);
            break;
        }
        P98CpJob job = p98_jobs[p98_q_head];
        p98_q_head = (p98_q_head + 1u) % 64u;
        p98_q_count--;
        pthread_mutex_unlock(&p98_mu);

        if (job.wait_cmd_addr) {
            assert(g32(job.wait_cmd_addr + 0) == 0xC0053C00u);
            assert(g32(job.wait_cmd_addr + 4) == 0x13u);
            uint64_t laddr = ((uint64_t)g32(job.wait_cmd_addr + 12) << 32) |
                             (uint64_t)g32(job.wait_cmd_addr + 8);
            uint32_t ref = g32(job.wait_cmd_addr + 16);
            uint32_t mask = g32(job.wait_cmd_addr + 20);
            int satisfied = 0;
            for (int ms = 0; ms < 250; ms++) {
                uint32_t v = __atomic_load_n((uint32_t *)(void *)(guest + laddr), __ATOMIC_ACQUIRE);
                if ((v & mask) == ref) {
                    satisfied = 1;
                    break;
                }
                pthread_mutex_lock(&p98_mu);
                int stop = p98_cp_stop;
                pthread_mutex_unlock(&p98_mu);
                if (stop) break;
                usleep(1000);
            }
            if (!satisfied) atomic_store(&p98_cp_wait_timed_out, 1);
        }

        pthread_mutex_lock(&p98_mu);
        if (job.gen > p98_cp_completed_gen) p98_cp_completed_gen = job.gen;
        pthread_cond_broadcast(&p98_cv);
        pthread_mutex_unlock(&p98_mu);
    }
    return NULL;
}

static uint64_t p98_submit_cmd(uint64_t wait_cmd_addr) {
    lift_videoout_wait_previous_frame_at_submit();
    pthread_mutex_lock(&p98_mu);
    uint64_t gen = p98_submit_gen + 1ull;
    __atomic_store_n(&p98_submit_gen, gen, __ATOMIC_RELEASE);
    assert(p98_q_count < 64u);
    p98_jobs[p98_q_tail] = (P98CpJob){.wait_cmd_addr = wait_cmd_addr, .gen = gen};
    p98_q_tail = (p98_q_tail + 1u) % 64u;
    p98_q_count++;
    pthread_cond_broadcast(&p98_cv);
    pthread_mutex_unlock(&p98_mu);
    return gen;
}

static void p98_wait_cp_gen(uint64_t target) {
    pthread_mutex_lock(&p98_mu);
    while (p98_cp_completed_gen < target && !p98_cp_stop) {
        pthread_cond_wait(&p98_cv, &p98_mu);
    }
    pthread_mutex_unlock(&p98_mu);
}

static void test_p98_first_flip_for_buf_count(int buf_count) {
    const uint64_t ATTR = 0x11000, ADDRS = 0x12000, STATUS = 0x13000, OUT = 0x14000;
    s32(ATTR + 0, 0x80000000u);
    s32(ATTR + 12, 1920);
    s32(ATTR + 16, 1080);
    s32(ATTR + 20, 1920);
    for (int i = 0; i < buf_count; i++) {
        s64(ADDRS + 8ull * (unsigned)i, 0xb520000ull + (uint64_t)i * 1920ull * 1080ull * 4ull);
    }
    uint64_t h = vo_call("sceVideoOutOpen", 0xff, 0, 0, 0, 0, 0, 0);
    assert(h == 1);
    assert(vo_call("sceVideoOutRegisterBuffers", h, 0, ADDRS, (uint64_t)buf_count, ATTR, 0, 0) == 0);
    assert(vo_call("sceVideoOutGetBufferLabelAddress", h, OUT, 0, 0, 0, 0, 0) == 16);
    uint64_t labels = g64(OUT);

    /* (i) 14 submit()s before the first vo_flip: 0 blocks and early_flip_target == 0. */
    uint64_t snap[8] = {0};
    uint64_t last_gen = 0;
    for (int s = 0; s < 14; s++) last_gen = p98_submit_cmd(0);
    p98_wait_cp_gen(last_gen);
    lift_videoout_watchdog_snapshot(snap);
    assert(snap[2] == 0); /* early_flip_target == 0 */
    assert(snap[7] == 0); /* wait_prev_blocked == 0 */

    /* (ii) 1st vo_flip(buf=0): VO_EV_FLIP arrives early while GetFlipStatus stays
     * truthful (flip_count==0, flip_pending_num==1) and labels[0]==1 before async_cp_done. */
    pthread_mutex_lock(&p98_mu);
    p98_hold_cp_done = 1;
    p98_render_waiting_hold = 0;
    pthread_mutex_unlock(&p98_mu);
    atomic_store(&flip_events, 0);

    assert(vo_call("sceVideoOutSubmitFlip", h, 0, 1, (uint64_t)(900 + buf_count), 0, 0, 0) == VO_OK);
    assert(atomic_load(&flip_events) == 1);

    pthread_mutex_lock(&p98_mu);
    while (!p98_render_waiting_hold && !p98_cp_stop) pthread_cond_wait(&p98_cv, &p98_mu);
    pthread_mutex_unlock(&p98_mu);

    assert(vo_call("sceVideoOutGetFlipStatus", h, STATUS, 0, 0, 0, 0, 0) == VO_OK);
    assert(g64(STATUS + 0) == 0);
    assert(g32(STATUS + 52) == 1);
    assert(vo_call("sceVideoOutIsFlipPending", h, 0, 0, 0, 0, 0, 0) == 1);
    assert(__atomic_load_n((uint64_t *)(void *)(guest + labels), __ATOMIC_ACQUIRE) == 1);

    /* After VO_EV_FLIP, exactly 2 submits pass and the 3rd blocks until async_cp_done. */
    (void)p98_submit_cmd(0);
    (void)p98_submit_cmd(0);

    SubmitGateArgs gate = {0};
    pthread_t gate_tid;
    assert(pthread_create(&gate_tid, NULL, submit_gate_worker, &gate) == 0);
    while (!atomic_load(&gate.entered)) usleep(100);
    usleep(15000);
    assert(atomic_load(&gate.done) == 0);
    lift_videoout_watchdog_snapshot(snap);
    assert(snap[7] == 1); /* wait_prev_blocked == 1 */

    pthread_mutex_lock(&p98_mu);
    p98_hold_cp_done = 0;
    pthread_cond_broadcast(&p98_cv);
    pthread_mutex_unlock(&p98_mu);

    assert(pthread_join(gate_tid, NULL) == 0);
    assert(atomic_load(&gate.done) == 1);
    assert(vo_call("sceVideoOutSubmitChangeBufferAttribute", h, 0, ATTR, 0, 0, 0, 0) == VO_OK);
    assert(vo_call("sceVideoOutGetFlipStatus", h, STATUS, 0, 0, 0, 0, 0) == VO_OK);
    assert(g64(STATUS + 0) == 1);
    assert(g32(STATUS + 52) == 0);
    assert(vo_call("sceVideoOutClose", h, 0, 0, 0, 0, 0, 0) == VO_OK);
}

static void test_p98_boot_sequence(void) {
    pthread_mutex_lock(&p98_mu);
    p98_cp_stop = 0;
    p98_hold_cp_done = 0;
    p98_render_waiting_hold = 0;
    p98_submit_gen = 0;
    p98_cp_completed_gen = 0;
    p98_q_head = p98_q_tail = p98_q_count = 0;
    pthread_mutex_unlock(&p98_mu);
    atomic_store(&p98_cp_wait_timed_out, 0);
    __atomic_store_n(&p98_cp_mode, 1, __ATOMIC_RELEASE);

    pthread_t cp_tid;
    assert(pthread_create(&cp_tid, NULL, p98_cp_worker, NULL) == 0);

    test_p98_first_flip_for_buf_count(2);
    test_p98_first_flip_for_buf_count(3);

    /* (iii) Frame 1 + Frame 2 with sceGnmInsertWaitFlipDone(buf=0) + GetFlipStatus/IsFlipPending polling. */
    const uint64_t ATTR = 0x11000, ADDRS = 0x12000, STATUS = 0x13000, OUT = 0x14000;
    const uint64_t CMD1 = 0x15000, CMD2 = 0x15100;
    s32(ATTR + 0, 0x80000000u);
    s32(ATTR + 12, 1920);
    s32(ATTR + 16, 1080);
    s32(ATTR + 20, 1920);
    s64(ADDRS + 0, 0xb520000ull);
    s64(ADDRS + 8, 0xb520000ull + 1920ull * 1080ull * 4ull);

    uint64_t h = vo_call("sceVideoOutOpen", 0xff, 0, 0, 0, 0, 0, 0);
    assert(h == 1);
    assert(vo_call("sceVideoOutRegisterBuffers", h, 0, ADDRS, 2, ATTR, 0, 0) == 0);
    assert(vo_call("sceVideoOutGetBufferLabelAddress", h, OUT, 0, 0, 0, 0, 0) == 16);
    uint64_t labels = g64(OUT);

    /* Frame 1: WaitFlipDone(buf=0) passes (labels[0]==0), then vo_flip(buf=0) -> VO_EV_FLIP. */
    assert(vo_call("sceGnmInsertWaitFlipDone", CMD1, 7, h, 0, 0, 0, 0) == 0);
    (void)p98_submit_cmd(CMD1);
    assert(vo_call("sceVideoOutSubmitFlip", h, 0, 1, 1001, 0, 0, 0) == VO_OK);

    int f1_done = 0;
    for (int ms = 0; ms < 500; ms++) {
        assert(vo_call("sceVideoOutGetFlipStatus", h, STATUS, 0, 0, 0, 0, 0) == VO_OK);
        uint64_t pend = vo_call("sceVideoOutIsFlipPending", h, 0, 0, 0, 0, 0, 0);
        if (pend == 0 && g64(STATUS + 0) == 1) {
            f1_done = 1;
            break;
        }
        usleep(1000);
    }
    assert(f1_done);
    uint64_t label0_after_f1 = __atomic_load_n((uint64_t *)(void *)(guest + labels), __ATOMIC_ACQUIRE);

    /* Frame 2: WaitFlipDone(buf=0) submitted before Frame 2's vo_flip(buf=1) while polling status.
     * Under T4170, labels[0] stays 1 until Frame 2's async_cp_done(1), creating a circular deadlock
     * between CP (waiting on labels[0]==0) and present worker (waiting on Frame 2's CP ticket). */
    assert(vo_call("sceGnmInsertWaitFlipDone", CMD2, 7, h, 0, 0, 0, 0) == 0);
    (void)p98_submit_cmd(CMD2);
    assert(vo_call("sceVideoOutIsFlipPending", h, 0, 0, 0, 0, 0, 0) == 0);
    assert(vo_call("sceVideoOutGetFlipStatus", h, STATUS, 0, 0, 0, 0, 0) == VO_OK);
    assert(g64(STATUS + 0) == 1);
    assert(vo_call("sceVideoOutSubmitFlip", h, 1, 1, 1002, 0, 0, 0) == VO_OK);
    assert(vo_call("sceVideoOutSubmitChangeBufferAttribute", h, 0, ATTR, 0, 0, 0, 0) == VO_OK);

    int deadlocked = atomic_load(&p98_cp_wait_timed_out);
    printf("OBSERVE p98_t4170_wait_flip_done label0_after_f1=%llu cp_wait_timed_out=%d\n",
           (unsigned long long)label0_after_f1, deadlocked);
    assert(vo_call("sceVideoOutClose", h, 0, 0, 0, 0, 0, 0) == VO_OK);

    pthread_mutex_lock(&p98_mu);
    p98_cp_stop = 1;
    pthread_cond_broadcast(&p98_cv);
    pthread_mutex_unlock(&p98_mu);
    assert(pthread_join(cp_tid, NULL) == 0);
    __atomic_store_n(&p98_cp_mode, 0, __ATOMIC_RELEASE);
    puts("PASS test_p98_boot_sequence");
}
#endif

typedef struct {
    uint64_t handle;
    int fixed_index;
    atomic_int stop;
    atomic_int ok_flips;
    atomic_int err_flips;
} FlipHammerArgs;

static void *flip_hammer_worker(void *arg) {
    FlipHammerArgs *st = (FlipHammerArgs *)arg;
    int64_t seq = 1;
    while (!atomic_load(&st->stop)) {
        int idx = st->fixed_index >= 0 ? st->fixed_index : (int)(seq & 1);
        uint64_t rc = vo_call("sceVideoOutSubmitFlip", st->handle, (uint64_t)idx, 1, (uint64_t)seq, 0, 0, 0);
        if (rc == VO_OK) {
            atomic_fetch_add(&st->ok_flips, 1);
        } else {
            assert(rc == VO_E_INVALID_INDEX || rc == VO_E_INVALID_HANDLE);
            atomic_fetch_add(&st->err_flips, 1);
            break;
        }
        seq++;
    }
    return NULL;
}

static void test_off_default(void) {
    assert(!lift_async_present_enabled());
    LiftAsyncPresent p = {1, 0, 1, 0, 1, 0};
    assert(lift_async_present_submit(&p, direct_done) == -ENOTSUP);
    lift_async_present_drain();

    uint64_t h = vo_call("sceVideoOutOpen", 0xff, 0, 0, 0, 0, 0, 0);
    assert(h == 1);
    const uint64_t ATTR = 0x1000, ADDRS = 0x2000, OUT = 0x5000;
    s32(ATTR + 0, 0x80000000u); s32(ATTR + 12, 1920); s32(ATTR + 16, 1080); s32(ATTR + 20, 1920);
    s64(ADDRS, 0xb520000); s64(ADDRS + 8, 0xb520000 + 1920ull * 1080 * 4);
    assert(vo_call("sceVideoOutRegisterBuffers", h, 0, ADDRS, 2, ATTR, 0, 0) == 0);
    assert(vo_call("sceVideoOutGetBufferLabelAddress", h, OUT, 0, 0, 0, 0, 0) == 16);
    assert(vo_call("sceVideoOutSubmitFlip", h, 0, 1, 10, 0, 0, 0) == VO_OK);
    assert(vo_call("sceVideoOutIsFlipPending", h, 0, 0, 0, 0, 0, 0) == 0);
    assert(atomic_load(&flip_events) == 1);
    assert(vo_call("sceVideoOutClose", h, 0, 0, 0, 0, 0, 0) == VO_OK);
    lift_async_present_close();
    puts("PASS test_off_default");
}

/* T4091: the early decision is per request. Register/Unregister drain, so
 * buf_count (and thus the cap rule) cannot change between two overlapping
 * admissions; the host seam forces A's decision to 0 and B's to 1 while both are
 * in flight. A's completion must take its own deferred path (pending--,
 * flip_count++, VO_EV_FLIP). Before the fix it read vo.async_early_notify (=1,
 * written by B's admit) and skipped all three. */
static void test_early_notify_per_request(void) {
    const uint64_t ATTR = 0x7000, ADDRS = 0x8000, STATUS = 0x9000, OUT = 0xA000;
    s32(ATTR + 0, 0x80000000u); s32(ATTR + 12, 1920); s32(ATTR + 16, 1080); s32(ATTR + 20, 1920);
    s64(ADDRS, 0xb520000); s64(ADDRS + 8, 0xb520000 + 1920ull * 1080 * 4);
    uint64_t h = vo_call("sceVideoOutOpen", 0xff, 0, 0, 0, 0, 0, 0);
    assert(h == 1);
    assert(vo_call("sceVideoOutRegisterBuffers", h, 0, ADDRS, 2, ATTR, 0, 0) == 0);
    assert(vo_call("sceVideoOutGetBufferLabelAddress", h, OUT, 0, 0, 0, 0, 0) == 16);
    uint64_t labels = g64(OUT);
    assert(vo_call("sceVideoOutGetFlipStatus", h, STATUS, 0, 0, 0, 0, 0) == VO_OK);
    uint64_t base_flips = g64(STATUS + 0);
    atomic_store(&flip_events, 0);

    pthread_mutex_lock(&render_mu);
    hold_render = 1; hold_output = 0; use_split_complete = 0; render_sleep_us = 0;
    int before_enter = render_entered;
    pthread_mutex_unlock(&render_mu);

    /* A: decision forced to 0; VO_EV_FLIP/flip_count/current_buffer wait for completion. */
    lift_videoout_test_early_override = 0;
    assert(vo_call("sceVideoOutSubmitFlip", h, 0, 1, 300, 0, 0, 0) == VO_OK);
    pthread_mutex_lock(&render_mu);
    while (render_entered == before_enter) pthread_cond_wait(&render_cv, &render_mu);
    pthread_mutex_unlock(&render_mu);
    assert(vo_call("sceVideoOutIsFlipPending", h, 0, 0, 0, 0, 0, 0) == 1);

    /* B: decision forced to 1 while A (decision 0) is still in flight.
     * Under EARLY_FLIP=1 (T4154), B waits for A's CP completion before returning. */
    lift_videoout_test_early_override = 1;
#if LIFT_EXPERIMENT_ASYNC_EARLY_FLIP
    SingleFlipArgs b_args = {.handle = h, .index = 1, .arg = 301};
    pthread_t b_tid;
    assert(pthread_create(&b_tid, NULL, single_flip_worker, &b_args) == 0);
    while (!atomic_load(&b_args.entered)) usleep(100);
    usleep(5000);
    assert(atomic_load(&b_args.done) == 0);

    pthread_mutex_lock(&render_mu);
    hold_render = 0;
    pthread_cond_broadcast(&render_cv);
    pthread_mutex_unlock(&render_mu);
    assert(pthread_join(b_tid, NULL) == 0);
    assert(b_args.rc == VO_OK);
    lift_videoout_test_early_override = -1;
#else
    assert(vo_call("sceVideoOutSubmitFlip", h, 1, 1, 301, 0, 0, 0) == VO_OK);
    lift_videoout_test_early_override = -1;

    pthread_mutex_lock(&render_mu);
    hold_render = 0;
    pthread_cond_broadcast(&render_cv);
    pthread_mutex_unlock(&render_mu);
#endif

    /* Drain both presents and check each one advanced status/events exactly once. */
    assert(vo_call("sceVideoOutSubmitChangeBufferAttribute", h, 0, ATTR, 0, 0, 0, 0) == VO_OK);
    assert(vo_call("sceVideoOutGetFlipStatus", h, STATUS, 0, 0, 0, 0, 0) == VO_OK);
    assert(g64(STATUS + 0) == base_flips + 2);
    assert(g32(STATUS + 48) == 0 && g32(STATUS + 52) == 0);
    assert(atomic_load(&flip_events) == 2);
#if LIFT_EXPERIMENT_ASYNC_EARLY_FLIP
    /* T4170: FlipStatus advances in async_cp_done, so B completes last and label[1]
     * stays retained until the next flip or sceVideoOutUnregisterBuffers. */
    assert(g32(STATUS + 56) == 1);
    assert(__atomic_load_n((uint64_t *)(void *)(guest + labels), __ATOMIC_ACQUIRE) == 0);
    assert(__atomic_load_n((uint64_t *)(void *)(guest + labels + 8), __ATOMIC_ACQUIRE) == 1);
#else
    assert(g32(STATUS + 56) == 1);                    /* B completes last */
    assert(atomic_load(&last_event_arg) == 301);
    assert(__atomic_load_n((uint64_t *)(void *)(guest + labels), __ATOMIC_ACQUIRE) == 0);
    assert(__atomic_load_n((uint64_t *)(void *)(guest + labels + 8), __ATOMIC_ACQUIRE) == 0);
#endif

    assert(vo_call("sceVideoOutUnregisterBuffers", h, 0, 0, 0, 0, 0, 0) == VO_OK);
    assert(__atomic_load_n((uint64_t *)(void *)(guest + labels + 8), __ATOMIC_ACQUIRE) == 0);
    assert(vo_call("sceVideoOutClose", h, 0, 0, 0, 0, 0, 0) == VO_OK);
    puts("PASS test_early_notify_per_request");
}

static void test_async_overlap(void) {
    assert(lift_async_present_enabled());
    lift_overlap_mark();

    /* 1. Direct coordinator: CP -EDEADLK, no -EBUSY on back-to-back or multithreaded submits. */
    LiftAsyncPresent p = {1, 0, 42, 0x10000, 1, 0};
    tls_is_cp = 1;
    assert(lift_async_present_submit(&p, direct_done) == -EDEADLK);
    tls_is_cp = 0;

    pthread_mutex_lock(&render_mu);
    hold_render = 1;
    int before_enter = render_entered;
    pthread_mutex_unlock(&render_mu);

    assert(lift_async_present_submit(&p, direct_done) == 0);
    pthread_mutex_lock(&render_mu);
    while (render_entered == before_enter) pthread_cond_wait(&render_cv, &render_mu);
    pthread_mutex_unlock(&render_mu);
    assert(atomic_load(&direct_done_calls) == 0);

    /* 16 more fits in FIFO without blocking; 17th blocks on queue-full backpressure (never -EBUSY). */
    DirectSubmitArgs backpressure_arg = {9, 17};
    pthread_t bp_tid;
    assert(pthread_create(&bp_tid, NULL, direct_submit_worker, &backpressure_arg) == 0);
    usleep(5000);
    assert(atomic_load(&direct_done_calls) == 0);

    pthread_mutex_lock(&render_mu);
    hold_render = 0;
    pthread_cond_broadcast(&render_cv);
    pthread_mutex_unlock(&render_mu);
    assert(pthread_join(bp_tid, NULL) == 0);
    lift_async_present_drain();
    assert(atomic_load(&direct_done_calls) == 18);
    assert(atomic_load(&direct_done_fail) == 0);

    /* Multithreaded hammer: 4 threads x 50 direct submits = 200 without -EBUSY. */
    atomic_store(&direct_done_calls, 0);
    pthread_t workers[4];
    DirectSubmitArgs wargs[4];
    for (int i = 0; i < 4; i++) {
        wargs[i] = (DirectSubmitArgs){i, 50};
        assert(pthread_create(&workers[i], NULL, direct_submit_worker, &wargs[i]) == 0);
    }
    for (int i = 0; i < 4; i++) assert(pthread_join(workers[i], NULL) == 0);
    lift_async_present_drain();
    assert(atomic_load(&direct_done_calls) == 200);

    /* 2a. buf_count < 2 preserves deferred event & pending status until async_complete. */
    uint64_t h = vo_call("sceVideoOutOpen", 0xff, 0, 0, 0, 0, 0, 0);
    assert(h == 1);
    const uint64_t ATTR = 0x1000, ADDRS = 0x2000, STATUS = 0x4000, OUT = 0x5000, SP = 0x6000;
    s32(ATTR + 0, 0x80000000u); s32(ATTR + 12, 1920); s32(ATTR + 16, 1080); s32(ATTR + 20, 1920);
    s64(ADDRS, 0xb520000); s64(ADDRS + 8, 0xb520000 + 1920ull * 1080 * 4);
    assert(vo_call("sceVideoOutRegisterBuffers", h, 0, ADDRS, 1, ATTR, 0, 0) == 0);
    assert(vo_call("sceVideoOutGetBufferLabelAddress", h, OUT, 0, 0, 0, 0, 0) == 16);
    uint64_t labels = g64(OUT);

    /* CP thread rejected by VideoOut dispatch without deadlock. */
    tls_is_cp = 1;
    assert(vo_call("sceVideoOutSubmitFlip", h, 0, 1, 999, 0, 0, 0) == VO_E_INVALID_VALUE);
    tls_is_cp = 0;

    /* Hold Flip 1 with buf_count=1: pending=1, label=1, event delayed until async_complete. */
    atomic_store(&flip_events, 0);
    pthread_mutex_lock(&render_mu);
    hold_render = 1;
    before_enter = render_entered;
    pthread_mutex_unlock(&render_mu);

    assert(vo_call("sceVideoOutSubmitFlip", h, 0, 1, 99, 0, 0, 0) == VO_OK);
    pthread_mutex_lock(&render_mu);
    while (render_entered == before_enter) pthread_cond_wait(&render_cv, &render_mu);
    pthread_mutex_unlock(&render_mu);

    assert(vo_call("sceVideoOutIsFlipPending", h, 0, 0, 0, 0, 0, 0) == 1);
    assert(vo_call("sceVideoOutGetFlipStatus", h, STATUS, 0, 0, 0, 0, 0) == VO_OK);
    assert(g32(STATUS + 48) == 1 && g32(STATUS + 52) == 1);
    assert(__atomic_load_n((uint64_t *)(void *)(guest + labels), __ATOMIC_ACQUIRE) == 1);
    assert(atomic_load(&flip_events) == 0);

    pthread_mutex_lock(&render_mu);
    hold_render = 0;
    pthread_cond_broadcast(&render_cv);
    pthread_mutex_unlock(&render_mu);
    assert(vo_call("sceVideoOutUnregisterBuffers", h, 0, 0, 0, 0, 0, 0) == VO_OK);
    assert(vo_call("sceVideoOutIsFlipPending", h, 0, 0, 0, 0, 0, 0) == 0);
    assert(atomic_load(&flip_events) == 1);
    assert(__atomic_load_n((uint64_t *)(void *)(guest + labels), __ATOMIC_ACQUIRE) == 0);

    /* 2b. PS4 overlap (buf_count == 2): SubmitFlip(0) & SubmitFlip(1) return without blocking,
     * VO_EV_FLIP + flip_pending_num-- + flip_count++ + current_buffer occur at vo_flip admission,
     * label_set(index, 0) occurs right when wait_pending completes (before output_buffer/finish),
     * and repeated SubmitFlip(0) or queue-full drains until async_finish. */
    assert(vo_call("sceVideoOutRegisterBuffers", h, 0, ADDRS, 2, ATTR, 0, 0) == 0);
    assert(vo_call("sceVideoOutGetFlipStatus", h, STATUS, 0, 0, 0, 0, 0) == VO_OK);
    uint64_t ps4_base_flips = g64(STATUS + 0);
    atomic_store(&flip_events, 0);
    pthread_mutex_lock(&render_mu);
    hold_render = 1;
    hold_output = 1;
    use_split_complete = 1;
    int wp_before = wait_pending_done;
    before_enter = render_entered;
    pthread_mutex_unlock(&render_mu);

    assert(vo_call("sceVideoOutSubmitFlip", h, 0, 1, 100, 0, 0, 0) == VO_OK);
#if LIFT_EXPERIMENT_ASYNC_EARLY_FLIP
    pthread_mutex_lock(&render_mu);
    while (render_entered == before_enter) pthread_cond_wait(&render_cv, &render_mu);
    pthread_mutex_unlock(&render_mu);

    /* Honest T4170: VO_EV_FLIP(100) fired at admission, while FlipStatus stays pending
     * until async_cp_done. T4154 caps lookahead so SubmitFlip(1) blocks until 0 finishes CP. */
    assert(vo_call("sceVideoOutIsFlipPending", h, 0, 0, 0, 0, 0, 0) == 1);
    assert(vo_call("sceVideoOutGetFlipStatus", h, STATUS, 0, 0, 0, 0, 0) == VO_OK);
    assert(g64(STATUS + 0) == ps4_base_flips);
    assert(g32(STATUS + 48) == 1 && g32(STATUS + 52) == 1);
    assert(atomic_load(&flip_events) == 1);
    assert(atomic_load(&last_event_arg) == 100);
    assert(__atomic_load_n((uint64_t *)(void *)(guest + labels), __ATOMIC_ACQUIRE) == 1);

    SingleFlipArgs flip1 = {.handle = h, .index = 1, .arg = 101};
    pthread_t flip1_tid;
    assert(pthread_create(&flip1_tid, NULL, single_flip_worker, &flip1) == 0);
    while (!atomic_load(&flip1.entered)) usleep(100);
    usleep(5000);
    assert(atomic_load(&flip1.done) == 0);
    assert(atomic_load(&flip_events) == 1);
    assert(__atomic_load_n((uint64_t *)(void *)(guest + labels + 8), __ATOMIC_ACQUIRE) == 1);

    /* Complete wait_pending(0) only, keeping output_buffer(0) held:
     * async_cp_done(0) updates FlipStatus, unblocks SubmitFlip(1), and keeps label[0]==1
     * because prev_index was -1 (T4170). */
    pthread_mutex_lock(&render_mu);
    hold_render = 0;
    pthread_cond_broadcast(&render_cv);
    while (wait_pending_done == wp_before) pthread_cond_wait(&render_cv, &render_mu);
    hold_render = 1;
    pthread_mutex_unlock(&render_mu);

    assert(pthread_join(flip1_tid, NULL) == 0);
    assert(flip1.rc == VO_OK);
    assert(atomic_load(&flip_events) == 2);
    assert(atomic_load(&last_event_arg) == 101);
    assert(vo_call("sceVideoOutGetFlipStatus", h, STATUS, 0, 0, 0, 0, 0) == VO_OK);
    assert(g64(STATUS + 0) == ps4_base_flips + 1);
    assert(g32(STATUS + 48) == 1 && g32(STATUS + 52) == 1);
    assert(g32(STATUS + 56) == 0);
    assert(__atomic_load_n((uint64_t *)(void *)(guest + labels), __ATOMIC_ACQUIRE) == 1);
    assert(__atomic_load_n((uint64_t *)(void *)(guest + labels + 8), __ATOMIC_ACQUIRE) == 1);

    /* Submitting index 0 again blocks on inflight/T4154 until output_buffer(0) and wait_pending(1) finish. */
    FlipHammerArgs single = {.handle = h, .fixed_index = 0};
    atomic_store(&single.stop, 0);
    pthread_t bp_flip_tid;
    assert(pthread_create(&bp_flip_tid, NULL, flip_hammer_worker, &single) == 0);
    usleep(5000);
    assert(atomic_load(&single.ok_flips) == 0);

    pthread_mutex_lock(&render_mu);
    hold_output = 0;
    pthread_cond_broadcast(&render_cv);
    pthread_mutex_unlock(&render_mu);
    usleep(3000);
    assert(atomic_load(&single.ok_flips) == 0); /* frame 1 still in wait_pending -> T4154 holds frame 2 */

    /* Release frame 1 wait_pending: async_cp_done(1) clears label[0]=0 and unblocks single. */
    pthread_mutex_lock(&render_mu);
    hold_render = 0;
    use_split_complete = 0;
    pthread_cond_broadcast(&render_cv);
    pthread_mutex_unlock(&render_mu);
    while (atomic_load(&single.ok_flips) < 1) usleep(200);
    assert(atomic_load(&flip_events) >= 3);

    atomic_store(&single.stop, 1);
    assert(pthread_join(bp_flip_tid, NULL) == 0);
    assert(atomic_load(&single.err_flips) == 0);

    assert(vo_call("sceVideoOutSubmitChangeBufferAttribute", h, 0, ATTR, 0, 0, 0, 0) == VO_OK);
    assert(vo_call("sceVideoOutIsFlipPending", h, 0, 0, 0, 0, 0, 0) == 0);
#else
    assert(vo_call("sceVideoOutSubmitFlip", h, 1, 1, 101, 0, 0, 0) == VO_OK);
    pthread_mutex_lock(&render_mu);
    while (render_entered == before_enter) pthread_cond_wait(&render_cv, &render_mu);
    pthread_mutex_unlock(&render_mu);

    /* Both 0 and 1 queued cleanly; wait_pending(0) has NOT finished yet. */
    assert(vo_call("sceVideoOutIsFlipPending", h, 0, 0, 0, 0, 0, 0) == 2);
    assert(vo_call("sceVideoOutGetFlipStatus", h, STATUS, 0, 0, 0, 0, 0) == VO_OK);
    assert(g64(STATUS + 0) == ps4_base_flips);
    assert(g32(STATUS + 48) == 2 && g32(STATUS + 52) == 2);
    assert(atomic_load(&flip_events) == 0);
    assert(__atomic_load_n((uint64_t *)(void *)(guest + labels), __ATOMIC_ACQUIRE) == 1);
    assert(__atomic_load_n((uint64_t *)(void *)(guest + labels + 8), __ATOMIC_ACQUIRE) == 1);

    /* Submitting index 0 again (same index AND queue full) must drain cleanly. */
    FlipHammerArgs single = {.handle = h, .fixed_index = 0};
    atomic_store(&single.stop, 0);
    pthread_t bp_flip_tid;
    assert(pthread_create(&bp_flip_tid, NULL, flip_hammer_worker, &single) == 0);
    usleep(5000);
    assert(atomic_load(&single.ok_flips) == 0);
    assert(atomic_load(&flip_events) == 0);

    /* Complete wait_pending(0) only, keeping output_buffer(0) held:
     * Variant A (EARLY_FLIP=0): VO_EV_FLIP(0), flip_count++, flip_pending_num-- (2->1), label 0 -> 0 happen immediately.
     * In both variants, flip_hammer_worker (index 0 / queue full) remains blocked until output_buffer(0) finishes. */
    pthread_mutex_lock(&render_mu);
    hold_render = 0;
    pthread_cond_broadcast(&render_cv);
    while (wait_pending_done == wp_before) pthread_cond_wait(&render_cv, &render_mu);
    hold_render = 1; /* hold frame 1 in wait_pending once frame 0 releases output */
    pthread_mutex_unlock(&render_mu);

    usleep(2000);
    assert(atomic_load(&flip_events) == 1);
    assert(atomic_load(&last_event_arg) == 100);
    assert(vo_call("sceVideoOutGetFlipStatus", h, STATUS, 0, 0, 0, 0, 0) == VO_OK);
    assert(g64(STATUS + 0) == ps4_base_flips + 1);
    assert(g32(STATUS + 48) == 1 && g32(STATUS + 52) == 1);
    assert(__atomic_load_n((uint64_t *)(void *)(guest + labels), __ATOMIC_ACQUIRE) == 0);
    assert(__atomic_load_n((uint64_t *)(void *)(guest + labels + 8), __ATOMIC_ACQUIRE) == 1);
    assert(atomic_load(&single.ok_flips) == 0);

    /* Release output_buffer(0); async_finish(0) unblocks SubmitFlip(0), while frame 1 stays in wait_pending. */
    pthread_mutex_lock(&render_mu);
    hold_output = 0;
    pthread_cond_broadcast(&render_cv);
    pthread_mutex_unlock(&render_mu);
    while (atomic_load(&single.ok_flips) < 1) usleep(200);
    assert(atomic_load(&flip_events) == 1);

    /* Release remaining work cleanly and drain. */
    atomic_store(&single.stop, 1);
    pthread_mutex_lock(&render_mu);
    hold_render = 0;
    hold_output = 0;
    use_split_complete = 0;
    pthread_cond_broadcast(&render_cv);
    pthread_mutex_unlock(&render_mu);
    assert(pthread_join(bp_flip_tid, NULL) == 0);
    assert(atomic_load(&single.err_flips) == 0);
    assert(atomic_load(&flip_events) >= 2);

    /* Wait for idle by querying status after a brief yield or running another flip / unregister. */
    assert(vo_call("sceVideoOutSubmitChangeBufferAttribute", h, 0, ATTR, 0, 0, 0, 0) == VO_OK);
    assert(vo_call("sceVideoOutIsFlipPending", h, 0, 0, 0, 0, 0, 0) == 0);
    assert(__atomic_load_n((uint64_t *)(void *)(guest + labels), __ATOMIC_ACQUIRE) == 0);
    assert(__atomic_load_n((uint64_t *)(void *)(guest + labels + 8), __ATOMIC_ACQUIRE) == 0);
#endif

    /* 2c. buf_count == 3: queue has room (2 < 3), yet repeated SubmitFlip(0) drains while 0 is active,
     * whereas SubmitFlip(2) enqueues without blocking. */
    assert(vo_call("sceVideoOutUnregisterBuffers", h, 0, 0, 0, 0, 0, 0) == VO_OK);
    assert(__atomic_load_n((uint64_t *)(void *)(guest + labels), __ATOMIC_ACQUIRE) == 0);
    assert(__atomic_load_n((uint64_t *)(void *)(guest + labels + 8), __ATOMIC_ACQUIRE) == 0);
    s64(ADDRS + 16, 0xb520000 + 2 * 1920ull * 1080 * 4);
    assert(vo_call("sceVideoOutRegisterBuffers", h, 0, ADDRS, 3, ATTR, 0, 0) == 0);
    atomic_store(&flip_events, 0);
    pthread_mutex_lock(&render_mu);
    hold_render = 1;
    hold_output = 0;
    use_split_complete = 0;
    before_enter = render_entered;
    pthread_mutex_unlock(&render_mu);

    assert(vo_call("sceVideoOutSubmitFlip", h, 0, 1, 200, 0, 0, 0) == VO_OK);
#if LIFT_EXPERIMENT_ASYNC_EARLY_FLIP
    pthread_mutex_lock(&render_mu);
    while (render_entered == before_enter) pthread_cond_wait(&render_cv, &render_mu);
    pthread_mutex_unlock(&render_mu);
    assert(atomic_load(&flip_events) == 1);
    assert(__atomic_load_n((uint64_t *)(void *)(guest + labels), __ATOMIC_ACQUIRE) == 1);

    SingleFlipArgs flip2 = {.handle = h, .index = 2, .arg = 201};
    pthread_t flip2_tid;
    assert(pthread_create(&flip2_tid, NULL, single_flip_worker, &flip2) == 0);
    while (!atomic_load(&flip2.entered)) usleep(100);
    usleep(5000);
    assert(atomic_load(&flip2.done) == 0);
    assert(__atomic_load_n((uint64_t *)(void *)(guest + labels + 16), __ATOMIC_ACQUIRE) == 1);

    pthread_mutex_lock(&render_mu);
    hold_render = 0;
    pthread_cond_broadcast(&render_cv);
    pthread_mutex_unlock(&render_mu);
    assert(pthread_join(flip2_tid, NULL) == 0);
    assert(flip2.rc == VO_OK);
    assert(vo_call("sceVideoOutUnregisterBuffers", h, 0, 0, 0, 0, 0, 0) == VO_OK);
    assert(__atomic_load_n((uint64_t *)(void *)(guest + labels), __ATOMIC_ACQUIRE) == 0);
    assert(__atomic_load_n((uint64_t *)(void *)(guest + labels + 16), __ATOMIC_ACQUIRE) == 0);
#else
    assert(vo_call("sceVideoOutSubmitFlip", h, 2, 1, 201, 0, 0, 0) == VO_OK);
    pthread_mutex_lock(&render_mu);
    while (render_entered == before_enter) pthread_cond_wait(&render_cv, &render_mu);
    pthread_mutex_unlock(&render_mu);
    assert(atomic_load(&flip_events) == 0);
    assert(__atomic_load_n((uint64_t *)(void *)(guest + labels), __ATOMIC_ACQUIRE) == 1);
    assert(__atomic_load_n((uint64_t *)(void *)(guest + labels + 16), __ATOMIC_ACQUIRE) == 1);

    FlipHammerArgs same_idx = {.handle = h, .fixed_index = 0};
    assert(pthread_create(&bp_flip_tid, NULL, flip_hammer_worker, &same_idx) == 0);
    usleep(5000);
    assert(atomic_load(&same_idx.ok_flips) == 0);

    atomic_store(&same_idx.stop, 1);
    pthread_mutex_lock(&render_mu);
    hold_render = 0;
    pthread_cond_broadcast(&render_cv);
    pthread_mutex_unlock(&render_mu);
    assert(pthread_join(bp_flip_tid, NULL) == 0);
    assert(atomic_load(&same_idx.ok_flips) >= 1);
    assert(atomic_load(&same_idx.err_flips) == 0);
    assert(vo_call("sceVideoOutUnregisterBuffers", h, 0, 0, 0, 0, 0, 0) == VO_OK);
#endif
    assert(vo_call("sceVideoOutRegisterBuffers", h, 0, ADDRS, 2, ATTR, 0, 0) == 0);

    /* 3. N=500 consecutive flips across SubmitFlip, SubmitEopFlip, and sceGnmSubmitAndFlipCommandBuffers. */
    atomic_store(&flip_events, 0);
    assert(vo_call("sceVideoOutGetFlipStatus", h, STATUS, 0, 0, 0, 0, 0) == VO_OK);
    uint64_t base_flips = g64(STATUS + 0);
    for (int i = 0; i < 500; i++) {
        pthread_mutex_lock(&render_mu);
        /* Mix fast (0 us, stresses done()-before-busy=0 race) and delayed presents. */
        render_sleep_us = (i % 5 == 0) ? 150 : 0;
        pthread_mutex_unlock(&render_mu);

        uint64_t rc;
        int buf = i % 2;
        if (i % 3 == 0) {
            rc = vo_call("sceVideoOutSubmitFlip", h, (uint64_t)buf, 1, (uint64_t)(2000 + i), 0, 0, 0);
        } else if (i % 3 == 1) {
            rc = vo_call("sceVideoOutSubmitEopFlip", h, (uint64_t)buf, 1, (uint64_t)(2000 + i), 0, 0, 0);
        } else {
            s64(SP + 8, (uint64_t)buf);
            s64(SP + 16, 1);
            s64(SP + 24, (uint64_t)(2000 + i));
            rc = vo_call("sceGnmSubmitAndFlipCommandBuffers", 0, 0, 0, 0, 0, h, SP);
        }
        assert(rc == VO_OK);
    }
    /* Drain via SubmitChangeBufferAttribute (or Close/Unregister) and verify exact count and events. */
    assert(vo_call("sceVideoOutSubmitChangeBufferAttribute", h, 0, ATTR, 0, 0, 0, 0) == VO_OK);
    assert(vo_call("sceVideoOutGetFlipStatus", h, STATUS, 0, 0, 0, 0, 0) == VO_OK);
    assert(g64(STATUS + 0) == base_flips + 500);
    assert(atomic_load(&flip_events) == 500);
    assert(atomic_load(&last_event_arg) == 2499);
    assert(__atomic_load_n((uint64_t *)(void *)(guest + labels), __ATOMIC_ACQUIRE) == 0);
#if LIFT_EXPERIMENT_ASYNC_EARLY_FLIP
    /* Last flip of N=500 was i=499 (buf=1), retained until UnregisterBuffers. */
    assert(__atomic_load_n((uint64_t *)(void *)(guest + labels + 8), __ATOMIC_ACQUIRE) == 1);
#else
    assert(__atomic_load_n((uint64_t *)(void *)(guest + labels + 8), __ATOMIC_ACQUIRE) == 0);
#endif

    /* 4. UnregisterBuffers under continuous flip load. */
    pthread_mutex_lock(&render_mu);
    render_sleep_us = 100;
    pthread_mutex_unlock(&render_mu);
    FlipHammerArgs unreg_args = {.handle = h, .fixed_index = -1};
    pthread_t hammer_tid;
    assert(pthread_create(&hammer_tid, NULL, flip_hammer_worker, &unreg_args) == 0);
    while (atomic_load(&unreg_args.ok_flips) < 20) usleep(200);
    assert(vo_call("sceVideoOutUnregisterBuffers", h, 0, 0, 0, 0, 0, 0) == VO_OK);
    assert(__atomic_load_n((uint64_t *)(void *)(guest + labels), __ATOMIC_ACQUIRE) == 0);
    assert(__atomic_load_n((uint64_t *)(void *)(guest + labels + 8), __ATOMIC_ACQUIRE) == 0);
    /* Wait until hammer stops with VO_E_INVALID_INDEX (or stop if somehow missed). */
    assert(pthread_join(hammer_tid, NULL) == 0);
    assert(atomic_load(&unreg_args.ok_flips) >= 20);
    assert(atomic_load(&unreg_args.err_flips) == 1);
    assert(vo_call("sceVideoOutIsFlipPending", h, 0, 0, 0, 0, 0, 0) == 0);

    /* 5. Re-register and Close under continuous flip load, then Re-Open. */
    assert(vo_call("sceVideoOutRegisterBuffers", h, 0, ADDRS, 2, ATTR, 0, 0) == 0);
    FlipHammerArgs close_args = {.handle = h, .fixed_index = -1};
    assert(pthread_create(&hammer_tid, NULL, flip_hammer_worker, &close_args) == 0);
    while (atomic_load(&close_args.ok_flips) < 20) usleep(200);
    assert(vo_call("sceVideoOutClose", h, 0, 0, 0, 0, 0, 0) == VO_OK);
    assert(pthread_join(hammer_tid, NULL) == 0);
    assert(atomic_load(&close_args.ok_flips) >= 20);
    assert(atomic_load(&close_args.err_flips) == 1);

    /* Re-open works cleanly after Close under load. */
    h = vo_call("sceVideoOutOpen", 0xff, 0, 0, 0, 0, 0, 0);
    assert(h == 1);
    assert(vo_call("sceVideoOutRegisterBuffers", h, 0, ADDRS, 2, ATTR, 0, 0) == 0);
    assert(vo_call("sceVideoOutSubmitFlip", h, 0, 1, 7777, 0, 0, 0) == VO_OK);
    assert(vo_call("sceVideoOutClose", h, 0, 0, 0, 0, 0, 0) == VO_OK);

    /* T4091: per-request early flag with two presents in flight (cap changes mid-flight). */
    test_early_notify_per_request();

#if LIFT_EXPERIMENT_ASYNC_EARLY_FLIP
    /* T4172: WaitPreviousFrameAtSubmit(K=2): submits 1 and 2 pass, submit 3 blocks
     * until async_cp_done, and close/reset unblocks cleanly without stale state. */
    {
        uint64_t g_h = vo_call("sceVideoOutOpen", 0xff, 0, 0, 0, 0, 0, 0);
        assert(g_h == 1);
        assert(vo_call("sceVideoOutRegisterBuffers", g_h, 0, ADDRS, 2, ATTR, 0, 0) == 0);

        pthread_mutex_lock(&render_mu);
        hold_render = 1;
        hold_output = 0;
        use_split_complete = 0;
        render_sleep_us = 0;
        before_enter = render_entered;
        pthread_mutex_unlock(&render_mu);

        assert(vo_call("sceVideoOutSubmitFlip", g_h, 0, 1, 800, 0, 0, 0) == VO_OK);
        pthread_mutex_lock(&render_mu);
        while (render_entered == before_enter) pthread_cond_wait(&render_cv, &render_mu);
        pthread_mutex_unlock(&render_mu);

        /* Submits 1 and 2 pass immediately; submit 3 blocks until async_cp_done. */
        lift_videoout_wait_previous_frame_at_submit();
        lift_videoout_wait_previous_frame_at_submit();

        SubmitGateArgs gate1 = {0};
        pthread_t gate1_tid;
        assert(pthread_create(&gate1_tid, NULL, submit_gate_worker, &gate1) == 0);
        while (!atomic_load(&gate1.entered)) usleep(100);
        usleep(10000);
        assert(atomic_load(&gate1.done) == 0);

        pthread_mutex_lock(&render_mu);
        hold_render = 0;
        pthread_cond_broadcast(&render_cv);
        pthread_mutex_unlock(&render_mu);
        assert(pthread_join(gate1_tid, NULL) == 0);
        assert(atomic_load(&gate1.done) == 1);
        assert(vo_call("sceVideoOutSubmitChangeBufferAttribute", g_h, 0, ATTR, 0, 0, 0, 0) == VO_OK);

        /* Clean unblock and state reset on sceVideoOutClose. */
        pthread_mutex_lock(&render_mu);
        hold_render = 1;
        before_enter = render_entered;
        pthread_mutex_unlock(&render_mu);
        assert(vo_call("sceVideoOutSubmitFlip", g_h, 1, 1, 801, 0, 0, 0) == VO_OK);
        pthread_mutex_lock(&render_mu);
        while (render_entered == before_enter) pthread_cond_wait(&render_cv, &render_mu);
        pthread_mutex_unlock(&render_mu);

        lift_videoout_wait_previous_frame_at_submit();
        lift_videoout_wait_previous_frame_at_submit();

        SubmitGateArgs gate2 = {0};
        pthread_t gate2_tid;
        assert(pthread_create(&gate2_tid, NULL, submit_gate_worker, &gate2) == 0);
        while (!atomic_load(&gate2.entered)) usleep(100);
        usleep(10000);
        assert(atomic_load(&gate2.done) == 0);

        CloseArgs cargs = {.handle = g_h, .rc = 0xdeadbeefull};
        pthread_t close_tid;
        assert(pthread_create(&close_tid, NULL, close_worker, &cargs) == 0);
        usleep(5000);
        pthread_mutex_lock(&render_mu);
        hold_render = 0;
        pthread_cond_broadcast(&render_cv);
        pthread_mutex_unlock(&render_mu);
        assert(pthread_join(close_tid, NULL) == 0);
        assert(cargs.rc == VO_OK);
        assert(pthread_join(gate2_tid, NULL) == 0);
        assert(atomic_load(&gate2.done) == 1);

        /* Closed port and freshly reopened port never block on stale target. */
        lift_videoout_wait_previous_frame_at_submit();
        g_h = vo_call("sceVideoOutOpen", 0xff, 0, 0, 0, 0, 0, 0);
        assert(g_h == 1);
        assert(vo_call("sceVideoOutRegisterBuffers", g_h, 0, ADDRS, 2, ATTR, 0, 0) == 0);
        for (int s = 0; s < 5; s++) lift_videoout_wait_previous_frame_at_submit();
        assert(vo_call("sceVideoOutClose", g_h, 0, 0, 0, 0, 0, 0) == VO_OK);
        puts("PASS test_wait_previous_frame_at_submit");
    }
    test_p98_boot_sequence();
#endif

    /* 6. Shutdown close + overlap dump clean. */
    lift_async_present_close();
    assert(lift_async_present_submit(&p, direct_done) == -ECANCELED);

    FILE *f = fopen("/dev/null", "w");
    assert(f);
    assert(lift_overlap_dump(f) == 0);
    fclose(f);
    puts("PASS test_async_overlap");
}

int main(void) {
    guest = calloc(1, 64ull << 20);
    assert(guest);
    if (lift_async_present_enabled()) test_async_overlap();
    else test_off_default();
    free(guest);
    return 0;
}
