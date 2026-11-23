#include "guest_context.h"
#include "lift_thread_state.h"
#include "lift_sync.h"
#include "lift_diag.h"
#include "lift_hle_observer.h"
/* Cooperative guest threads (fibers) for the lifted corpus: NRO + host bench.
 * Replaces runtime/bare/threads.c (not edited). Same model: every guest thread owns a host
 * stack and a guest stack, and blocking HLE calls hand the CPU to the next runnable one.
 * Differences from bare: (1) no timer-IRQ preemption, (2) me1_thread_create publishes a
 * complete context and the host shim calls me1_switch_to only after pthread_create returns,
 * (3) deterministic
 * round-robin, so host logs are reproducible, (4) every first start / finish is logged
 * (LIFT_THREAD ...). ctx_switch / call_guest_thread come from bare/threads.S (assembled
 * from a sed copy). Guest memory is `guest` (arena pointer). */
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#ifndef __SWITCH__
#include <sched.h>
#endif
#include "lift_guest_arena.h"

#define THREAD_MAX 48
#ifdef LIFT_HLE_OBSERVER
_Static_assert(THREAD_MAX + 1 == LIFT_HLE_OBSERVER_SLOTS, "observer slot coverage");
#endif
#ifndef HOST_STACK_SIZE
#define HOST_STACK_SIZE (256u * 1024u)
#endif
#define GUEST_STACK_SIZE 0x100000u
#define GUEST_STACK_BASE 0x06000000u
#define TLS_BLOCK 0x200u
enum { TH_FREE, TH_RUNNABLE, TH_RUNNING, TH_DONE };

typedef struct { uint64_t gpr[12], sp, nzcv, vec[64], fpcr, fpsr; } ThreadCtx;
_Static_assert(offsetof(ThreadCtx, sp)==96, "stack ABI");
_Static_assert(offsetof(ThreadCtx, nzcv)==104, "nzcv ABI");
_Static_assert(offsetof(ThreadCtx, vec)==112, "vector ABI");
_Static_assert(offsetof(ThreadCtx, fpcr)==624, "fpcr ABI");
_Static_assert(offsetof(ThreadCtx, fpsr)==632, "fpsr ABI");
_Static_assert(sizeof(ThreadCtx)==640, "context ABI");
typedef struct {
    ThreadCtx ctx;
    LiftGuestContext cpu;
    uint64_t guest_fn, guest_arg, guest_sp, tls_off, result;
    unsigned run_count;
    uint64_t generation;
    int state, detached, native_bound;
    char host_stack[HOST_STACK_SIZE] __attribute__((aligned(16)));
} LiftGuestThread;

void me1_yield(void);
static int has_runnable_other(int cur);
static int has_runnable_locked(int cur);
extern void ctx_switch(ThreadCtx *from, ThreadCtx *to);
extern uint64_t call_guest_thread(uint64_t fn, uint64_t base, uint64_t sp, uint64_t fs, uint64_t arg);
extern void *recomp_lookup_guest(uint64_t rip);

static LiftMutex thread_lock=LIFT_MUTEX_INITIALIZER(LIFT_LOCK_THREAD);
static LiftMutex sema_lock=LIFT_MUTEX_INITIALIZER(LIFT_LOCK_SERVICE);
static uint64_t thread_epoch;
static LiftCond thread_changed,sema_changed;
static int thread_cond_ready,sema_cond_ready;
static uint64_t wait_now_ns(void) { struct timespec ts;clock_gettime(CLOCK_MONOTONIC,&ts);return (uint64_t)ts.tv_sec*1000000000ull+ts.tv_nsec; }
static uint64_t wait_deadline(uint64_t ns) { uint64_t now=wait_now_ns();return ns>UINT64_MAX-now ? UINT64_MAX : now+ns; }
static uint64_t wait_left(uint64_t until) { uint64_t now=wait_now_ns();return until==UINT64_MAX ? UINT64_MAX : now<until?until-now:0; }
int me1_wait_concurrent(void);
int me1_sema_wait_ns(int id,uint64_t timeout_ns);
int me1_thread_join_ns(int idx,uint64_t timeout_ns);
#define KEY_MAX 64
static uint64_t g_tls_values[THREAD_MAX + 1][KEY_MAX];
static int g_key_next = 1;
static LiftGuestThread g_threads[THREAD_MAX];
static ThreadCtx g_main_ctx;
static LiftGuestContext g_main_cpu;
static uint64_t g_tls_base;
static int g_started, g_main_state = TH_RUNNING;
static _Thread_local int g_current_idx = -1;
_Thread_local unsigned lift_preemptive_mode __attribute__((visibility("hidden")));
unsigned lift_thread_switches;
static unsigned g_thread_events;
static uint64_t g_last_time_value;
static unsigned g_time_calls, g_time_same, g_time_yields;

/* Step3a attachment API for an already reserved slot. No native guest launcher. */
int me1_wait_concurrent(void) { return lift_preemptive_mode!=0; }
/* Dispatch quota (cooperative scheduler fairness).  The guest scheduler is cooperative: a guest thread that
 * spins on a condition another fiber must change (UE3 FlushAsyncLoading: _fn_0x73ffe0 polls [R12+0x78] while
 * the loader workers are RUNNABLE) never gives the CPU away, because it calls no blocking HLE.  Every
 * lift_yield_quota indirect dispatches (me1_diag_block / lift_diag_block call lift_quota_tick) the running fiber
 * yields if another one is RUNNABLE.  Off (0) unless -DLIFT_YIELD_QUOTA=N or ME1_YIELD_QUOTA=N (host).  It never
 * yields while the fiber is inside an HLE (lift_hle_enter/leave around host_shim_hit: a guest callback made by
 * an HLE may sit under runtime locks); after resuming nothing carries over from before the yield: the dispatch
 * SAVE frame (x8-x15, v0-v31, NZCV, RIP) lives on the fiber's own host stack, and HLE activation frames are only
 * read between the trampoline and its HLE, never across a dispatch. */
#ifndef LIFT_YIELD_QUOTA
#define LIFT_YIELD_QUOTA 4096u
#endif
unsigned lift_yield_quota = LIFT_YIELD_QUOTA;
#ifdef LIFT_STACK_PROBE
/* High-water mark of every worker fibre's host stack (painted 0xA5 at creation): bytes used, 0 = never touched. */
void lift_stack_report(void) {
    lift_mutex_lock(&thread_lock);
    unsigned maxused = 0; int maxslot = -1;
    for (int i = 0; i < THREAD_MAX; i++) {
        if (g_threads[i].state == TH_FREE) continue;
        const unsigned char *b = (const unsigned char *)g_threads[i].host_stack;
        unsigned off = 0;
        while (off < HOST_STACK_SIZE && b[off] == 0xA5) off++;
        unsigned used = HOST_STACK_SIZE - off;
        if (used > maxused) { maxused = used; maxslot = i; }
        LIFT_DIAG_PRINTF("LIFT_STACK slot=%d used=%u of=%u\n", i, used, (unsigned)HOST_STACK_SIZE);
    }
    LIFT_DIAG_PRINTF("LIFT_STACK_MAX slot=%d used=%u of=%u\n", maxslot, maxused, (unsigned)HOST_STACK_SIZE);
    lift_mutex_unlock(&thread_lock);
}
#endif
unsigned long long lift_quota_yields, lift_quota_skipped_hle;
/* OS-thread TLS: cooperative fibers still share one owner's quota; native owners
 * have separate counters. Assembly uses the same local-exec TLS ABI as guest_context.S. */
_Thread_local unsigned lift_quota_left __attribute__((visibility("hidden"))) = 0xffffffffu;
#ifdef LIFT_SPIN_BENCH_COUNTERS
/* Diagnostic only; no stores on the production fast path. Slow calls count
 * quota exhaustion, not necessarily an actual yield (guards still apply). */
unsigned long long lift_spin_fast_hits __attribute__((visibility("hidden")));
unsigned long long lift_spin_slow_calls __attribute__((visibility("hidden")));
#endif
static _Thread_local unsigned g_hle_depth[THREAD_MAX + 1];
void lift_hle_enter(void) { int s=__atomic_load_n(&g_current_idx,__ATOMIC_RELAXED)+1; if(s>=0 && s<=THREAD_MAX) __atomic_fetch_add(&g_hle_depth[s],1,__ATOMIC_RELAXED); }
void lift_hle_leave(void) {
 int s=__atomic_load_n(&g_current_idx,__ATOMIC_RELAXED)+1;
 if(s>=0 && s<=THREAD_MAX) {
  unsigned n=__atomic_load_n(&g_hle_depth[s],__ATOMIC_RELAXED);
  while(n && !__atomic_compare_exchange_n(&g_hle_depth[s],&n,n-1,0,__ATOMIC_RELAXED,__ATOMIC_RELAXED)) {}
 }
}
void lift_quota_tick(void) {
    if (lift_preemptive_mode) return;
    if (__builtin_expect(lift_quota_left > 1u, 1)) { lift_quota_left--; return; }
    lift_quota_left = lift_yield_quota ? lift_yield_quota : 0xffffffffu;
    if (!lift_yield_quota || !__atomic_load_n(&g_started,__ATOMIC_ACQUIRE)) return;
    int s = __atomic_load_n(&g_current_idx,__ATOMIC_RELAXED) + 1;
    if (s < 0 || s > THREAD_MAX) return;
    if (__atomic_load_n(&g_hle_depth[s],__ATOMIC_RELAXED)) { __atomic_fetch_add(&lift_quota_skipped_hle,1,__ATOMIC_RELAXED); return; }
    if (!has_runnable_other(g_current_idx)) return;
    __atomic_fetch_add(&lift_quota_yields,1,__ATOMIC_RELAXED);
#ifdef LIFT_STACK_PROBE
    if ((lift_quota_yields & 0x3fffu) == 0) lift_stack_report();
#endif
    if (lift_quota_yields <= 16u || (lift_quota_yields & 0xffffu) == 0)
        LIFT_DIAG_PRINTF("LIFT_QUOTA_YIELD n=%llu slot=%d\n", lift_quota_yields, g_current_idx);
    me1_yield();
}

int me1_threads_bind_current(int idx) {
 lift_sync_assert_unlocked();
 if (lift_preemptive_mode || g_current_idx!=-1 || idx<0 || idx>=THREAD_MAX) return -1;
 for(unsigned i=0;i<=THREAD_MAX;i++)if(g_hle_depth[i])return -1;
 lift_mutex_lock(&thread_lock);LiftGuestThread *t=&g_threads[idx];
 if(t->state!=TH_RUNNABLE || t->native_bound){lift_mutex_unlock(&thread_lock);return -1;}
 t->native_bound=1;__atomic_store_n(&t->state,TH_RUNNING,__ATOMIC_RELEASE);
 lift_mutex_unlock(&thread_lock);
 g_current_idx=idx;lift_preemptive_mode=1;lift_quota_left=0xffffffffu;
 lift_guest_context_activate(&t->cpu);
 return 0;
}
void me1_threads_complete_current(uint64_t result) {
 lift_sync_assert_unlocked();if(!lift_preemptive_mode || g_current_idx<0)return;
#ifdef LIFT_HLE_OBSERVER
 lift_hle_observer_retire(g_current_idx);
#endif
 lift_mutex_lock(&thread_lock);LiftGuestThread *t=&g_threads[g_current_idx];
 t->result=result;t->native_bound=0;
 __atomic_store_n(&t->state,t->detached?TH_FREE:TH_DONE,__ATOMIC_RELEASE);
 if(thread_cond_ready)lift_cond_broadcast(&thread_changed);
 lift_mutex_unlock(&thread_lock);
 g_current_idx=-1;lift_preemptive_mode=0;lift_quota_left=0xffffffffu;
 memset(g_hle_depth,0,sizeof(g_hle_depth));lift_guest_context_activate(NULL);
}
int me1_thread_join_ns(int idx,uint64_t ns) {
 lift_sync_assert_unlocked();if(idx<0 || idx>=THREAD_MAX || idx==g_current_idx)return -1;
 uint64_t until=wait_deadline(ns);
 lift_mutex_lock(&thread_lock);LiftGuestThread *t=&g_threads[idx];uint64_t gen=t->generation;
 if(t->state==TH_FREE || t->detached){lift_mutex_unlock(&thread_lock);return -1;}
 LiftCond *cond=lift_cond_ensure(&thread_changed,&thread_cond_ready);
 while(t->state!=TH_DONE) {
  uint64_t left=wait_left(until);
  if(!left){lift_mutex_unlock(&thread_lock);return (int)0x8002003c;}
  int rc=lift_cond_wait_ns(cond,&thread_lock,left);
  if(t->generation!=gen || t->state==TH_FREE || t->detached){lift_mutex_unlock(&thread_lock);return -1;}
  if(rc && rc!=ETIMEDOUT){lift_mutex_unlock(&thread_lock);return -1;}
 }
 int result=(int)t->result;__atomic_store_n(&t->state,TH_FREE,__ATOMIC_RELEASE);
 lift_mutex_unlock(&thread_lock);return result;
}

static void thread_event(const char *kind,int slot,int aux) {
 unsigned n=__atomic_add_fetch(&g_thread_events,1,__ATOMIC_RELAXED);
 if(n<=4096u) LIFT_DIAG_PRINTF("HOST_THREAD_EVENT n=%u kind=%s slot=%d aux=%d\n",n,kind,slot,aux);
}

static int has_runnable_locked(int cur) {
    if (cur != -1 && g_main_state == TH_RUNNABLE) return 1;
    for (int i = 0; i < THREAD_MAX; i++)
        if (i != cur && g_threads[i].state == TH_RUNNABLE) return 1;
    return 0;
}

static int has_runnable_other(int cur) {
 lift_mutex_lock(&thread_lock);int yes=has_runnable_locked(cur);lift_mutex_unlock(&thread_lock);return yes;
}
static void state_set(LiftGuestThread *t,int state) { __atomic_store_n(&t->state,state,__ATOMIC_RELEASE); }
/* lift_equeue.c: an infinite wait with no other runnable fiber can never be released. */
int me1_has_runnable_other(void) {
 return __atomic_load_n(&g_started,__ATOMIC_ACQUIRE) && has_runnable_other(__atomic_load_n(&g_current_idx,__ATOMIC_RELAXED));
}

/* Bind the scheduler main CPU on the OS thread which actually runs guest code.
 * Initialization may happen on the UI thread; TLS activation does not migrate. */
void me1_threads_activate_main(void) {
    /* UI init and guest entry can run on different OS threads (Horizon). */
    g_current_idx=-1;lift_preemptive_mode=0;
    memset(g_hle_depth,0,sizeof(g_hle_depth));
    lift_quota_left=lift_yield_quota?lift_yield_quota:0xffffffffu;
    lift_guest_context_activate(&g_main_cpu);
}

void me1_threads_init(uint64_t tls_base) {
    lift_mutex_lock(&thread_lock);
    lift_guest_context_reset(&g_main_cpu);
    me1_threads_activate_main();
#ifdef LIFT_HLE_OBSERVER
    for (int slot = -1; slot < THREAD_MAX; ++slot) lift_hle_observer_reset(slot);
#endif
    g_tls_base=tls_base; __atomic_store_n(&g_started,1,__ATOMIC_RELEASE); __atomic_store_n(&g_current_idx,-1,__ATOMIC_RELEASE); g_main_state=TH_RUNNING; __atomic_store_n(&g_thread_events,0,__ATOMIC_RELAXED);
    {
        const char *q = getenv("ME1_YIELD_QUOTA");
        if (q && *q) lift_yield_quota = (unsigned)strtoul(q, NULL, 0);
        lift_quota_left = lift_yield_quota ? lift_yield_quota : 0xffffffffu;
        LIFT_DIAG_PRINTF("LIFT_YIELD_QUOTA %u\n", lift_yield_quota);
    }
    for(int i=0;i<THREAD_MAX;i++) __atomic_store_n(&g_threads[i].state,TH_FREE,__ATOMIC_RELEASE);
    for(int i=0;i<=THREAD_MAX;i++) __atomic_store_n(&g_hle_depth[i],0,__ATOMIC_RELAXED);
    lift_mutex_unlock(&thread_lock);
}
static ThreadCtx *slot_ctx(int idx) { return idx < 0 ? &g_main_ctx : &g_threads[idx].ctx; }

static void thread_start(void) {
 lift_mutex_lock(&thread_lock);int slot=__atomic_load_n(&g_current_idx,__ATOMIC_RELAXED);LiftGuestThread *t=&g_threads[slot];
 t->run_count++;state_set(t,TH_RUNNING);
 uint64_t fn=t->guest_fn,arg=t->guest_arg,gsp=t->guest_sp,tls=t->tls_off;
 LIFT_DIAG_PRINTF("LIFT_THREAD start slot=%d run=%u fn=0x%llx arg=0x%llx\n",slot,t->run_count,(unsigned long long)fn,(unsigned long long)arg);
 lift_mutex_unlock(&thread_lock);lift_sync_assert_unlocked();
 uint64_t host_fn=(uint64_t)(uintptr_t)recomp_lookup_guest(fn),result=0;
 if(host_fn) result=call_guest_thread(host_fn,(uint64_t)(uintptr_t)guest,gsp,tls,arg);
 else fprintf(stderr,"LIFT_THREAD no_lifted_code fn=0x%llx\n",(unsigned long long)fn);
#ifdef LIFT_HLE_OBSERVER
 lift_hle_observer_retire(slot);
#endif
 lift_mutex_lock(&thread_lock);t->result=result;state_set(t,t->detached?TH_FREE:TH_DONE);
 LIFT_DIAG_PRINTF("LIFT_THREAD done slot=%d result=0x%llx\n",slot,(unsigned long long)result);
 if(thread_cond_ready)lift_cond_broadcast(&thread_changed);
 lift_mutex_unlock(&thread_lock);for(;;) me1_yield();
}

void me1_yield(void) {
 lift_sync_assert_unlocked();
 if (lift_preemptive_mode) {
#ifdef __SWITCH__
 svcSleepThread(0);
#else
 sched_yield();
#endif
 return;
 }
 extern void lift_pm4_resume(void) __attribute__((weak));if(lift_pm4_resume) lift_pm4_resume();
 lift_mutex_lock(&thread_lock);
 if(!g_started) {lift_mutex_unlock(&thread_lock);return;}
 int cur=__atomic_load_n(&g_current_idx,__ATOMIC_RELAXED),next=-2;
 if(!has_runnable_locked(cur)) {thread_event("yield_no_runnable",cur,-1);lift_mutex_unlock(&thread_lock);return;}
 for(int k=1;k<=THREAD_MAX+1;k++) {
  int c=((cur+1+k)%(THREAD_MAX+1))-1;if(c==cur)continue;
  if(c==-1?g_main_state==TH_RUNNABLE:g_threads[c].state==TH_RUNNABLE){next=c;break;}
 }
 if(next==-2){thread_event("yield_no_runnable",cur,-1);lift_mutex_unlock(&thread_lock);return;}
 if(cur==-1)g_main_state=TH_RUNNABLE;else if(g_threads[cur].state==TH_RUNNING)state_set(&g_threads[cur],TH_RUNNABLE);
 if(next==-1)g_main_state=TH_RUNNING;else state_set(&g_threads[next],TH_RUNNING);
 __atomic_store_n(&g_current_idx,next,__ATOMIC_RELEASE);__atomic_add_fetch(&lift_thread_switches,1,__ATOMIC_RELAXED);
 thread_event("yield",cur,next);ThreadCtx *from=slot_ctx(cur),*to=slot_ctx(next);LiftGuestContext *cpu=next<0?&g_main_cpu:&g_threads[next].cpu;
 lift_mutex_unlock(&thread_lock);lift_sync_assert_unlocked();lift_guest_context_activate(cpu);ctx_switch(from,to);
}

/* The worker is fully published by me1_thread_create before this call.  Switch now, as bare
 * does, but never expose a partially initialized context to the worker. */
void me1_switch_to(int idx) {
 if (lift_preemptive_mode) return;
 lift_sync_assert_unlocked();lift_mutex_lock(&thread_lock);int cur=__atomic_load_n(&g_current_idx,__ATOMIC_RELAXED);
 if(!g_started || idx<0 || idx>=THREAD_MAX || g_threads[idx].state!=TH_RUNNABLE){lift_mutex_unlock(&thread_lock);return;}
 if(cur==-1)g_main_state=TH_RUNNABLE;else if(g_threads[cur].state==TH_RUNNING)state_set(&g_threads[cur],TH_RUNNABLE);
 state_set(&g_threads[idx],TH_RUNNING);__atomic_store_n(&g_current_idx,idx,__ATOMIC_RELEASE);
 thread_event("switch_to",cur,idx);__atomic_add_fetch(&lift_thread_switches,1,__ATOMIC_RELAXED);
 ThreadCtx *from=slot_ctx(cur),*to=&g_threads[idx].ctx;LiftGuestContext *cpu=&g_threads[idx].cpu;
 lift_mutex_unlock(&thread_lock);lift_sync_assert_unlocked();lift_guest_context_activate(cpu);ctx_switch(from,to);
}

int me1_thread_create(uint64_t fn, uint64_t arg) {
    lift_mutex_lock(&thread_lock);
    if(!g_started){lift_mutex_unlock(&thread_lock);return -1;}
    for (int i = 0; i < THREAD_MAX; i++) {
        LiftGuestThread *t = &g_threads[i];
        if (t->state != TH_FREE) continue;
        uint64_t gsp = GUEST_STACK_BASE + (uint64_t)i * GUEST_STACK_SIZE + GUEST_STACK_SIZE - 0x200;
        uint64_t tls = g_tls_base + (uint64_t)(i + 1) * TLS_BLOCK;
        if(gsp+0x1000>LIFT_GUEST_SIZE || tls+0x400>LIFT_GUEST_SIZE){lift_mutex_unlock(&thread_lock);return -1;}
        memset(guest + tls, 0, TLS_BLOCK);
        *(uint64_t *)(void *)(guest + tls) = tls;             /* FS:[0] TCB self pointer */
        *(uint64_t *)(void *)(guest + tls + 0x70) = tls;
        memset(&t->ctx, 0, sizeof t->ctx);
        memset(g_tls_values[i],0,sizeof g_tls_values[i]);
        lift_guest_context_reset(&t->cpu);
#ifdef LIFT_STACK_PROBE
        memset(t->host_stack, 0xA5, sizeof t->host_stack);
#endif
        __atomic_store_n(&t->guest_fn,fn,__ATOMIC_RELEASE); t->generation=++thread_epoch; t->guest_arg = arg; t->guest_sp = gsp; t->tls_off = tls; t->result = 0; t->detached = 0; t->native_bound=0;
        t->run_count = 0;
        t->ctx.gpr[11] = (uint64_t)(uintptr_t)thread_start;
        t->ctx.sp = (uint64_t)(uintptr_t)(t->host_stack + HOST_STACK_SIZE - 16);
        t->ctx.gpr[8] = tls;
        t->ctx.gpr[9] = (uint64_t)(uintptr_t)guest;
#ifdef LIFT_HLE_OBSERVER
        lift_hle_observer_reset(i);
#endif
        __atomic_store_n(&g_hle_depth[i+1],0,__ATOMIC_RELAXED);
        state_set(t,TH_RUNNABLE);
        LIFT_DIAG_PRINTF("LIFT_THREAD created slot=%d fn=0x%llx\n", i, (unsigned long long)fn);
        thread_event("created", i, (int)(fn & 0x7fffffff));
        lift_mutex_unlock(&thread_lock);
        return i;
    }
    fprintf(stderr, "LIFT_THREAD create_failed no free slot\n");
    lift_mutex_unlock(&thread_lock);
    return -1;
}

int me1_thread_join(int idx) {
 lift_sync_assert_unlocked();if(lift_preemptive_mode)return me1_thread_join_ns(idx,UINT64_MAX);if(idx<0 || idx>=THREAD_MAX)return -1;
 lift_mutex_lock(&thread_lock);LiftGuestThread *t=&g_threads[idx];uint64_t gen=t->generation;
 if(t->state==TH_FREE){lift_mutex_unlock(&thread_lock);return -1;}
 for(int guard=0;t->state!=TH_DONE && guard<100000;guard++) {
  lift_mutex_unlock(&thread_lock);me1_yield();lift_mutex_lock(&thread_lock);
  if(t->state==TH_FREE || t->generation!=gen){lift_mutex_unlock(&thread_lock);return -1;}
 }
 int rc=(int)t->result;state_set(t,TH_FREE);lift_mutex_unlock(&thread_lock);return rc;
}
int me1_thread_detach(int idx) {
 if(idx<0 || idx>=THREAD_MAX)return -1;lift_mutex_lock(&thread_lock);
 if(g_threads[idx].state==TH_DONE)state_set(&g_threads[idx],TH_FREE);else g_threads[idx].detached=1;
 if(thread_cond_ready)lift_cond_broadcast(&thread_changed);
 lift_mutex_unlock(&thread_lock);return 0;
}
int me1_current_slot(void) { return __atomic_load_n(&g_current_idx,__ATOMIC_RELAXED); }
uint64_t me1_threads_current_guest_fn(void) { int s=me1_current_slot();return s<0?UINT64_C(0x80):__atomic_load_n(&g_threads[s].guest_fn,__ATOMIC_ACQUIRE); }
int me1_thread_count(void) { int n=0;for(int i=0;i<THREAD_MAX;i++)n+=__atomic_load_n(&g_threads[i].state,__ATOMIC_ACQUIRE)!=TH_FREE;return n; }

/* Host and NRO cooperative equivalent of the bare timer preemption around
 * tight time-poll loops.  Yield periodically even when CNTVCT advances, and
 * immediately after a few unchanged reads. */
void me1_time_yield(uint64_t value) {
 if (lift_preemptive_mode) return;
 lift_mutex_lock(&thread_lock);int yield=0;
 if(has_runnable_locked(g_current_idx)) {
  if(value==g_last_time_value)g_time_same++;else g_time_same=0;
  g_last_time_value=value;g_time_calls++;
  if((g_time_calls&63u)==0 || g_time_same>=4u) {
   yield=1;if(g_time_yields<16u)LIFT_DIAG_PRINTF("HOST_TIME_YIELD n=%u slot=%d value=0x%llx same=%u\n",++g_time_yields,me1_current_slot(),(unsigned long long)value,g_time_same);
  }
 }
 lift_mutex_unlock(&thread_lock);if(yield){lift_sync_assert_unlocked();me1_yield();}
}

/* TLS keys */

int me1_key_create(void) {lift_mutex_lock(&thread_lock);int key=g_key_next>=KEY_MAX?-1:g_key_next++;lift_mutex_unlock(&thread_lock);return key;}
void me1_key_set(int key,uint64_t v) {lift_mutex_lock(&thread_lock);int s=me1_current_slot();if(key>0 && key<KEY_MAX)g_tls_values[s<0?THREAD_MAX:s][key]=v;lift_mutex_unlock(&thread_lock);}
uint64_t me1_key_get(int key) {lift_mutex_lock(&thread_lock);int s=me1_current_slot();uint64_t v=key>0 && key<KEY_MAX?g_tls_values[s<0?THREAD_MAX:s][key]:0;lift_mutex_unlock(&thread_lock);return v;}

/* Semaphores: consume a token or yield and retry; never blocks forever. */
#define SEMA_MAX 512
static struct { int count, used; uint64_t generation; } g_semas[SEMA_MAX];
static uint64_t sema_epoch;
int me1_sema_create(int initial) {
 lift_mutex_lock(&sema_lock);for(int i=1;i<SEMA_MAX;i++)if(!g_semas[i].used) {
  g_semas[i].used=1;g_semas[i].count=initial;g_semas[i].generation=++sema_epoch;
  thread_event("sema_create",me1_current_slot(),i);lift_mutex_unlock(&sema_lock);return i;
 }
 lift_mutex_unlock(&sema_lock);return -1;
}
int me1_sema_signal(int id) {
 lift_mutex_lock(&sema_lock);if(id<=0 || id>=SEMA_MAX || !g_semas[id].used){lift_mutex_unlock(&sema_lock);return -1;}
 g_semas[id].count++;if(sema_cond_ready)lift_cond_broadcast(&sema_changed);thread_event("sema_signal",me1_current_slot(),id);lift_mutex_unlock(&sema_lock);return 0;
}
int me1_sema_wait(int id,int tries) {
 lift_sync_assert_unlocked();if(lift_preemptive_mode)return me1_sema_wait_ns(id,tries>0?(uint64_t)tries*1000000ull:0);lift_mutex_lock(&sema_lock);
 if(id<=0 || id>=SEMA_MAX || !g_semas[id].used){lift_mutex_unlock(&sema_lock);return -1;}
 uint64_t gen=g_semas[id].generation;
 for(int k=0;k<tries;k++) {
  if(!g_semas[id].used || g_semas[id].generation!=gen){lift_mutex_unlock(&sema_lock);return -1;}
  if(g_semas[id].count>0){g_semas[id].count--;thread_event("sema_wait_ok",me1_current_slot(),id);lift_mutex_unlock(&sema_lock);return 0;}
  thread_event("sema_wait_yield",me1_current_slot(),id);lift_mutex_unlock(&sema_lock);me1_yield();lift_mutex_lock(&sema_lock);
 }
 thread_event("sema_wait_timeout",me1_current_slot(),id);lift_mutex_unlock(&sema_lock);return (int)0x8002003c;
}

/* Generic read-loop backedges share the indirect-dispatch quota and HLE guard. */
void lift_spin_yield_c(const uint8_t *g, uint64_t rsp, uint64_t site, uint64_t rdi) {
    (void)g; (void)rsp; (void)site; (void)rdi;
#ifdef LIFT_SPIN_BENCH_COUNTERS
    if (lift_quota_left > 1u) lift_spin_fast_hits++;
    else lift_spin_slow_calls++;
#endif
    lift_quota_tick();
}

/* scePthreadExit/pthread_exit never return in the guest; the bare stub returned 0 and the guest ran off the end of the
 * thread function into garbage (HOST_INDIRECT_UNMAPPED ... last_shim=scePthreadExit).  Finish the fiber like thread_start
 * does when the entry function returns.  Main (slot -1) cannot exit this way: ignore. */
void me1_thread_exit(uint64_t result) {
 lift_sync_assert_unlocked();
 if(lift_preemptive_mode) {
  me1_threads_complete_current(result);
#ifdef __SWITCH__
  threadExit();
#else
  pthread_exit(NULL);
#endif
 }
 lift_mutex_lock(&thread_lock);int slot=me1_current_slot();
 if(slot<0 || !g_started){lift_mutex_unlock(&thread_lock);return;}
 LiftGuestThread *t=&g_threads[slot];t->result=result;state_set(t,t->detached?TH_FREE:TH_DONE);
 LIFT_DIAG_PRINTF("LIFT_THREAD exit slot=%d result=0x%llx\n",slot,(unsigned long long)result);
 if(thread_cond_ready)lift_cond_broadcast(&thread_changed);
 lift_mutex_unlock(&thread_lock);
#ifdef LIFT_HLE_OBSERVER
 lift_hle_observer_retire(slot);
#endif
 for(;;)me1_yield();
}

/* sceKernelDeleteSema was an unhandled stub: handles were never recycled, the table filled up, sceKernelCreateSema failed and
 * the guest spun on sceKernelWaitSema(-1) without ever yielding (long2: slot 29, all other fibers RUNNABLE but starved). */
int me1_sema_delete(int id) {
 lift_mutex_lock(&sema_lock);if(id<=0 || id>=SEMA_MAX || !g_semas[id].used){lift_mutex_unlock(&sema_lock);return -1;}
 g_semas[id].used=0;g_semas[id].count=0;if(sema_cond_ready)lift_cond_broadcast(&sema_changed);lift_mutex_unlock(&sema_lock);return 0;
}

int me1_sema_wait_ns(int id,uint64_t ns) {
 lift_sync_assert_unlocked();uint64_t until=wait_deadline(ns);lift_mutex_lock(&sema_lock);
 if(id<=0 || id>=SEMA_MAX || !g_semas[id].used){lift_mutex_unlock(&sema_lock);return -1;}
 uint64_t gen=g_semas[id].generation;LiftCond *cond=lift_cond_ensure(&sema_changed,&sema_cond_ready);
 for(;;) {
  if(!g_semas[id].used || g_semas[id].generation!=gen){lift_mutex_unlock(&sema_lock);return -1;}
  if(g_semas[id].count>0){g_semas[id].count--;lift_mutex_unlock(&sema_lock);return 0;}
  uint64_t left=wait_left(until);if(!left){lift_mutex_unlock(&sema_lock);return (int)0x8002003c;}
  int rc=lift_cond_wait_ns(cond,&sema_lock,left);
  if(rc && rc!=ETIMEDOUT){lift_mutex_unlock(&sema_lock);return -1;}
 }
}
