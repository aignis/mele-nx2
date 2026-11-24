/* SPDX-License-Identifier: MIT
 * Lock order: IO -> bridge/render -> pm4 -> equeue -> videoout -> services
 * -> thread -> heap -> logging. Nonrecursive. Never yield/call guest with locks.
 * Conditions must be initialized before publication, destroyed after all waiters.
 */
#ifndef LIFT_SYNC_H
#define LIFT_SYNC_H
#include <stdint.h>
#include "lift_wait_graph.h"
#include <errno.h>
#include <stdlib.h>
#ifdef __SWITCH__
#include <switch.h> /* libnx also supplies extern C linkage for C++ callers. */
typedef struct { Mutex native; unsigned rank; } LiftMutex;
typedef struct { CondVar native; } LiftCond;
#define LIFT_MUTEX_INITIALIZER(r) {0, (r)}
#else
#include <pthread.h>
#include <time.h>
typedef struct { pthread_mutex_t native; unsigned rank; } LiftMutex;
typedef struct { pthread_cond_t native; } LiftCond;
#define LIFT_MUTEX_INITIALIZER(r) {PTHREAD_MUTEX_INITIALIZER, (r)}
#endif
enum { LIFT_LOCK_IO=4, LIFT_LOCK_BRIDGE=5, LIFT_LOCK_RENDER=10, LIFT_LOCK_PM4=20, LIFT_LOCK_EQ=30,
       LIFT_LOCK_VO=40, LIFT_LOCK_SERVICE=50, LIFT_LOCK_FD=51, LIFT_LOCK_THREAD=60,
       LIFT_LOCK_HEAP=70, LIFT_LOCK_LOG=80 };
#ifdef __cplusplus
extern "C" {
#endif
#ifdef LIFT_SYNC_CHECKS
#ifdef __cplusplus
extern thread_local unsigned lift_sync_depth;
extern thread_local const LiftMutex *lift_sync_stack[16];
#else
extern _Thread_local unsigned lift_sync_depth;
extern _Thread_local const LiftMutex *lift_sync_stack[16];
#endif
static inline void lift_sync_before_lock(const LiftMutex *m) {
    if (lift_sync_depth==16 || (lift_sync_depth && m->rank<=lift_sync_stack[lift_sync_depth-1]->rank)) abort();
}
static inline void lift_sync_acquired(const LiftMutex *m) { lift_sync_stack[lift_sync_depth++]=m; }
static inline void lift_sync_released(const LiftMutex *m) {
    if (!lift_sync_depth || lift_sync_stack[lift_sync_depth-1]!=m) abort();
    lift_sync_depth--;
}
static inline void lift_sync_assert_unlocked(void) { if (lift_sync_depth) abort(); }
#else
#define lift_sync_before_lock(m) ((void)0)
#define lift_sync_acquired(m) ((void)0)
#define lift_sync_released(m) ((void)0)
#define lift_sync_assert_unlocked() ((void)0)
#endif
/* Optional native-wait capability; bare/cooperative-only consumers need no provider. */
int me1_wait_concurrent(void) __attribute__((weak));
uint64_t lift_wait_clock_ns(int realtime) __attribute__((weak));
static inline int lift_wait_concurrent(void) { return me1_wait_concurrent && me1_wait_concurrent(); }
/* Native guest threads alive / currently blocked in lift_cond_wait_ns (lift_sync.c). */
extern unsigned lift_guest_live,lift_guest_blocked;
/* Initialize stable condition storage once while its domain lock is held. */
static inline int lift_mutex_init(LiftMutex *m,unsigned rank) {
    m->rank=rank;
#ifdef __SWITCH__
    mutexInit(&m->native); return 0;
#else
    return pthread_mutex_init(&m->native,NULL);
#endif
}
static inline void lift_mutex_lock(LiftMutex *m) {
    lift_sync_before_lock(m);
#ifdef __SWITCH__
    mutexLock(&m->native);
#else
    if (pthread_mutex_lock(&m->native)) abort();
#endif
    lift_sync_acquired(m);
    LIFT_WG_LOCK(m,1);
}
static inline int lift_mutex_try_lock(LiftMutex *m) {
    lift_sync_before_lock(m);
#ifdef __SWITCH__
    int ok=mutexTryLock(&m->native);
#else
    int rc=pthread_mutex_trylock(&m->native);
    if (rc && rc!=EBUSY) abort();
    int ok=rc==0;
#endif
    if(ok) { lift_sync_acquired(m); LIFT_WG_LOCK(m,1); }
    return ok;
}
static inline void lift_mutex_unlock(LiftMutex *m) {
    lift_sync_released(m);
    LIFT_WG_LOCK(m,0);
#ifdef __SWITCH__
    mutexUnlock(&m->native);
#else
    if (pthread_mutex_unlock(&m->native)) abort();
#endif
}
static inline int lift_mutex_destroy(LiftMutex *m) {
#ifdef __SWITCH__
    (void)m; return 0;
#else
    return pthread_mutex_destroy(&m->native);
#endif
}
static inline int lift_cond_init(LiftCond *c) {
#ifdef __SWITCH__
    condvarInit(&c->native); return 0;
#else
    pthread_condattr_t attr;
    int rc=pthread_condattr_init(&attr); if(rc) return rc;
    rc=pthread_condattr_setclock(&attr,CLOCK_MONOTONIC);
    if(!rc) rc=pthread_cond_init(&c->native,&attr);
    pthread_condattr_destroy(&attr); return rc;
#endif
}
static inline LiftCond *lift_cond_ensure(LiftCond *c,int *ready) {
    if (!*ready) { if (lift_cond_init(c)) abort(); *ready=1; }
    return c;
}
/* Relative monotonic timeout; UINT64_MAX = infinite. Returns ETIMEDOUT or 0. */
static inline int lift_cond_wait_ns(LiftCond *c,LiftMutex *m,uint64_t ns) {
    lift_sync_released(m);
    lift_sync_assert_unlocked();
    LIFT_WG_WAIT(1); LIFT_WG_LOCK(m,0);
    /* Native guest threads blocked in a condition wait: lets 1-core backoff yield
     * instead of sleeping while another guest thread is still runnable. */
    const int lift_guest_wait=lift_wait_concurrent();
    if(lift_guest_wait) __atomic_fetch_add(&lift_guest_blocked,1,__ATOMIC_RELAXED);
    int rc;
#ifdef __SWITCH__
    Result res=condvarWaitTimeout(&c->native,&m->native,ns);
    rc=res==0xEA01 ? ETIMEDOUT : (int)res;
#else
    if(ns==UINT64_MAX) rc=pthread_cond_wait(&c->native,&m->native);
    else {
        struct timespec until; clock_gettime(CLOCK_MONOTONIC,&until);
        until.tv_sec+=(time_t)(ns/1000000000ull);
        uint64_t n=(uint64_t)until.tv_nsec+ns%1000000000ull;
        until.tv_sec+=(time_t)(n/1000000000ull); until.tv_nsec=(long)(n%1000000000ull);
        rc=pthread_cond_timedwait(&c->native,&m->native,&until);
    }
#endif
    if(lift_guest_wait) __atomic_fetch_sub(&lift_guest_blocked,1,__ATOMIC_RELAXED);
    lift_sync_acquired(m);
    LIFT_WG_LOCK(m,1); LIFT_WG_WAIT(0);
    return rc;
}
static inline void lift_cond_signal(LiftCond *c) {
#ifdef __SWITCH__
    condvarWakeOne(&c->native);
#else
    if(pthread_cond_signal(&c->native)) abort();
#endif
}
static inline void lift_cond_broadcast(LiftCond *c) {
#ifdef __SWITCH__
    condvarWakeAll(&c->native);
#else
    if(pthread_cond_broadcast(&c->native)) abort();
#endif
}
/* Sharded wake domain (one per subsystem). Waiters for object `key` wait on
 * cond[key % LIFT_WAKE_SHARDS]; notifiers wake only that shard instead of every
 * waiter of the subsystem. Waiters keep re-checking their predicate/generation, so
 * two objects sharing a shard only cost a spurious wakeup. Same rule as
 * lift_cond_ensure: lazy init and ready flags under the domain lock. */
#define LIFT_WAKE_SHARDS 64u
typedef struct { LiftCond cond[LIFT_WAKE_SHARDS]; int ready[LIFT_WAKE_SHARDS]; } LiftWakeDomain;
static inline unsigned lift_wake_shard(uint64_t key) { return (unsigned)(key % LIFT_WAKE_SHARDS); }
static inline LiftCond *lift_wake_cond(LiftWakeDomain *d,uint64_t key) {
    unsigned i=lift_wake_shard(key); return lift_cond_ensure(&d->cond[i],&d->ready[i]);
}
static inline void lift_wake_key(LiftWakeDomain *d,uint64_t key) {
    unsigned i=lift_wake_shard(key); if(d->ready[i]) lift_cond_broadcast(&d->cond[i]);
}
/* Rare events whose waiters may sit on any shard (deletion of a referenced object). */
static inline void lift_wake_all(LiftWakeDomain *d) {
    for(unsigned i=0;i<LIFT_WAKE_SHARDS;i++) if(d->ready[i]) lift_cond_broadcast(&d->cond[i]);
}
static inline int lift_wake_owns(const LiftWakeDomain *d,const void *native) {
    const char *p=(const char *)native,*b=(const char *)(const void *)d->cond;
    return p>=b && p<(const char *)(const void *)(d->cond+LIFT_WAKE_SHARDS);
}
static inline int lift_cond_destroy(LiftCond *c) {
#ifdef __SWITCH__
    (void)c; return 0;
#else
    return pthread_cond_destroy(&c->native);
#endif
}
#ifdef __cplusplus
}
#endif
#endif
