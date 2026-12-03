#define _GNU_SOURCE
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <errno.h>
#include <assert.h>
#include <sched.h>
#include <stdatomic.h>
#include <unistd.h>
typedef pthread_mutex_t LiftMutex;
typedef struct { pthread_cond_t cv; int initialized,sleepers; } LiftCond;
static LiftMutex sema_lock=PTHREAD_MUTEX_INITIALIZER,thread_lock=PTHREAD_MUTEX_INITIALIZER;


static _Thread_local unsigned lift_preemptive_mode=1;
static _Thread_local int g_current_idx=-1;
static _Thread_local uint64_t audio_observed_wait_ns;
#define THREAD_MAX 64
static struct { int ps4_priority; } g_threads[THREAD_MAX];
static _Atomic uint64_t notifications,synthetic_sleepers_notified,native_wait_returns;
static pthread_mutex_t observer_lock=PTHREAD_MUTEX_INITIALIZER;
static atomic_int delay_slot=-1,delay_entered,delay_release;
static int trace[32],trace_n;
static void *nodes[64];static int node_slots[64],nodes_n;
static uint64_t digest=1469598103934665603ull,checks;
static void check(int ok){checks++;if(!ok){fprintf(stderr,"FAIL check=%llu\n",(unsigned long long)checks);abort();}}
static void hashval(int x){digest^=(uint32_t)x;digest*=1099511628211ull;}
static int perf_mode;
#define LIFT_RT_PREDICATE 0
#define lift_rt_wait_begin(...) 0
#define lift_rt_emit(...) ((void)0)
#define lift_rt_wait_end(...) ((void)0)
static void bank_enqueue(void *w,int id){if(perf_mode)return;pthread_mutex_lock(&observer_lock);(void)id;assert(nodes_n<64);nodes[nodes_n]=w;node_slots[nodes_n++]=g_current_idx;pthread_mutex_unlock(&observer_lock);}
static void bank_grant(void *w){if(perf_mode)return;pthread_mutex_lock(&observer_lock);for(int i=nodes_n-1;i>=0;i--)if(nodes[i]==w){assert(trace_n<32);trace[trace_n++]=node_slots[i];break;}pthread_mutex_unlock(&observer_lock);}
static int me1_current_slot(void){return g_current_idx;}
static void thread_event(const char*a,int b,int c){(void)a;(void)b;(void)c;}
static void me1_yield(void){sched_yield();}
static int me1_sema_wait_ns(int,uint64_t);
static void lift_sync_assert_unlocked(void){}
static void lift_mutex_lock(LiftMutex*m){assert(!pthread_mutex_lock(m));}
static void lift_mutex_unlock(LiftMutex*m){assert(!pthread_mutex_unlock(m));}
static _Thread_local int fake_clock,fake_steps,fake_at;
static _Thread_local uint64_t fake_now;
static void (*fake_action)(void);
static uint64_t wait_now_ns(void){if(fake_clock)return fake_now;struct timespec t;assert(!clock_gettime(CLOCK_MONOTONIC,&t));return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static uint64_t wait_deadline(uint64_t n){uint64_t a=wait_now_ns();return n>UINT64_MAX-a?UINT64_MAX:a+n;}
static uint64_t wait_left(uint64_t n){uint64_t a=wait_now_ns();return n==UINT64_MAX?n:a<n?n-a:0;}
static LiftCond *lift_cond_ensure(LiftCond*c,int*ready){if(!*ready){assert(!c->initialized);pthread_condattr_t a;assert(!pthread_condattr_init(&a));assert(!pthread_condattr_setclock(&a,CLOCK_MONOTONIC));assert(!pthread_cond_init(&c->cv,&a));assert(!pthread_condattr_destroy(&a));c->initialized=1;*ready=1;}return c;}
static void lift_cond_broadcast(LiftCond*c){assert(c->initialized);notifications++;synthetic_sleepers_notified+=c->sleepers;
#ifdef MUT_WAKE_ONE
 assert(!pthread_cond_signal(&c->cv));
#else
 assert(!pthread_cond_broadcast(&c->cv));
#endif
}
static int lift_cond_wait_ns(LiftCond*c,LiftMutex*m,uint64_t ns){int rc;c->sleepers++;if(fake_clock){fake_now+=2000000;fake_steps++;if(fake_steps==fake_at&&fake_action){pthread_mutex_unlock(m);fake_action();pthread_mutex_lock(m);}rc=0;}else if(ns==UINT64_MAX)rc=pthread_cond_wait(&c->cv,m);else{uint64_t a=wait_deadline(ns);struct timespec t={(time_t)(a/1000000000),(long)(a%1000000000)};rc=pthread_cond_timedwait(&c->cv,m,&t);}c->sleepers--;native_wait_returns++;
 // Gate models a host waiter delayed before reacquiring the domain lock. No source result touched.
 if(g_current_idx==atomic_load(&delay_slot)){pthread_mutex_unlock(m);atomic_store(&delay_entered,1);while(!atomic_load(&delay_release))sched_yield();pthread_mutex_lock(m);}
 return rc;}
