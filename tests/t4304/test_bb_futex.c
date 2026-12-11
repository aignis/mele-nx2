#define _POSIX_C_SOURCE 200809L
#include <assert.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <time.h>

/* Test runtime interfaces implemented by sw_libc_shims125.c */
uint64_t hle_dispatch(const char *name, const uint64_t *args);

/* Runtime hooks required by sw_libc_shims125.c under -DME1_SERVICE_TEST */
static uint8_t test_guest_mem[4096];
uint8_t *guest = test_guest_mem;
const uint8_t toc_blob_start[8] = "ORBIS\0\0";
const uint8_t toc_blob_end[1] = {0};
const char filelist_start[1] = {0};
const char filelist_end[1] = {0};
unsigned me1_trace_budget = 0;

static _Atomic int next_slot = 1;
static __thread int tls_slot = -1;
static _Atomic int leaving_flag = 0;
static void (*registered_waker)(void) = NULL;

int me1_current_slot(void) {
    if (tls_slot < 0) tls_slot = atomic_fetch_add(&next_slot, 1);
    return tls_slot;
}
void me1_log(const char *s, uint64_t v) { (void)s; (void)v; }
void me1_puts(const char *s) { (void)s; }
void me1_yield(void) { sched_yield(); }
int me1_math_dispatch_frame(const char *n, const uint64_t *a, uint64_t *r, uint64_t g, void *f) {
    (void)n; (void)a; (void)r; (void)g; (void)f;
    return 0;
}
int me1_math_dispatch_op(uint32_t op, const uint64_t *a, uint64_t *out, uint64_t g, void *r) {
    (void)op; (void)a; (void)out; (void)g; (void)r;
    return 0;
}
uint32_t me1_math_resolve(const char *n) { (void)n; return 0; }
int me1_thread_create(uint64_t fn, uint64_t arg) { (void)fn; (void)arg; return -1; }
int me1_thread_join(int idx) { (void)idx; return 0; }
int me1_thread_detach(int idx) { (void)idx; return 0; }
void me1_switch_to(int idx) { (void)idx; }
int me1_key_create(void) { return 0; }
void me1_key_set(int key, uint64_t value) { (void)key; (void)value; }
uint64_t me1_key_get(int key) { (void)key; return 0; }
int me1_sema_create(int initial) { (void)initial; return 0; }
int me1_sema_signal(int id) { (void)id; return 0; }
int me1_sema_wait(int id, int tries) { (void)id; (void)tries; return 0; }
int me1_wait_concurrent(void) { return 1; }
uint64_t lift_wait_clock_ns(int clk) {
    (void)clk;
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000000000ull + (uint64_t)ts.tv_nsec;
}
void me1_time_yield(uint64_t v) { (void)v; sched_yield(); }
void me1_memcpy_note(uint64_t dst, uint64_t src, uint64_t n) { (void)dst; (void)src; (void)n; }
uint64_t me1_threads_current_guest_fn(void) { return 0; }
int nro_sh_call(const char *n, const uint64_t *a, uint64_t *r) { (void)n; (void)a; (void)r; return 0; }
int lift_savedata_hle(const char *n, const uint64_t *a, uint64_t *r) { (void)n; (void)a; (void)r; return 0; }
int me1_io_hle(const char *n, const uint64_t *a, uint64_t *r) { (void)n; (void)a; (void)r; return 0; }
int lift_leaving(void) { return atomic_load(&leaving_flag); }
void lift_leave_add_waker(void (*fn)(void)) { registered_waker = fn; }

static uint64_t call3(const char *fn, uint64_t rdi, uint64_t rsi, uint64_t rdx) {
    uint64_t a[16] = {0};
    a[5] = rdi;
    a[4] = rsi;
    a[3] = rdx;
    return hle_dispatch(fn, a);
}

/* ---- Test 1: Mutex contention (fast path + slow path interop) ---------------- */
enum { MTX_THREADS = 6, MTX_ITERS = 4000 };
static const uint64_t G_MTX = 0x100;
static const uint64_t G_MTX_STATIC = 0x108;
static uint64_t shared_counter[2];

static void *mtx_worker(void *arg) {
    int id = *(int *)arg;
    (void)me1_current_slot();
    for (int i = 0; i < MTX_ITERS; i++) {
        int idx = i & 1;
        uint64_t m = idx ? G_MTX : G_MTX_STATIC;
        assert(call3("pthread_mutex_lock", m, 0, 0) == 0);
        if ((i & 31) == 0) {
            /* Recursive lock + unlock under contention */
            assert(call3("pthread_mutex_trylock", m, 0, 0) == 0);
            assert(call3("pthread_mutex_unlock", m, 0, 0) == 0);
        }
        uint64_t v = shared_counter[idx];
        if (((i + id) & 63) == 0) sched_yield();
        shared_counter[idx] = v + 1;
        assert(call3("pthread_mutex_unlock", m, 0, 0) == 0);
    }
    return NULL;
}

static void test_mutex_contention(void) {
    assert(call3("pthread_mutex_init", G_MTX, 0, 0) == 0);
    pthread_t th[MTX_THREADS];
    int ids[MTX_THREADS];
    shared_counter[0] = 0;
    shared_counter[1] = 0;
    for (int i = 0; i < MTX_THREADS; i++) {
        ids[i] = i;
        assert(pthread_create(&th[i], NULL, mtx_worker, &ids[i]) == 0);
    }
    for (int i = 0; i < MTX_THREADS; i++) assert(pthread_join(th[i], NULL) == 0);
    assert(shared_counter[0] == (uint64_t)MTX_THREADS * (MTX_ITERS / 2));
    assert(shared_counter[1] == (uint64_t)MTX_THREADS * (MTX_ITERS / 2));
    assert(call3("pthread_mutex_destroy", G_MTX, 0, 0) == 0);
}

/* ---- Test 2: CondSignal ping-pong + Signal/Broadcast with 0 waiters --------- */
static const uint64_t G_COND_PP = 0x110;
static const uint64_t G_MTX_PP = 0x118;
static int pp_state = 0;
static int pp_sum = 0;

static void *pp_consumer(void *arg) {
    (void)arg;
    (void)me1_current_slot();
    assert(call3("pthread_mutex_lock", G_MTX_PP, 0, 0) == 0);
    for (int iter = 1; iter <= 200; iter++) {
        while (pp_state != 1) {
            assert(call3("pthread_cond_wait", G_COND_PP, G_MTX_PP, 0) == 0);
        }
        pp_sum += iter;
        pp_state = 0;
        assert(call3("pthread_cond_signal", G_COND_PP, 0, 0) == 0);
    }
    assert(call3("pthread_mutex_unlock", G_MTX_PP, 0, 0) == 0);
    return NULL;
}

static void test_cond_signal(void) {
    assert(call3("scePthreadCondInit", G_COND_PP, 0, 0) == 0);
    assert(call3("scePthreadMutexInit", G_MTX_PP, 0, 0) == 0);
    /* Signal and broadcast with 0 waiters must succeed cleanly without deadlock/crash */
    assert(call3("scePthreadCondSignal", G_COND_PP, 0, 0) == 0);
    assert(call3("scePthreadCondBroadcast", G_COND_PP, 0, 0) == 0);

    pthread_t c;
    pp_state = 0;
    pp_sum = 0;
    assert(pthread_create(&c, NULL, pp_consumer, NULL) == 0);
    assert(call3("pthread_mutex_lock", G_MTX_PP, 0, 0) == 0);
    for (int iter = 1; iter <= 200; iter++) {
        while (pp_state != 0) {
            assert(call3("pthread_cond_wait", G_COND_PP, G_MTX_PP, 0) == 0);
        }
        pp_state = 1;
        assert(call3("pthread_cond_signal", G_COND_PP, 0, 0) == 0);
    }
    assert(call3("pthread_mutex_unlock", G_MTX_PP, 0, 0) == 0);
    assert(pthread_join(c, NULL) == 0);
    assert(pp_sum == 200 * 201 / 2);
}

/* ---- Test 3: CondBroadcast waking N waiters --------------------------------- */
enum { BC_WAITERS = 4 };
static const uint64_t G_COND_BC = 0x120;
static const uint64_t G_MTX_BC = 0x128;
static int bc_ready_count = 0;
static int bc_go = 0;
static int bc_woke_count = 0;

static void *bc_waiter(void *arg) {
    (void)arg;
    (void)me1_current_slot();
    assert(call3("scePthreadMutexLock", G_MTX_BC, 0, 0) == 0);
    bc_ready_count++;
    while (!bc_go) {
        assert(call3("scePthreadCondWait", G_COND_BC, G_MTX_BC, 0) == 0);
    }
    bc_woke_count++;
    assert(call3("scePthreadMutexUnlock", G_MTX_BC, 0, 0) == 0);
    return NULL;
}

static void test_cond_broadcast(void) {
    assert(call3("scePthreadCondInit", G_COND_BC, 0, 0) == 0);
    assert(call3("scePthreadMutexInit", G_MTX_BC, 0, 0) == 0);
    pthread_t th[BC_WAITERS];
    for (int i = 0; i < BC_WAITERS; i++) assert(pthread_create(&th[i], NULL, bc_waiter, NULL) == 0);
    for (;;) {
        assert(call3("scePthreadMutexLock", G_MTX_BC, 0, 0) == 0);
        int done = (bc_ready_count == BC_WAITERS);
        if (done) {
            bc_go = 1;
            assert(call3("scePthreadCondBroadcast", G_COND_BC, 0, 0) == 0);
        }
        assert(call3("scePthreadMutexUnlock", G_MTX_BC, 0, 0) == 0);
        if (done) break;
        sched_yield();
    }
    for (int i = 0; i < BC_WAITERS; i++) assert(pthread_join(th[i], NULL) == 0);
    assert(bc_woke_count == BC_WAITERS);
}

/* ---- Test 4: CondTimedwait (timeout and early signal wake) ------------------ */
static const uint64_t G_COND_TM = 0x130;
static const uint64_t G_MTX_TM = 0x138;
static int tm_signaled = 0;

static void *tm_waker(void *arg) {
    (void)arg;
    (void)me1_current_slot();
    struct timespec sl = {0, 10000000L}; /* 10 ms */
    nanosleep(&sl, NULL);
    assert(call3("scePthreadMutexLock", G_MTX_TM, 0, 0) == 0);
    tm_signaled = 1;
    assert(call3("scePthreadCondSignal", G_COND_TM, 0, 0) == 0);
    assert(call3("scePthreadMutexUnlock", G_MTX_TM, 0, 0) == 0);
    return NULL;
}

static void test_cond_timedwait(void) {
    assert(call3("scePthreadCondInit", G_COND_TM, 0, 0) == 0);
    assert(call3("scePthreadMutexInit", G_MTX_TM, 0, 0) == 0);
    assert(call3("scePthreadMutexLock", G_MTX_TM, 0, 0) == 0);
    uint64_t rc = call3("scePthreadCondTimedwait", G_COND_TM, G_MTX_TM, 5000ull); /* 5 ms */
    assert(rc == 0x8002003cull); /* SCE_KERNEL_ERROR_ETIMEDOUT */
    assert(call3("scePthreadMutexUnlock", G_MTX_TM, 0, 0) == 0);

    pthread_t wk;
    tm_signaled = 0;
    assert(pthread_create(&wk, NULL, tm_waker, NULL) == 0);
    assert(call3("scePthreadMutexLock", G_MTX_TM, 0, 0) == 0);
    while (!tm_signaled) {
        uint64_t wrc = call3("scePthreadCondTimedwait", G_COND_TM, G_MTX_TM, 2000000ull); /* 2 s */
        assert(wrc == 0);
    }
    assert(call3("scePthreadMutexUnlock", G_MTX_TM, 0, 0) == 0);
    assert(pthread_join(wk, NULL) == 0);
}

/* ---- Test 5: sync_leave_wake_all() wakes blocked waiters -------------------- */
static const uint64_t G_COND_LV = 0x140;
static const uint64_t G_MTX_LV = 0x148;
static _Atomic int lv_entered = 0;
static _Atomic int lv_exited = 0;

static void *leave_waiter(void *arg) {
    uint64_t mtx = *(uint64_t *)arg;
    (void)me1_current_slot();
    assert(call3("scePthreadMutexLock", mtx, 0, 0) == 0);
    atomic_fetch_add(&lv_entered, 1);
    uint64_t rc = call3("scePthreadCondWait", G_COND_LV, mtx, 0);
    assert(rc == 0x80020004ull); /* SCE EINTR on leaving */
    atomic_fetch_add(&lv_exited, 1);
    return NULL;
}

static void test_leave_wake_all(void) {
    static const uint64_t mtx0 = 0x148, mtx1 = 0x150;
    assert(call3("scePthreadCondInit", G_COND_LV, 0, 0) == 0);
    assert(call3("scePthreadMutexInit", mtx0, 0, 0) == 0);
    assert(call3("scePthreadMutexInit", mtx1, 0, 0) == 0);
    pthread_t t0, t1;
    uint64_t a0 = mtx0, a1 = mtx1;
    assert(pthread_create(&t0, NULL, leave_waiter, &a0) == 0);
    assert(pthread_create(&t1, NULL, leave_waiter, &a1) == 0);
    while (atomic_load(&lv_entered) < 2) sched_yield();
    struct timespec sl = {0, 5000000L}; /* 5 ms to ensure parked */
    nanosleep(&sl, NULL);
    assert(registered_waker != NULL);
    atomic_store(&leaving_flag, 1);
    registered_waker();
    assert(pthread_join(t0, NULL) == 0);
    assert(pthread_join(t1, NULL) == 0);
    assert(atomic_load(&lv_exited) == 2);
}

int main(void) {
    (void)me1_current_slot();
    test_mutex_contention();
    test_cond_signal();
    test_cond_broadcast();
    test_cond_timedwait();
    test_leave_wake_all();
    puts("BB_FUTEX_TEST_PASS");
    return 0;
}
