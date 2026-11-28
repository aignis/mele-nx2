/* Bench-only link wrappers: never linked into a Switch/NRO production target. */
#define _GNU_SOURCE
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include <unistd.h>
#include <sys/syscall.h>
#include <time.h>
#include <sched.h>
#include <pthread.h>
#include <stdatomic.h>
#include <string.h>
static int passive;
static uint64_t seed,hang_at;static _Atomic uint64_t sequence;
static _Atomic unsigned gate;static _Thread_local uint64_t local_calls;static _Thread_local int guest_seen;
static uint64_t mix(uint64_t x){x^=x>>30;x*=UINT64_C(0xbf58476d1ce4e5b9);x^=x>>27;x*=UINT64_C(0x94d049bb133111eb);return x^(x>>31);}
__attribute__((constructor)) static void configure(void){const char*mode=getenv("T84_MODE");if(mode&&strcmp(mode,"passive")&&strcmp(mode,"perturb")){dprintf(2,"Invalid T84_MODE\n");abort();}passive=mode&&!strcmp(mode,"passive");dprintf(1,"T84_MODE mode=%s\n",passive?"passive":"perturb");const char*s=getenv("T84_SEED");seed=s?strtoull(s,0,0):0;s=getenv("T84_HANG_AT");hang_at=s?strtoull(s,0,0):0;dprintf(1,"T84_CONFIG seed=%llu hang_at=%llu\n",(unsigned long long)seed,(unsigned long long)hang_at);}
extern int me1_current_slot(void);
static void perturb(const char*point){
 uint64_t n=atomic_fetch_add_explicit(&sequence,1,memory_order_relaxed)+1,v=mix(seed+n);
 int is_guest=point[0]!='h'||point[1]!='o';
 if((++local_calls==1)||(is_guest&&!guest_seen)||(local_calls%8192==0))dprintf(1,"T84_ROLE tid=%ld role=%s slot=%d cpu=%d seq=%llu seed=%llu point=%s\n",syscall(SYS_gettid),is_guest?"guest":"host_sync",is_guest?me1_current_slot():-999,sched_getcpu(),(unsigned long long)n,(unsigned long long)seed,point);
 if(is_guest)guest_seen=1;
 if(hang_at && n>=hang_at){dprintf(1,"T84_INJECTED_HANG seed=%llu seq=%llu tid=%ld\n",(unsigned long long)seed,(unsigned long long)n,syscall(SYS_gettid));for(;;){struct timespec t={0,100000000};nanosleep(&t,0);}}
 if(passive)return;
 /* Serializing this bank-only decision is itself a lock boundary. Never hold
  * it across real HLE (which can switch cooperative fibers). */
 if((v&4095)==0){while(atomic_exchange_explicit(&gate,1,memory_order_acquire))sched_yield();
  if(v&4096)sched_yield();else{struct timespec t={0,(long)(1000+(v%200000))};nanosleep(&t,0);}
  atomic_store_explicit(&gate,0,memory_order_release);
  dprintf(1,"T84_PERTURB seed=%llu seq=%llu point=%s action=%s\n",(unsigned long long)seed,(unsigned long long)n,point,(v&4096)?"yield":"delay_ns_1k_to_201k");}
}
/* The third argument is an opaque HLE-result pointer; no layout is consumed. */
extern uint64_t __real_hle_dispatch_frame(const char*,const uint64_t*,void*);
uint64_t __wrap_hle_dispatch_frame(const char*n,const uint64_t*a,void*r){int lock=n&&(strstr(n,"Mutex")||strstr(n,"mutex")||strstr(n,"Rwlock"));perturb(lock?"guest_lock_enter":"hle_enter");extern void t886_before(const char *,const uint64_t *);
extern void t886_after(const char *,const uint64_t *,uint64_t);
t886_before(n,a);extern void t911_observe(const char*,const uint64_t*,uint64_t,int) __attribute__((weak));if(t911_observe)t911_observe(n,a,0,0);extern int t907_replay(const char*,const uint64_t*,uint64_t*) __attribute__((weak)); extern uint64_t t907_record(const char*,const uint64_t*,uint64_t) __attribute__((weak)); uint64_t v; if(!t907_replay||!t907_replay(n,a,&v)){v=__real_hle_dispatch_frame(n,a,r);if(t907_record)v=t907_record(n,a,v);}if(t911_observe)t911_observe(n,a,v,1);t886_after(n,a,v);perturb(lock?"guest_lock_leave":"hle_leave");return v;}
extern int __real_pthread_mutex_lock(pthread_mutex_t*);
extern int __real_pthread_mutex_unlock(pthread_mutex_t*);
int __wrap_pthread_mutex_lock(pthread_mutex_t*m){perturb("host_lock_enter");int r=__real_pthread_mutex_lock(m);perturb("host_lock_acquired");return r;}
int __wrap_pthread_mutex_unlock(pthread_mutex_t*m){perturb("host_unlock_enter");int r=__real_pthread_mutex_unlock(m);perturb("host_unlock_leave");return r;}

/* Passive per-main work identity; no timer sampler or debugger. */
static _Thread_local uint64_t work_hash=1469598103934665603ull,work_calls;
/* Published only by accredited slot=-1 HLE callers. These are diagnostics,
 * not logical progress checkpoints and not a cross-run work-equality proof. */
static _Atomic long main_tid;
static _Atomic unsigned main_identity_conflict;
static _Atomic uint64_t main_calls,main_hash;
void t886_principal_seen(long tid){
 long expected=0;
 if(!atomic_compare_exchange_strong(&main_tid,&expected,tid)&&expected!=tid)
  atomic_store(&main_identity_conflict,1);
}

static _Atomic uint64_t flips,submits,pads;
static _Atomic uint32_t pad_mask;
static uint64_t mono_ns(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static int isflip(const char*n){return !strcmp(n,"sceVideoOutSubmitFlip");}
void t886_before(const char*n,const uint64_t*a){
 (void)a;
 if(me1_current_slot()==-1){
  long tid=syscall(SYS_gettid),expected=0;
  if(!atomic_compare_exchange_strong(&main_tid,&expected,tid)&&expected!=tid)
   atomic_store(&main_identity_conflict,1);
  ++work_calls;
  for(const unsigned char*p=(const unsigned char*)n;*p;p++){work_hash^=*p;work_hash*=1099511628211ull;}
  atomic_store(&main_hash,work_hash);atomic_store(&main_calls,work_calls);
 }
}
void t886_after(const char*n,const uint64_t*a,uint64_t ret){
 extern uint8_t *guest;
 if(strstr(n,"Submit")&&(strstr(n,"CommandBuffers")||strstr(n,"SubmitFlip"))){
  uint64_t id=atomic_fetch_add(&submits,1)+1;
  dprintf(1,"T886_SUBMIT id=%llu name=%s ret=%llu args=%llx,%llx,%llx,%llx,%llx,%llx\n",(unsigned long long)id,n,(unsigned long long)ret,(unsigned long long)a[5],(unsigned long long)a[4],(unsigned long long)a[3],(unsigned long long)a[2],(unsigned long long)a[1],(unsigned long long)a[0]);
 }
 if(0&&isflip(n)&&ret==0){
  uint64_t f=atomic_fetch_add(&flips,1)+1;
  dprintf(1,"T886_FLIP id=%llu ns=%llu tid=%ld slot=%d calls=%llu hash=%llx submits=%llu pads=%llu mask=%x\n",(unsigned long long)f,(unsigned long long)mono_ns(),syscall(SYS_gettid),me1_current_slot(),(unsigned long long)work_calls,(unsigned long long)work_hash,(unsigned long long)atomic_load(&submits),(unsigned long long)atomic_load(&pads),atomic_load(&pad_mask));
 }
}

void t886_pad(uint32_t mask){
 atomic_fetch_add(&pads,1);
 uint32_t old=atomic_exchange(&pad_mask,mask);
 if(mask!=old)dprintf(1,"T886_INPUT flip=%llu mask=%x\n",(unsigned long long)atomic_load(&flips),mask);
}
void t886_flip_marker(uint64_t f){
 extern unsigned lift_fast_hle_calls;
 extern void t899_flip(uint64_t) __attribute__((weak));
 atomic_store(&flips,f);
 /* tid/slot describe the emitter. Never label its TLS as principal work.
  * Published fields are asynchronous diagnostics; they are not a coherent
  * boundary snapshot. T897 requires independent principal-owned checkpoints. */
 dprintf(1,"T886_FLIP id=%llu ns=%llu tid=%ld slot=%d main_tid=%ld main_calls=%llu main_hash=%llx main_identity_conflict=%u submits=%llu pads=%llu mask=%x fast=%u\n",
 (unsigned long long)f,(unsigned long long)mono_ns(),syscall(SYS_gettid),me1_current_slot(),
 atomic_load(&main_tid),(unsigned long long)atomic_load(&main_calls),
 (unsigned long long)atomic_load(&main_hash),atomic_load(&main_identity_conflict),
 (unsigned long long)atomic_load(&submits),(unsigned long long)atomic_load(&pads),
 atomic_load(&pad_mask),__atomic_load_n(&lift_fast_hle_calls,__ATOMIC_RELAXED));
 if(t899_flip)t899_flip(f);
}
