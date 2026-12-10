/* T4098 host test: the publication watermark is fixed when vo_flip admits the
 * request, not when the worker starts.
 *
 * EARLY=1: request 0 admits at generation 41; the worker blocks; the guest then
 * raises the counter to 42 and admits request 1. Request 0 keeps 41, request 1
 * carries 42 (later submits are not retroactively waited). The host seam
 * lift_videoout_test_early_override forces the early decision because
 * Register/Unregister drain between admissions.
 *
 * EARLY=0: the request carries UINT64_MAX (pre-T4098 "all pending" behaviour)
 * even when the seam asks for the early decision.
 */
#include "lift_async_present.h"
#include "lift_overlap.h"
#include <assert.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#ifndef LIFT_EXPERIMENT_ASYNC_EARLY_FLIP
#define LIFT_EXPERIMENT_ASYNC_EARLY_FLIP 0
#endif

#define VO_OK 0u

int lift_videoout_dispatch(const char *name, const uint64_t *a, uint64_t *ret);
uint64_t lift_videoout_test_tsc(void) { return 0x1234ull; }
extern int lift_videoout_test_early_override;   /* seam defined by lift_videoout.c */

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
void lift_equeue_trigger_flip(int32_t handle, uint64_t flip_arg) { (void)handle; (void)flip_arg; }
void me1_yield(void) { usleep(50); }

/* Controlled publication watermark seen by vo_flip admission. */
static uint64_t test_generation;
uint64_t lift_vc_presentation_generation(void) { return test_generation; }

/* Captured requests: (buffer index, wait_generation) as the worker presents them. */
static pthread_mutex_t cap_mu = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t cap_cv = PTHREAD_COND_INITIALIZER;
static int captured;
static int32_t cap_index[4];
static uint64_t cap_gen[4];
static int hold_first;
static int submit1_started;
static int submit1_done;

void lift_render_flip_at(int32_t index, int64_t arg, uint64_t addr) {
    (void)arg; (void)addr;
    lift_async_present_handoff();
    pthread_mutex_lock(&cap_mu);
    cap_index[captured] = index;
    cap_gen[captured] = UINT64_MAX - 1;   /* must never be used by the gen path */
    captured++;
    pthread_cond_broadcast(&cap_cv);
    while (hold_first && captured == 1) pthread_cond_wait(&cap_cv, &cap_mu);
    pthread_mutex_unlock(&cap_mu);
}
void lift_render_flip_at_gen(int32_t index, int64_t arg, uint64_t addr, uint64_t gen) {
    (void)arg; (void)addr;
    lift_async_present_handoff();
    pthread_mutex_lock(&cap_mu);
    cap_index[captured] = index;
    cap_gen[captured] = gen;
    captured++;
    pthread_cond_broadcast(&cap_cv);
    while (hold_first && captured == 1) pthread_cond_wait(&cap_cv, &cap_mu);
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

static int wait_captured(int n, int ms) {
    for (int i = 0; i < ms; i++) {
        pthread_mutex_lock(&cap_mu);
        int ok = captured >= n;
        pthread_mutex_unlock(&cap_mu);
        if (ok) return 1;
        usleep(1000);
    }
    return 0;
}
static void release_first(void) {
    pthread_mutex_lock(&cap_mu);
    hold_first = 0;
    pthread_cond_broadcast(&cap_cv);
    pthread_mutex_unlock(&cap_mu);
}

static void *submit1_worker(void *arg) {
    (void)arg;
    __atomic_store_n(&submit1_started, 1, __ATOMIC_RELEASE);
    assert(vo_call("sceVideoOutSubmitFlip", 1, 1, 0, 2, 0, 0, 0) == VO_OK);
    __atomic_store_n(&submit1_done, 1, __ATOMIC_RELEASE);
    return NULL;
}

int main(void) {
    guest = (uint8_t *)calloc(1, 64ull * 1024ull * 1024ull);
    assert(guest);

    assert(vo_call("sceVideoOutOpen", 0, 0, 0, 0, 0, 0, 0) == 1);
    s32(0x100 + 0, 0); s32(0x100 + 4, 0); s32(0x100 + 8, 0);
    s32(0x100 + 12, 1920); s32(0x100 + 16, 1080); s32(0x100 + 20, 1920);
    s32(0x100 + 24, 0); s32(0x100 + 28, 0); s64(0x100 + 32, 0);
    s64(0x200, 0x01000000ull);
    s64(0x208, 0x02000000ull);
    assert(vo_call("sceVideoOutRegisterBuffers", 1, 0, 0x200, 2, 0x100, 0, 0) < 4);

    lift_videoout_test_early_override = 1;   /* ask for the early decision */
    pthread_mutex_lock(&cap_mu);
    hold_first = 1;
    pthread_mutex_unlock(&cap_mu);

    /* Flip admitted at publication generation 41. */
    test_generation = 41;
    assert(vo_call("sceVideoOutSubmitFlip", 1, 0, 0, 1, 0, 0, 0) == VO_OK);
    assert(wait_captured(1, 2000));

    /* The guest submits more work afterwards: the counter advances to 42.
     * Under EARLY=1 (T4154), the 2nd uncompleted early flip blocks in vo_flip
     * until request 0 completes CP, after freezing wait_generation=42 at admission. */
    test_generation = 42;
    pthread_t s1_tid;
    assert(pthread_create(&s1_tid, NULL, submit1_worker, NULL) == 0);
    while (!__atomic_load_n(&submit1_started, __ATOMIC_ACQUIRE)) usleep(100);
    usleep(50000);
    pthread_mutex_lock(&cap_mu);
    int cap_while_held = captured;
    pthread_mutex_unlock(&cap_mu);
    assert(cap_while_held == 1);     /* worker still held: nothing new captured */
#if LIFT_EXPERIMENT_ASYNC_EARLY_FLIP
    assert(__atomic_load_n(&submit1_done, __ATOMIC_ACQUIRE) == 0); /* T4154 caps lookahead to 1 */
    test_generation = 99;            /* must not retroactively alter request 1's watermark */
#endif

    release_first();
    assert(pthread_join(s1_tid, NULL) == 0);
    assert(__atomic_load_n(&submit1_done, __ATOMIC_ACQUIRE) == 1);
    assert(wait_captured(2, 2000));

    pthread_mutex_lock(&cap_mu);
    int32_t i0 = cap_index[0], i1 = cap_index[1];
    uint64_t g0 = cap_gen[0], g1 = cap_gen[1];
    pthread_mutex_unlock(&cap_mu);
    printf("EARLY=%d request0 index=%d gen=%llu request1 index=%d gen=%llu\n",
           LIFT_EXPERIMENT_ASYNC_EARLY_FLIP, (int)i0, (unsigned long long)g0,
           (int)i1, (unsigned long long)g1);
    assert(i0 == 0 && i1 == 1);
#if LIFT_EXPERIMENT_ASYNC_EARLY_FLIP
    assert(g0 == 41);   /* fixed at its own admission */
    assert(g1 == 42);   /* later submit carries its own later watermark */
#else
    assert(g0 == UINT64_MAX);   /* flag OFF: exact pre-T4098 behaviour */
    assert(g1 == UINT64_MAX);
#endif

    lift_async_present_close();
    free(guest);
    printf("PASS test_flip_watermark early=%d\n", LIFT_EXPERIMENT_ASYNC_EARLY_FLIP);
    return 0;
}
