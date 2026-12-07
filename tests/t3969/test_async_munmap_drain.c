/* Directed multithreaded unit test for T3969:
 * Verifies that guest memory unmap/release and VideoOut teardown/unregister routes
 * drain both the async present worker and in-flight CP before returning, in both
 * LIFT_EXPERIMENT_ASYNC_PRESENT=1 (async) and =0 (sync) modes.
 */
#include "lift_async_present.h"
#include "lift_hle_route.h"
#include "lift_sync.h"
#include "lift_videocore_abi.h"
#include "lift_videocore_invalidate.h"
#include <assert.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>

#define GUEST_ARENA_SIZE (3584ull * 1024ull * 1024ull)
#define VO_OK 0u

uint8_t *guest;
int lift_vc_active = 1;

uint64_t hle_dispatch_frame(const char *name, const uint64_t *args, LiftHleResult *result);
int lift_videoout_dispatch(const char *name, const uint64_t *a, uint64_t *ret);
uint64_t lift_videoout_test_tsc(void) { return 0x1234ull; }

/* Minimal runtime symbols required by sw_libc_shims125.c / lift_videoout.c / lift_savedata.c */
void me1_time_yield(uint64_t value) { (void)value; usleep(50); }
int me1_gnm_dispatch(const char *name, const uint64_t *a, uint64_t *ret) {
    (void)name; (void)a; *ret = 0; return 1;
}
void lift_equeue_trigger_flip(int32_t handle, uint64_t flip_arg) { (void)handle; (void)flip_arg; }
int lift_vc_register_buffers(uint32_t start_index, uint32_t count, const uint64_t *addrs,
                             const LiftVcBufferAttr *attr) {
    (void)start_index; (void)count; (void)addrs; (void)attr; return 0;
}
int64_t nro_sh_call(uint64_t op, uint64_t *block) { (void)op; (void)block; return -1; }
unsigned me1_math_resolve(const char *name) { (void)name; return LIFT_OP_UNKNOWN; }
int me1_math_dispatch_op(unsigned op, const uint64_t *a, uint64_t *ret, uint64_t gs, LiftHleResult *res) {
    (void)op; (void)a; (void)ret; (void)gs; (void)res; return 0;
}
void me1_memcpy_note(uint64_t n) { (void)n; }
uint64_t me1_threads_current_guest_fn(void) { return 0; }
int me1_io_hle(const char *name, const uint64_t *a, uint8_t *g, uint64_t gs, uint64_t *ret) {
    (void)name; (void)a; (void)g; (void)gs; (void)ret; return 0;
}
int sd_psf_new(const char *slot, uint64_t blocks, uint8_t **out, size_t *size) {
    (void)slot; (void)blocks; (void)out; (void)size; return -1;
}
int sd_psf_validate(const uint8_t *data, size_t size) { (void)data; (void)size; return 0; }
int sd_psf_get(const uint8_t *data, size_t size, uint32_t type, void *out, size_t cap,
               size_t *got, int64_t mtime) {
    (void)data; (void)size; (void)type; (void)out; (void)cap; (void)got; (void)mtime; return -1;
}
int sd_psf_set(const uint8_t *data, size_t size, uint32_t type, const void *in, size_t cap,
               uint8_t **out, size_t *length) {
    (void)data; (void)size; (void)type; (void)in; (void)cap; (void)out; (void)length; return -1;
}
int sd_psf_search(const uint8_t *data, size_t size, uint64_t *a, uint32_t *b) {
    (void)data; (void)size; (void)a; (void)b; return -1;
}

/* Simulated CP thread state */
static pthread_mutex_t cp_mu = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t cp_cv = PTHREAD_COND_INITIALIZER;
static _Thread_local int tls_is_cp = 0;
static int cp_hold = 0;
static atomic_int cp_inflight = 0;
static atomic_int cp_observed_poison = 0;
static atomic_int vc_drain_calls = 0;
static atomic_int vc_invalidate_calls = 0;
static atomic_ullong vc_last_invalidate_addr = 0;
static atomic_ullong vc_last_invalidate_size = 0;

static uint64_t cp_watched_guest_addr = 0;
static pthread_t cp_thread;
static int cp_thread_running = 0;

int lift_vc_is_cp_thread(void) { return tls_is_cp; }

static void *cp_worker_fn(void *arg) {
    (void)arg;
    tls_is_cp = 1;
    pthread_mutex_lock(&cp_mu);
    /* Wait briefly so the caller's munmap/release races against an in-flight CP */
    while (cp_hold) pthread_cond_wait(&cp_cv, &cp_mu);
    pthread_mutex_unlock(&cp_mu);

    if (cp_watched_guest_addr && cp_watched_guest_addr + 8 <= GUEST_ARENA_SIZE) {
        uint64_t val = 0;
        memcpy(&val, guest + cp_watched_guest_addr, 8);
        /* Poison value > GUEST_ARENA_SIZE simulates T8::GuestToHost out-of-arena */
        if (val >= GUEST_ARENA_SIZE) {
            atomic_store(&cp_observed_poison, 1);
        }
    }
    pthread_mutex_lock(&cp_mu);
    atomic_store(&cp_inflight, 0);
    pthread_cond_broadcast(&cp_cv);
    pthread_mutex_unlock(&cp_mu);
    tls_is_cp = 0;
    return NULL;
}

static void start_inflight_cp(uint64_t watched_addr) {
    assert(!cp_thread_running);
    cp_watched_guest_addr = watched_addr;
    /* Write a valid in-arena address first */
    uint64_t valid_ptr = watched_addr;
    memcpy(guest + watched_addr, &valid_ptr, 8);
    atomic_store(&cp_observed_poison, 0);
    atomic_store(&cp_inflight, 1);
    pthread_mutex_lock(&cp_mu);
    cp_hold = 1;
    pthread_mutex_unlock(&cp_mu);
    assert(pthread_create(&cp_thread, NULL, cp_worker_fn, NULL) == 0);
    cp_thread_running = 1;
}

static void *release_cp_after_delay(void *arg) {
    (void)arg;
    usleep(8000);
    pthread_mutex_lock(&cp_mu);
    cp_hold = 0;
    pthread_cond_broadcast(&cp_cv);
    pthread_mutex_unlock(&cp_mu);
    return NULL;
}

static void finish_cp_thread(void) {
    if (cp_thread_running) {
        pthread_join(cp_thread, NULL);
        cp_thread_running = 0;
    }
}

/* Mock VideoCore ABI hooks used by lift_async_present / lift_videoout / invalidate */
int lift_vc_drain_cp(void) {
    atomic_fetch_add(&vc_drain_calls, 1);
    pthread_mutex_lock(&cp_mu);
    while (atomic_load(&cp_inflight) != 0) pthread_cond_wait(&cp_cv, &cp_mu);
    pthread_mutex_unlock(&cp_mu);
    return 0;
}

void lift_vc_invalidate_memory(uint64_t guest_addr, size_t size) {
    atomic_store(&vc_last_invalidate_addr, (unsigned long long)guest_addr);
    atomic_store(&vc_last_invalidate_size, (unsigned long long)size);
    atomic_fetch_add(&vc_invalidate_calls, 1);
}

void lift_render_flip_at(int32_t index, int64_t arg, uint64_t addr) {
    (void)index; (void)arg; (void)addr;
    lift_async_present_handoff();
    /* Keep async present worker busy until CP completes */
    pthread_mutex_lock(&cp_mu);
    while (atomic_load(&cp_inflight) != 0) pthread_cond_wait(&cp_cv, &cp_mu);
    pthread_mutex_unlock(&cp_mu);
    lift_async_present_result(0);
}

static uint64_t call_hle(const char *name, uint64_t rdi, uint64_t rsi, uint64_t rdx,
                         uint64_t rcx, uint64_t r8, uint64_t r9) {
    uint64_t a[38] = {0};
    LiftHleResult res = {0};
    a[5] = rdi; a[4] = rsi; a[3] = rdx; a[2] = rcx; a[10] = r8; a[11] = r9;
    uint64_t ret = hle_dispatch_frame(name, a, &res);
    lift_vc_note_hle_result(name, a, ret);
    return ret;
}

static uint64_t call_vo(const char *name, uint64_t rdi, uint64_t rsi, uint64_t rdx,
                        uint64_t rcx, uint64_t r8) {
    uint64_t a[38] = {0}, ret = 0xdeadbeefull;
    a[5] = rdi; a[4] = rsi; a[3] = rdx; a[2] = rcx; a[10] = r8;
    assert(lift_videoout_dispatch(name, a, &ret) == 1);
    return ret;
}

static void verify_unmap_op_drains(const char *op_name, uint64_t addr, uint64_t len,
                                   int expect_invalidate, int with_async_flip, int32_t vo_handle) {
    if (with_async_flip) {
        assert(call_vo("sceVideoOutSubmitFlip", (uint64_t)vo_handle, 0, 0, 1, 0) == VO_OK);
    }
    start_inflight_cp(addr);

    pthread_t releaser;
    assert(pthread_create(&releaser, NULL, release_cp_after_delay, NULL) == 0);

    int drain_before = atomic_load(&vc_drain_calls);
    int inv_before = atomic_load(&vc_invalidate_calls);

    uint64_t rc = call_hle(op_name, addr, len, 0, 0, 0, 0);
    assert(rc == 0);

    /* CP must ALREADY be drained before munmap/release returned! */
    assert(atomic_load(&cp_inflight) == 0);
    assert(atomic_load(&vc_drain_calls) > drain_before);

    /* Immediately poison the unmapped/released memory just like next frame reuse */
    uint64_t poison = 0xDEADDEADDEADDEADull;
    memcpy(guest + addr, &poison, 8);

    pthread_join(releaser, NULL);
    finish_cp_thread();
    assert(atomic_load(&cp_observed_poison) == 0);

    if (expect_invalidate) {
        assert(atomic_load(&vc_invalidate_calls) > inv_before);
        assert(atomic_load(&vc_last_invalidate_addr) == addr);
        assert(atomic_load(&vc_last_invalidate_size) == len);
    }
}

int main(void) {
    guest = (uint8_t *)mmap(NULL, GUEST_ARENA_SIZE, PROT_READ | PROT_WRITE,
                            MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0);
    assert(guest != MAP_FAILED);

    /* Open VideoOut and register 2 display buffers in direct arena */
    int32_t h = (int32_t)call_vo("sceVideoOutOpen", 0xff, 0, 0, 0, 0);
    assert(h > 0);
    uint64_t addrs_guest = 0x100000ull;
    uint64_t attr_guest = 0x101000ull;
    uint64_t bufs[2] = {0x41000000ull, 0x42000000ull};
    memcpy(guest + addrs_guest, bufs, sizeof(bufs));
    uint32_t attr[8] = {0x80000000u, 0, 0, 1920, 1080, 1920, 0, 0};
    memcpy(guest + attr_guest, attr, sizeof(attr));
    assert(call_vo("sceVideoOutRegisterBuffers", (uint64_t)h, 0, addrs_guest, 2, attr_guest) == VO_OK);

    const uint64_t test_addr = 0x45000000ull;
    const uint64_t test_len = 0x10000ull;
    const int is_async = lift_async_present_enabled();

    /* Exercise all unmap/release HLE routes with in-flight CP (and active async flip when async=1) */
    verify_unmap_op_drains("sceKernelMunmap", test_addr, test_len, 1, is_async, h);
    verify_unmap_op_drains("sceKernelUnmapDirectMemory", test_addr, test_len, 1, is_async, h);
    verify_unmap_op_drains("sceKernelReleaseDirectMemory", test_addr, test_len, 1, is_async, h);
    verify_unmap_op_drains("sceKernelReleaseFlexibleMemory", test_addr, test_len, 1, is_async, h);
    verify_unmap_op_drains("sceKernelCheckedReleaseDirectMemory", test_addr, test_len, 1, is_async, h);
    verify_unmap_op_drains("munmap", test_addr, test_len, 1, is_async, h);
    verify_unmap_op_drains("sceGnmUnmapComputeQueue", 0, 0, 0, is_async, h);

    /* Exercise VideoOut UnregisterBuffers with queued CP work (even without pending flip) */
    start_inflight_cp(test_addr);
    pthread_t releaser;
    assert(pthread_create(&releaser, NULL, release_cp_after_delay, NULL) == 0);
    int drain_before = atomic_load(&vc_drain_calls);
    assert(call_vo("sceVideoOutUnregisterBuffers", (uint64_t)h, 0, 0, 0, 0) == VO_OK);
    assert(atomic_load(&cp_inflight) == 0);
    assert(atomic_load(&vc_drain_calls) > drain_before);
    uint64_t poison = 0xDEADDEADDEADDEADull;
    memcpy(guest + test_addr, &poison, 8);
    pthread_join(releaser, NULL);
    finish_cp_thread();
    assert(atomic_load(&cp_observed_poison) == 0);

    assert(call_vo("sceVideoOutClose", (uint64_t)h, 0, 0, 0, 0) == VO_OK);
    lift_async_present_close();
    munmap(guest, GUEST_ARENA_SIZE);

    printf("PASS test_async_munmap_drain (async=%d drain_calls=%d invalidates=%d)\n",
           is_async, atomic_load(&vc_drain_calls), atomic_load(&vc_invalidate_calls));
    return 0;
}
