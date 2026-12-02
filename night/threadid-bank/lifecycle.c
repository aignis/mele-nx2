#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <pthread.h>
#include <assert.h>
#include "guest_context.h"
#define THREAD_MAX 48
#define HOST_STACK_SIZE (256u*1024u)
typedef pthread_mutex_t LiftMutex;
#define lift_mutex_lock pthread_mutex_lock
#define lift_mutex_unlock pthread_mutex_unlock
#define lift_sync_assert_unlocked() ((void)0)
static LiftMutex thread_lock=PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t thread_changed=PTHREAD_COND_INITIALIZER;static int thread_cond_ready;
#define lift_cond_broadcast pthread_cond_broadcast
static unsigned native_enabled,native_progress_count,native_backoff_rounds,lift_yield_quota;
_Thread_local unsigned lift_preemptive_mode,lift_quota_left,lift_native_spin_left;
static _Thread_local int g_current_idx=-1;
static _Thread_local unsigned g_hle_depth[49];
static void lift_2c0_bind(const char*n,int i){}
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
    int native_created,native_ready,native_launching,native_joining;
    int native_core;
    int ps4_priority;
    uint64_t ps4_affinity,ps4_attr;
#ifdef __SWITCH__
    Thread os_thread;
#else
    pthread_t os_thread;
#endif
    char host_stack[HOST_STACK_SIZE] __attribute__((aligned(16)));
} LiftGuestThread;

static LiftGuestThread g_threads[48];static LiftGuestContext g_main_cpu;
int me1_threads_bind_current(int idx) {
 lift_sync_assert_unlocked();
 if (lift_preemptive_mode || g_current_idx!=-1 || idx<0 || idx>=THREAD_MAX) return -1;
 for(unsigned i=0;i<=THREAD_MAX;i++)if(g_hle_depth[i])return -1;
 lift_mutex_lock(&thread_lock);LiftGuestThread *t=&g_threads[idx];
 if(t->state!=TH_RUNNABLE || t->native_bound){lift_mutex_unlock(&thread_lock);return -1;}
 t->native_bound=1;__atomic_store_n(&t->state,TH_RUNNING,__ATOMIC_RELEASE);
 lift_mutex_unlock(&thread_lock);
 g_current_idx=idx;native_progress_count=0;lift_preemptive_mode=1;lift_quota_left=0xffffffffu;native_backoff_rounds=0;lift_native_spin_left=64;
 lift_guest_context_activate(&t->cpu);
 return 0;
}
uint64_t me1_terminal_generation(void) { int s=g_current_idx;return s>=0 && s<THREAD_MAX?__atomic_load_n(&g_threads[s].generation,__ATOMIC_RELAXED):0; }
void me1_threads_complete_current(uint64_t result) {
 lift_sync_assert_unlocked();if(!lift_preemptive_mode || g_current_idx<0)return;
#ifdef LIFT_HLE_OBSERVER
 lift_hle_observer_retire(g_current_idx);
#endif
 fprintf(stderr,"LIFT_NATIVE_PROGRESS slot=%d generation=%llu events=%llu event=done\n",g_current_idx,(unsigned long long)g_threads[g_current_idx].generation,(unsigned long long)native_progress_count);
 lift_mutex_lock(&thread_lock);LiftGuestThread *t=&g_threads[g_current_idx];
 t->result=result;t->native_bound=0;
 __atomic_store_n(&t->state,t->detached && !t->native_created?TH_FREE:TH_DONE,__ATOMIC_RELEASE);
 if(thread_cond_ready)lift_cond_broadcast(&thread_changed);
 lift_mutex_unlock(&thread_lock);
 g_current_idx=-1;lift_preemptive_mode=0;lift_quota_left=0xffffffffu;
 memset(g_hle_depth,0,sizeof(g_hle_depth));lift_guest_context_activate(NULL);
}
void me1_threads_activate_main(void) {
    static __thread int bound;
    if(!native_enabled && !bound) { lift_2c0_bind("guest-cooperative",1); bound=1; }
    g_current_idx=-1;native_progress_count=0;lift_preemptive_mode=native_enabled;native_backoff_rounds=0;lift_native_spin_left=64;
    memset(g_hle_depth,0,sizeof(g_hle_depth));
    lift_quota_left=lift_yield_quota?lift_yield_quota:0xffffffffu;
    lift_guest_context_activate(&g_main_cpu);
}
int me1_current_slot(void) { return __atomic_load_n(&g_current_idx,__ATOMIC_RELAXED); }
void lift_hle_enter(void){g_hle_depth[g_current_idx+1]++;}
void lift_hle_leave(void){assert(g_hle_depth[g_current_idx+1]);g_hle_depth[g_current_idx+1]--;}
unsigned fixture_depth(void){return g_hle_depth[g_current_idx+1];}
void fixture_prepare(int i){pthread_mutex_lock(&thread_lock);memset(&g_threads[i].cpu,0,sizeof g_threads[i].cpu);g_threads[i].state=TH_RUNNABLE;g_threads[i].native_bound=0;g_threads[i].generation++;pthread_mutex_unlock(&thread_lock);}
