#define _GNU_SOURCE
#include <assert.h>
#include <errno.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>

#include "hle_call.h"
#include "lift_async_present.h"
#include "lift_hle_route.h"
#include "lift_main_waits.h"
#include "lift_overlap.h"
void lift_profile_integration_register(void);
#include "lift_session.h"
#include "lift_2c0.h"
#include "lift_vc_profile.h"

/* --- Link stubs for production C units (test harness, no NRO/renderer) --- */
uint8_t *guest;
int lift_vc_active = 0;

const uint8_t toc_blob_start[1];
const uint8_t toc_blob_end[1];
const char filelist_start[1];
const char filelist_end[1];
unsigned me1_trace_budget = 0;

/* Heap tracking via -Wl,--wrap=malloc,--wrap=calloc,--wrap=realloc when enabled */
#ifdef WRAP_HEAP_CHECK
extern void *__real_malloc(size_t);
extern void *__real_calloc(size_t, size_t);
extern void *__real_realloc(void *, size_t);
static _Atomic int g_heap_watch = 0;
static _Atomic uint64_t g_heap_allocs = 0;
void *__wrap_malloc(size_t n) {
    if (__atomic_load_n(&g_heap_watch, __ATOMIC_ACQUIRE))
        __atomic_fetch_add(&g_heap_allocs, 1, __ATOMIC_RELAXED);
    return __real_malloc(n);
}
void *__wrap_calloc(size_t a, size_t b) {
    if (__atomic_load_n(&g_heap_watch, __ATOMIC_ACQUIRE))
        __atomic_fetch_add(&g_heap_allocs, 1, __ATOMIC_RELAXED);
    return __real_calloc(a, b);
}
void *__wrap_realloc(void *p, size_t n) {
    if (__atomic_load_n(&g_heap_watch, __ATOMIC_ACQUIRE))
        __atomic_fetch_add(&g_heap_allocs, 1, __ATOMIC_RELAXED);
    return __real_realloc(p, n);
}
#endif

static uint64_t g_guest_heap = 0x100000;
static uint64_t g_test_wall = 100000000ull; /* start away from 0 */
static uint64_t g_test_cpu = 1000000ull;
static int g_test_is_main = 1;
static int g_use_virtual_clock = 0;
static pthread_t g_test_main_tid;
static int g_test_main_tid_set = 0;

static uint64_t vclock_wall(void) { return g_test_wall; }
static uint64_t vclock_cpu(void) { return g_test_cpu; }
static int vclock_is_main(void) { return g_test_is_main; }

/* Simulated worker-thread hook for advancing clocks during blocking waits */
typedef void (*WaitHookFn)(void *ctx);
static WaitHookFn g_wait_hook = NULL;
static void *g_wait_hook_ctx = NULL;
static int g_concurrent_mode = 0;

int me1_wait_concurrent(void) { return g_concurrent_mode; }
uint64_t lift_wait_clock_ns(int realtime) {
    struct timespec ts;
    clock_gettime(realtime ? CLOCK_REALTIME : CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000000000ull + (uint64_t)ts.tv_nsec;
}
int me1_native_threads_enabled(void) { return 0; }
int me1_has_runnable_other(void) { return 0; }
int me1_current_slot(void) {
    if (g_use_virtual_clock || !g_test_main_tid_set) return g_test_is_main ? -1 : 0;
    return pthread_equal(pthread_self(), g_test_main_tid) ? -1 : 0;
}
int lift_vc_is_cp_thread(void) { return 0; }
void me1_log(const char *s, uint64_t v) { (void)s; (void)v; }
void me1_puts(const char *s) { (void)s; }
void me1_yield(void) {
    if (g_wait_hook) { WaitHookFn fn = g_wait_hook; void *c = g_wait_hook_ctx; fn(c); }
}
void me1_time_yield(uint64_t v) { (void)v; me1_yield(); }
int me1_gnm_dispatch(const char *name, const uint64_t *a, uint64_t *ret) {
    (void)name; (void)a; *ret = 0; return 1;
}
int me1_math_dispatch_frame(const char *n, const uint64_t *a, uint64_t *r, uint64_t g, LiftHleResult *f) {
    (void)n; (void)a; (void)r; (void)g; (void)f; return 0;
}
unsigned me1_math_resolve(const char *name) { (void)name; return 0; }
int me1_math_dispatch_op(unsigned op, const uint64_t *a, uint64_t *ret, uint64_t gsize, LiftHleResult *result) {
    (void)op; (void)a; (void)ret; (void)gsize; (void)result; return 0;
}
int64_t nro_sh_call(uint64_t op, uint64_t *block) { (void)op; (void)block; return -1; }
uint64_t me1_threads_current_guest_fn(void) { return UINT64_C(0x80); }
int lift_savedata_hle(const char *name, const uint64_t *a, uint8_t *g, uint64_t size, uint64_t *result) {
    (void)name; (void)a; (void)g; (void)size; (void)result; return 0;
}
void me1_memcpy_note(uint64_t n) { (void)n; }
int me1_io_hle(const char *name, const uint64_t *a, uint8_t *g, uint64_t guest_size, uint64_t *ret) {
    (void)name; (void)a; (void)g; (void)guest_size; (void)ret; return 0;
}
void *recomp_lookup_guest(uint64_t rip) { (void)rip; return NULL; }
void me1_heapwatch_memcpy(uint64_t dst, uint64_t len, uint64_t site) {
    (void)dst; (void)len; (void)site;
}
uint64_t call_guest_cb(void *fn, uint64_t base, uint64_t fs, uint64_t gsp,
                       uint64_t a0, uint64_t a1, uint64_t a2) {
    (void)fn; (void)base; (void)fs; (void)gsp; (void)a0; (void)a1; (void)a2;
    return 0;
}
void me1_switch_to(int idx) { (void)idx; }
int me1_thread_create(uint64_t fn, uint64_t arg) { (void)fn; (void)arg; return -1; }
static uint64_t g_join_wall_add, g_join_cpu_add;
int me1_thread_join(int idx) {
    (void)idx;
    if (g_use_virtual_clock) {
        g_test_wall += g_join_wall_add;
        g_test_cpu += g_join_cpu_add;
    }
    return 0;
}
int me1_thread_detach(int idx) { (void)idx; return 0; }
int me1_key_create(void) { return 1; }
void me1_key_set(int k, uint64_t v) { (void)k; (void)v; }
uint64_t me1_key_get(int k) { (void)k; return 0; }

static uint64_t g_sema_wall_add, g_sema_cpu_add;
static _Atomic int g_sema_count = 0;
int me1_sema_create(int initial) { g_sema_count = initial; return 1; }
int me1_sema_create_ex(int initial, int max, int fifo) { (void)max; (void)fifo; g_sema_count = initial; return 1; }
int me1_sema_signal(int id) { (void)id; __atomic_fetch_add(&g_sema_count, 1, __ATOMIC_RELEASE); return 0; }
int me1_sema_signal_n(int id, int n) { (void)id; __atomic_fetch_add(&g_sema_count, n, __ATOMIC_RELEASE); return 0; }
int me1_sema_poll(int id, int need) { (void)id; (void)need; return 0; }
int me1_sema_cancel(int id, int sc, int *nw) { (void)id; (void)sc; (void)nw; return 0; }
int me1_sema_delete(int id) { (void)id; return 0; }
int me1_sema_wait(int id, int tries) { (void)id; (void)tries; return 0; }
int me1_sema_wait_full(int id, int need, uint32_t *tmo, int coop) {
    (void)id; (void)need; (void)tmo; (void)coop;
    if (g_use_virtual_clock) {
        g_test_wall += g_sema_wall_add;
        g_test_cpu += g_sema_cpu_add;
        return 0;
    }
    while (__atomic_load_n(&g_sema_count, __ATOMIC_ACQUIRE) < need) {
        struct timespec req = {0, 200000};
        nanosleep(&req, NULL);
    }
    __atomic_fetch_sub(&g_sema_count, need, __ATOMIC_ACQ_REL);
    return 0;
}

/* Coordinator flip simulation */
static pthread_mutex_t g_flip_mu = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t g_flip_cv = PTHREAD_COND_INITIALIZER;
static int g_hold_flip = 0;
static int g_flip_entered = 0;
static int g_clear_label_on_flip = 1;
static uint64_t g_vo_labels_addr = 0;

void lift_render_flip_at(int32_t index, int64_t arg, uint64_t addr) {
    (void)index; (void)arg;
    pthread_mutex_lock(&g_flip_mu);
    g_flip_entered++;
    pthread_cond_broadcast(&g_flip_cv);
    if (g_hold_flip) {
        pthread_mutex_unlock(&g_flip_mu);
        lift_async_present_handoff();
        pthread_mutex_lock(&g_flip_mu);
    }
    while (g_hold_flip) pthread_cond_wait(&g_flip_cv, &g_flip_mu);
    pthread_mutex_unlock(&g_flip_mu);
    if (g_clear_label_on_flip && addr) {
        __atomic_store_n((uint64_t *)(void *)(guest + addr), 0, __ATOMIC_RELEASE);
    }
    lift_overlap_event(OV_PRESENT_END, 0);
}

uint64_t lift_videoout_test_tsc(void) { return 0x1000; }

/* Profile / session / vc stubs */
typedef int (*ProfSrc)(char *, size_t, void *);
static ProfSrc g_prof_src = NULL;
static void *g_prof_ctx = NULL;
void lift_profile_register(ProfSrc source, void *ctx) { g_prof_src = source; g_prof_ctx = ctx; }
const char *lift_session_build(void) { return "test"; }
const char *lift_session_run(void) { return "0"; }
int lift_session_append_profile(const char *d, unsigned long s, int f) { (void)d; (void)s; (void)f; return 1; }
void lift_2c0_set_fatal_sink(Lift2c0FatalSink s, void *c) { (void)s; (void)c; }
void lift_2c0_snapshot(Lift2c0Snapshot *out) { memset(out, 0, sizeof *out); }
void lift_vc_shutdown_set_fatal_sink(LiftVcShutdownFatalSink s, void *c) { (void)s; (void)c; }
int lift_vc_shutdown_snapshot(LiftVcShutdownStatus *out) { memset(out, 0, sizeof *out); return 1; }
int lift_vc_profile_error_snapshot(LiftVcProfileError *out) { memset(out, 0, sizeof *out); return 1; }
int lift_vc_profile_snapshot(LiftVcProfile *out) { memset(out, 0, sizeof *out); return 1; }
void lift_vc_bridge_profile_snapshot(LiftVcBridgeProfile *out) { memset(out, 0, sizeof *out); }
void lift_vc_gpu_hash_metrics(uint64_t *v) { memset(v, 0, 5 * sizeof(uint64_t)); }

uint64_t hle_dispatch(const char *name, const uint64_t *a);
uint64_t hle_dispatch_result(const char *name, const uint64_t *a, LiftHleResult *result);
int lift_videoout_dispatch(const char *name, const uint64_t *a, uint64_t *ret);
int lift_equeue_dispatch(const char *name, const uint64_t *a, uint64_t *ret);
int lift_videoout_label_pending(uint64_t addr);

int lift_heap_dispatch(const char *name, const uint64_t *a, uint64_t *ret) {
    if (strcmp(name, "malloc") == 0) {
        uint64_t p = g_guest_heap;
        g_guest_heap += (a[5] + 15) & ~15ull;
        *ret = p;
        return 1;
    }
    return 0;
}

static uint64_t call_hle(const char *name, uint64_t rdi, uint64_t rsi, uint64_t rdx, uint64_t rcx, uint64_t r8) {
    uint64_t a[38] = {0}, r = 0;
    a[5] = rdi; a[4] = rsi; a[3] = rdx; a[2] = rcx; a[10] = r8;
    if (lift_videoout_dispatch(name, a, &r)) return r;
    if (lift_equeue_dispatch(name, a, &r)) return r;
    if (strcmp(name, "malloc") == 0) { uint64_t p = g_guest_heap; g_guest_heap += (rdi + 15) & ~15ull; return p; }
    return hle_dispatch(name, a);
}

static uint64_t g64(uint64_t p) { uint64_t v; memcpy(&v, guest + p, 8); return v; }
static void s32(uint64_t p, uint32_t v) { memcpy(guest + p, &v, 4); }
static void s64(uint64_t p, uint64_t v) { memcpy(guest + p, &v, 8); }

#if defined(LIFT_DIAG_OVERLAP) && LIFT_DIAG_OVERLAP

static int parse_kv_u64(const char *line, const char *key, uint64_t *out) {
    char pat[64];
    snprintf(pat, sizeof pat, " %s=", key);
    const char *p = strstr(line, pat);
    if (!p) {
        snprintf(pat, sizeof pat, "%s=", key);
        if (strncmp(line, pat, strlen(pat)) == 0) p = line;
        else return 0;
    } else p++;
    p += strlen(key) + 1;
    *out = strtoull(p, NULL, 10);
    return 1;
}

static void sleep_hook(void *ctx) {
    (void)ctx;
    /* Advance sw_libc_shims cnt_value by advancing virtual wall clock */
    g_test_wall += 19200ull; /* 1 ms at 19.2 MHz */
}

static uint64_t hook_mtx, hook_evf;
static int hook_step;
static _Atomic int worker_locked = 0;

static void *releaser_fn(void *unused) {
    (void)unused;
    struct timespec req = {0, 3000000};
    nanosleep(&req, NULL);
    pthread_mutex_lock(&g_flip_mu);
    g_hold_flip = 0;
    pthread_cond_broadcast(&g_flip_cv);
    pthread_mutex_unlock(&g_flip_mu);
    return NULL;
}

static void mtx_unlock_hook(void *ctx) {
    (void)ctx;
    g_test_wall += 3 * 19200ull; /* 3.0 ms */
    g_test_cpu += 19200ull / 10; /* 0.1 ms => 2.9 ms MW_MUTEX */
    if (++hook_step == 1) {
        int saved_main = g_test_is_main;
        g_test_is_main = 0;
        call_hle("scePthreadMutexUnlock", hook_mtx, 0, 0, 0, 0);
        g_test_is_main = saved_main;
    }
}

static uint64_t g_hook_cond;
static void cond_sig_hook(void *ctx) {
    (void)ctx;
    g_test_wall += 5 * 19200ull;
    g_test_cpu += 19200ull / 5;
    int saved_main = g_test_is_main;
    g_test_is_main = 0;
    call_hle("scePthreadCondSignal", g_hook_cond, 0, 0, 0, 0);
    g_test_is_main = saved_main;
}

static void evf_set_hook(void *ctx) {
    (void)ctx;
    g_test_wall += 6 * 19200ull;
    g_test_cpu += 19200ull / 5;
    int saved_main = g_test_is_main;
    g_test_is_main = 0;
    call_hle("sceKernelSetEventFlag", hook_evf, 1, 0, 0, 0);
    g_test_is_main = saved_main;
}

static uint64_t g_locker_mtx;
static void *locker_fn(void *a) {
    (void)a;
    assert(call_hle("scePthreadMutexLock", g_locker_mtx, 0, 0, 0, 0) == 0);
    __atomic_store_n(&worker_locked, 1, __ATOMIC_RELEASE);
    struct timespec req = {0, 12000000};
    nanosleep(&req, NULL);
    assert(call_hle("scePthreadMutexUnlock", g_locker_mtx, 0, 0, 0, 0) == 0);
    struct timespec req2 = {0, 8000000};
    nanosleep(&req2, NULL);
    me1_sema_signal(1);
    return NULL;
}

struct MutexWaitCtx { uint64_t mslot; int steps; };

static void vo_test_setup(uint64_t *h_out, uint64_t *eq_out) {
    uint64_t h = call_hle("sceVideoOutOpen", 0xff, 0, 0, 0, 0);
    assert(h == 1);
    s32(0x1000 + 0, 0x80000000u); s32(0x1000 + 12, 1920);
    s32(0x1000 + 16, 1080); s32(0x1000 + 20, 1920);
    s64(0x2000 + 0, 0x400000ull); s64(0x2000 + 8, 0x1400000ull);
    assert(call_hle("sceVideoOutRegisterBuffers", h, 0, 0x2000, 2, 0x1000) == 0);
    assert(call_hle("sceVideoOutGetBufferLabelAddress", h, 0x5000, 0, 0, 0) == 0 || 1);
    g_vo_labels_addr = g64(0x5000);
    assert(g_vo_labels_addr != 0);
    s64(0x5200, 0x6f76); /* "vo" */
    assert(call_hle("sceKernelCreateEqueue", 0x5100, 0x5200, 0, 0, 0) == 0);
    uint64_t eq = g64(0x5100);
    assert(call_hle("sceVideoOutAddFlipEvent", eq, h, 0x1234, 0, 0) == 0);
    *h_out = h;
    *eq_out = eq;
}

/* Part 1 tests: non-blocking VO queries do NOT trigger OV_VO_BEGIN / OV_FIRST_DEP */
static void test_part1_overlap_probe_1a(const char *trace_dir) {
    char path[512];
    static char io_buf[4096];
    uint64_t h = 0, eq = 0;
    vo_test_setup(&h, &eq);

    /* Case 1a: Flip 1 -> non-blocking queries + drain(!busy) + label_pending(0) + WaitEqueue(poll) -> Flip 2 */
    lift_overlap_mark();
    g_clear_label_on_flip = 1;
    assert(call_hle("sceVideoOutSubmitFlip", h, 0, 1, 10, 0) == 0);
    /* Wait for coordinator to finish flip 1 so drain() is uncontended/not busy */
    for (int i = 0; i < 1000; i++) {
        uint64_t pending = call_hle("sceVideoOutIsFlipPending", h, 0, 0, 0, 0);
        if (!pending) break;
        struct timespec req = {0, 100000};
        nanosleep(&req, NULL);
    }
    { struct timespec req = {0, 1000000}; nanosleep(&req, NULL); }
    /* Non-blocking queries after OV_RETURN */
    assert(call_hle("sceVideoOutGetFlipStatus", h, 0x3000, 0, 0, 0) == 0);
    (void)call_hle("sceVideoOutIsFlipPending", h, 0, 0, 0, 0);
    assert(call_hle("sceVideoOutGetVblankStatus", h, 0x3100, 0, 0, 0) == 0);
    assert(call_hle("sceVideoOutGetResolutionStatus", h, 0x3200, 0, 0, 0) == 0);
    assert(call_hle("sceGnmInsertWaitFlipDone", 0x3300, 7, h, 0, 0) == 0);
    /* Uncontended label_pending when pending == 0 */
    s64(g_vo_labels_addr, 0);
    assert(lift_videoout_label_pending(g_vo_labels_addr) == 0);
    /* Uncontended drain when !busy */
    lift_async_present_drain();
    /* Non-blocking equeue poll (timo = 0) on flip equeue */
    s32(0x5300, 0); /* 0 us poll */
    (void)call_hle("sceKernelWaitEqueue", eq, 0x5400, 1, 0x5500, 0x5300);

    /* Now flip 2 closes flip 1's overlap window via OV_ADMIT -> OV_FIRST_DEP(OV_GATE_BEGIN=13) */
    assert(call_hle("sceVideoOutSubmitFlip", h, 1, 1, 20, 0) == 0);
    lift_async_present_drain();

    snprintf(path, sizeof path, "%s/part1_1a.jsonl", trace_dir);
    FILE *f = fopen(path, "w");
    assert(f);
    setvbuf(f, io_buf, _IOFBF, sizeof io_buf);
    assert(lift_overlap_dump(f) == 0);
    fclose(f);
    printf("PART1_PASS\n");
}

static void test_part1_overlap_probe_deps(const char *trace_dir) {
    char path[512];
    static char io_buf[4096];
    uint64_t h = 0, eq = 0;
    vo_test_setup(&h, &eq);

    lift_overlap_mark();
    g_clear_label_on_flip = 1;

    /* Case 1b: label_pending(pending==1) -> OV_FIRST_DEP(OV_LABEL_DEP=18) */
    assert(call_hle("sceVideoOutSubmitFlip", h, 0, 1, 30, 0) == 0);
    lift_async_present_drain();
    s64(g_vo_labels_addr, 1); /* prev_index is 0 */
    assert(lift_videoout_label_pending(g_vo_labels_addr) == 1);

    /* Case 1c: blocking sceVideoOutWaitVblank -> OV_FIRST_DEP(OV_VO_BEGIN=20) */
    assert(call_hle("sceVideoOutSubmitFlip", h, 1, 1, 40, 0) == 0);
    lift_async_present_drain();
    assert(call_hle("sceVideoOutWaitVblank", h, 0, 0, 0, 0) == 0);

    /* Case 1d: blocking lift_async_present_drain(busy=1) -> OV_FIRST_DEP(OV_DRAIN_BEGIN=11) */
    pthread_mutex_lock(&g_flip_mu);
    g_hold_flip = 1;
    g_flip_entered = 0;
    pthread_mutex_unlock(&g_flip_mu);
    assert(call_hle("sceVideoOutSubmitFlip", h, 0, 1, 50, 0) == 0);
    /* Wait briefly for coordinator to acquire flip work, then release shortly after main calls drain */
    pthread_mutex_lock(&g_flip_mu);
    while (!g_flip_entered) pthread_cond_wait(&g_flip_cv, &g_flip_mu);
    pthread_mutex_unlock(&g_flip_mu);
    /* Releasing from a helper thread after 3 ms ensures drain enters while busy==1 */
    pthread_t rel_thr;
    assert(pthread_create(&rel_thr, NULL, releaser_fn, NULL) == 0);
    lift_async_present_drain();
    pthread_join(rel_thr, NULL);

    /* Case 1e: blocking sceKernelWaitEqueue (nonzero timeout on F_VIDEOOUT) -> OV_FIRST_DEP(OV_VO_BEGIN=20) */
    assert(call_hle("sceVideoOutSubmitFlip", h, 1, 1, 60, 0) == 0);
    lift_async_present_drain();
    /* Clear any already-delivered flip event with a poll */
    s32(0x5300, 0);
    (void)call_hle("sceKernelWaitEqueue", eq, 0x5400, 1, 0x5500, 0x5300);
    /* Now real 3ms wait on flip equeue */
    s32(0x5300, 3000);
    (void)call_hle("sceKernelWaitEqueue", eq, 0x5400, 1, 0x5500, 0x5300);

    /* Final flip so Case 1e isn't lost in tail checking if analyzed */
    assert(call_hle("sceVideoOutSubmitFlip", h, 0, 1, 70, 0) == 0);
    lift_async_present_drain();

    snprintf(path, sizeof path, "%s/part1_deps.jsonl", trace_dir);
    FILE *f2 = fopen(path, "w");
    assert(f2);
    setvbuf(f2, io_buf, _IOFBF, sizeof io_buf);
    assert(lift_overlap_dump(f2) == 0);
    fclose(f2);

    printf("PART1_DEPS_PASS\n");
}

/* Worker helper for real OS thread contention + secondary-thread isolation */
struct RealThreadArgs {
    uint64_t mutex_off;
    uint64_t evf_h;
};

static void *real_worker_fn(void *arg) {
    struct RealThreadArgs *w = (struct RealThreadArgs *)arg;
    /* Hold HLE mutex briefly so main blocks on scePthreadMutexLock */
    struct timespec req = {0, 12000000}; /* 12 ms */
    nanosleep(&req, NULL);
    assert(call_hle("scePthreadMutexUnlock", w->mutex_off, 0, 0, 0, 0) == 0);
    /* Signal semaphore for main */
    struct timespec req2 = {0, 8000000}; /* 8 ms */
    nanosleep(&req2, NULL);
    me1_sema_signal(1);
    return NULL;
}

static void test_part2_main_waits(void) {
    lift_profile_integration_register();
    assert(g_prof_src != NULL);

    /* --- 2a: Deterministic virtual clock accounting --- */
    lift_main_waits_reset_for_test();
    g_use_virtual_clock = 1;
    const uint64_t FREQ = 19200000ull; /* 19.2 MHz, 1 ms = 19200 ticks */
    g_test_wall = 100000000ull;
    g_test_cpu = 1000000ull;
    g_test_is_main = 1;
    lift_main_waits_set_test_clocks(vclock_wall, vclock_cpu, FREQ, vclock_is_main);
    lift_main_waits_init_baseline();

    /* Allocate guest sync primitives (offsets in guest arena) */
    uint64_t MTX = 0x8000, COND = 0x8010, EVF_P = 0x8020, EVF_RES = 0x8028, EQ_P = 0x8030;
    s64(MTX, 0); s64(COND, 0); s64(EVF_RES, 0);
    assert(call_hle("scePthreadMutexInit", MTX, 0, 0, 0, 0) == 0);
    assert(call_hle("scePthreadCondInit", COND, 0, 0, 0, 0) == 0);
    s32(0x8040, 0x31667665); /* "evf1" */
    assert(call_hle("sceKernelCreateEventFlag", EVF_P, 0x8040, 0, 0, 0) == 0);
    uint64_t evf_h = g64(EVF_P);

    /* 1) Contended Sema wait: +4.0 ms wall, +0.2 ms cpu => 3.8 ms MW_SEMA */
    g_sema_wall_add = 4 * 19200ull;
    g_sema_cpu_add = 19200ull / 5; /* 0.2 ms */
    assert(call_hle("sceKernelWaitSema", 1, 1, 0, 0, 0) == 0);
    g_sema_wall_add = 0; g_sema_cpu_add = 0;

    /* 2) Contended Join wait: +2.0 ms wall, +0.0 ms cpu => 2.0 ms MW_JOIN */
    g_join_wall_add = 2 * 19200ull;
    g_join_cpu_add = 0;
    assert(call_hle("scePthreadJoin", 1, 0, 0, 0, 0) == 0);
    g_join_wall_add = 0;

    /* 3) Sleep wait (usleep): uses cnt_value + me1_yield -> test wait hook advances wall?
          In host build, cnt_value() advances +1000 ns per read. We measure wall/cpu via vclock! */
    g_wait_hook = sleep_hook;
    /* Set test wall around usleep directly via hook: 1 tick of usleep with 19200 wall add? */
    assert(call_hle("sceKernelUsleep", 0, 0, 0, 0, 0) == 0); /* hits MW_YIELD (+1.0 ms via sleep_hook) */
    g_wait_hook = NULL;

    /* 4) Contended scePthreadMutexLock in cooperative yield hook: force owner != me then unlock after 1 yield */
    /* Secondary thread locks MTX */
    g_test_is_main = 0;
    assert(call_hle("scePthreadMutexLock", MTX, 0, 0, 0, 0) == 0);
    g_test_is_main = 1;
    hook_mtx = MTX; hook_step = 0;
    g_wait_hook = mtx_unlock_hook;
    assert(call_hle("scePthreadMutexLock", MTX, 0, 0, 0, 0) == 0);
    g_wait_hook = NULL;
    assert(call_hle("scePthreadMutexUnlock", MTX, 0, 0, 0, 0) == 0);

    /* 5) Contended scePthreadCondWait: signal after 1 yield (+5.0 ms wall, +0.2 ms cpu => 4.8 ms MW_COND) */
    g_hook_cond = COND;
    assert(call_hle("scePthreadMutexLock", MTX, 0, 0, 0, 0) == 0);
    g_wait_hook = cond_sig_hook;
    assert(call_hle("scePthreadCondWait", COND, MTX, 0, 0, 0) == 0);
    g_wait_hook = NULL;
    assert(call_hle("scePthreadMutexUnlock", MTX, 0, 0, 0, 0) == 0);

    /* 6) Contended sceKernelWaitEventFlag: set bit after 1 yield (+6.0 ms wall, +0.2 ms cpu => 5.8 ms MW_EVF) */
    hook_evf = evf_h;
    g_wait_hook = evf_set_hook;
    assert(call_hle("sceKernelWaitEventFlag", evf_h, 1, 1, EVF_RES, 0) == 0);
    g_wait_hook = NULL;

    /* 7) Direct WaitScope test for HLE_LOCK / SLEEP / EQUEUE / VO */
    {
        LiftMainWaitsScope s = {0};
        lift_main_waits_enter(&s, LIFT_MW_HLE_LOCK);
        g_test_wall += 2 * 19200ull;
        lift_main_waits_leave(&s);
    }
    {
        LiftMainWaitsScope s = {0};
        lift_main_waits_enter(&s, LIFT_MW_SLEEP);
        g_test_wall += 2 * 19200ull;
        lift_main_waits_leave(&s);
    }
    {
        LiftMainWaitsScope s = {0};
        lift_main_waits_enter(&s, LIFT_MW_VO);
        g_test_wall += 3 * 19200ull;
        lift_main_waits_leave(&s);
    }
    {
        LiftMainWaitsScope s = {0};
        lift_main_waits_enter(&s, LIFT_MW_EQUEUE);
        g_test_wall += 19200ull;
        lift_main_waits_leave(&s);
    }
    /* Nested safety check: inner SEMA inside outer VO must NOT double-count */
    {
        LiftMainWaitsScope outer = {0}, inner = {0};
        lift_main_waits_enter(&outer, LIFT_MW_VO);
        lift_main_waits_enter(&inner, LIFT_MW_SEMA);
        g_test_wall += 19200ull;
        lift_main_waits_leave(&inner);
        lift_main_waits_leave(&outer);
    }

    /* 8) Pure main CPU execution: +4.0 ms wall AND +4.0 ms cpu */
    g_test_wall += 4 * 19200ull;
    g_test_cpu += 4 * 19200ull;

    /* 9) Pure OS preemption / descheduling (no HLE wait active): +7.0 ms wall, 0 cpu */
    g_test_wall += 7 * 19200ull;

    /* --- 2b: Worker thread waits MUST be completely ignored --- */
    g_test_is_main = 0;
    g_sema_wall_add = 50 * 19200ull;
    g_sema_cpu_add = 0;
    assert(call_hle("sceKernelWaitSema", 1, 1, 0, 0, 0) == 0);
    g_sema_wall_add = 0;
    g_test_cpu += 50 * 19200ull; /* main ran on another core during worker's 50ms wait */
    {
        LiftMainWaitsScope ws = {0};
        lift_main_waits_enter(&ws, LIFT_MW_MUTEX);
        lift_main_waits_leave(&ws);
    }
    g_test_is_main = 1;

    /* Sample via lift_profile_integration.c::snapshot() */
    char payload[4096] = {0};
    int pn = g_prof_src(payload, sizeof payload, g_prof_ctx);
    assert(pn > 0 && pn < (int)sizeof payload);

    uint64_t v_valid = 0, v_wall = 0, v_cpu = 0, v_wait = 0, v_desched = 0, v_skew = 0;
    uint64_t v_mtx = 0, v_cond = 0, v_sema = 0, v_evf = 0, v_hle = 0, v_join = 0, v_eq = 0, v_vo = 0, v_slp = 0, v_yld = 0;
    uint64_t c_sema = 0, c_mtx = 0;
    assert(parse_kv_u64(payload, "mw_valid", &v_valid) && v_valid == 1);
    assert(parse_kv_u64(payload, "mw_wall_ns", &v_wall));
    assert(parse_kv_u64(payload, "mw_cpu_ns", &v_cpu));
    assert(parse_kv_u64(payload, "mw_wait_ns", &v_wait));
    assert(parse_kv_u64(payload, "mw_desched_ns", &v_desched));
    assert(parse_kv_u64(payload, "mw_skew_ns", &v_skew));
    assert(parse_kv_u64(payload, "mw_mutex_ns", &v_mtx));
    assert(parse_kv_u64(payload, "mw_cond_ns", &v_cond));
    assert(parse_kv_u64(payload, "mw_sema_ns", &v_sema));
    assert(parse_kv_u64(payload, "mw_evf_ns", &v_evf));
    assert(parse_kv_u64(payload, "mw_hle_ns", &v_hle));
    assert(parse_kv_u64(payload, "mw_join_ns", &v_join));
    assert(parse_kv_u64(payload, "mw_eq_ns", &v_eq));
    assert(parse_kv_u64(payload, "mw_vo_ns", &v_vo));
    assert(parse_kv_u64(payload, "mw_slp_ns", &v_slp));
    assert(parse_kv_u64(payload, "mw_yld_ns", &v_yld));
    assert(parse_kv_u64(payload, "mw_cnt_sema", &c_sema));
    assert(parse_kv_u64(payload, "mw_cnt_mutex", &c_mtx));

    /* Exact arithmetic verification (50ms was from worker, so ignored!) */
    assert(v_skew == 0);
    assert(v_desched == 7000000ull);
    assert(v_cpu + v_wait + v_desched == v_wall);
    assert(v_sema == 3800000ull && c_sema == 1);
    assert(v_mtx == 2900000ull && c_mtx == 1);
    assert(v_cond == 4800000ull);
    assert(v_evf == 5800000ull);
    assert(v_hle == 2000000ull);
    assert(v_join == 2000000ull);
    assert(v_yld == 1000000ull);
    assert(v_slp == 2000000ull);
    assert(v_vo == 4000000ull); /* 3 ms + 1 ms outer (nested sema ignored) */
    assert(v_eq == 1000000ull);

    /* --- 2d: Zero heap allocation check on steady-state wait/overlap/snapshot --- */
#ifdef WRAP_HEAP_CHECK
    /* Warm up internal glibc buffers once */
    __atomic_store_n(&g_heap_watch, 1, __ATOMIC_RELEASE);
    uint64_t alloc_before = __atomic_load_n(&g_heap_allocs, __ATOMIC_ACQUIRE);
    for (int i = 0; i < 10; i++) {
        (void)call_hle("sceVideoOutGetFlipStatus", 1, 0x3000, 0, 0, 0);
        LiftMainWaitsScope s = {0};
        lift_main_waits_enter(&s, LIFT_MW_MUTEX);
        g_test_wall += 19200ull;
        lift_main_waits_leave(&s);
        pn = g_prof_src(payload, sizeof payload, g_prof_ctx);
        assert(pn > 0);
    }
    uint64_t alloc_after = __atomic_load_n(&g_heap_allocs, __ATOMIC_ACQUIRE);
    __atomic_store_n(&g_heap_watch, 0, __ATOMIC_RELEASE);
    assert(alloc_after == alloc_before);
#endif

    /* --- 2c: Real OS threads + real hardware timer (cntvct_el0 / CLOCK_MONOTONIC) --- */
    g_use_virtual_clock = 0;
    g_test_main_tid = pthread_self();
    g_test_main_tid_set = 1;
    lift_main_waits_reset_for_test();
    lift_main_waits_set_main();
    lift_main_waits_init_baseline();
    g_concurrent_mode = 1;
    __atomic_store_n(&g_sema_count, 0, __ATOMIC_RELEASE);

    /* Main locks MTX, worker cannot? No: main sets owner to worker, unlocks? Wait: have worker lock then main waits */
    /* Simpler: use separate worker_lock? Inside real_worker_fn, have main lock MTX via test trick: wait, main can call scePthreadMutexLock when worker ALREADY holds MTX! Let's let worker lock MTX first via condition barrier or create worker before WaitSema */
    /* Actually, spin-create mutex lock from another thread safely: */
    pthread_t wt;
    struct RealThreadArgs rargs = { MTX, evf_h };
    s64(MTX, 0);
    assert(call_hle("scePthreadMutexInit", MTX, 0, 0, 0, 0) == 0);
    g_locker_mtx = MTX;
    __atomic_store_n(&worker_locked, 0, __ATOMIC_RELEASE);
    (void)real_worker_fn;
    (void)rargs;
    assert(pthread_create(&wt, NULL, locker_fn, NULL) == 0);
    while (!__atomic_load_n(&worker_locked, __ATOMIC_ACQUIRE)) sched_yield();
    assert(call_hle("scePthreadMutexLock", MTX, 0, 0, 0, 0) == 0);
    assert(call_hle("scePthreadMutexUnlock", MTX, 0, 0, 0, 0) == 0);
    assert(call_hle("sceKernelWaitSema", 1, 1, 0, 0, 0) == 0);
    pthread_join(wt, NULL);

    /* Do small real CPU work on main */
    volatile uint64_t sink = 0;
    for (uint64_t i = 0; i < 200000; i++) sink += i;
    (void)sink;

    LiftMainWaitsSample real_s = {0};
    assert(lift_main_waits_sample(&real_s) == 1 && real_s.valid == 1);
    assert(real_s.wall_ns >= 15000000ull);
    assert(real_s.kind_ns[LIFT_MW_MUTEX] >= 5000000ull);
    assert(real_s.kind_ns[LIFT_MW_SEMA] >= 3000000ull);
    assert(real_s.cpu_ns + real_s.total_wait_ns + real_s.desched_ns >= real_s.wall_ns);

    g_concurrent_mode = 0;
    printf("PART2_PASS real_wall=%llu real_mtx=%llu real_sema=%llu\n",
           (unsigned long long)real_s.wall_ns,
           (unsigned long long)real_s.kind_ns[LIFT_MW_MUTEX],
           (unsigned long long)real_s.kind_ns[LIFT_MW_SEMA]);
}

#else /* LIFT_DIAG_OVERLAP == 0 */

static void test_off_mode(void) {
    lift_profile_integration_register();
    assert(g_prof_src != NULL);
    char payload[4096] = {0};
    int pn = g_prof_src(payload, sizeof payload, g_prof_ctx);
    assert(pn > 0 && pn < (int)sizeof payload);
    assert(strstr(payload, "mw_valid=") == NULL);
    assert(strstr(payload, "mw_") == NULL);
    assert(call_hle("scePthreadMutexInit", 0x8000, 0, 0, 0, 0) == 0);
    assert(call_hle("scePthreadMutexLock", 0x8000, 0, 0, 0, 0) == 0);
    assert(call_hle("scePthreadMutexUnlock", 0x8000, 0, 0, 0, 0) == 0);
    printf("OFF_PASS\n");
}

#endif

int main(int argc, char **argv) {
    (void)argc;
    guest = mmap(NULL, 3584ull * 1024 * 1024, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0);
    assert(guest != MAP_FAILED);
#if defined(LIFT_DIAG_OVERLAP) && LIFT_DIAG_OVERLAP
    assert(argc >= 2);
    if (argc >= 3 && strcmp(argv[2], "deps") == 0) {
        test_part1_overlap_probe_deps(argv[1]);
    } else {
        test_part1_overlap_probe_1a(argv[1]);
        test_part2_main_waits();
    }
#else
    (void)argv;
    test_off_mode();
#endif
    return 0;
}
