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
static uint64_t seed,hang_at;static _Atomic uint64_t sequence;
static _Atomic unsigned gate;static _Thread_local uint64_t local_calls;static _Thread_local int guest_seen;
static uint64_t mix(uint64_t x){x^=x>>30;x*=UINT64_C(0xbf58476d1ce4e5b9);x^=x>>27;x*=UINT64_C(0x94d049bb133111eb);return x^(x>>31);}
__attribute__((constructor)) static void configure(void){const char*s=getenv("T84_SEED");seed=s?strtoull(s,0,0):0;s=getenv("T84_HANG_AT");hang_at=s?strtoull(s,0,0):0;dprintf(1,"T84_CONFIG seed=%llu hang_at=%llu\n",(unsigned long long)seed,(unsigned long long)hang_at);}
extern int me1_current_slot(void);
static void perturb(const char*point){
 uint64_t n=atomic_fetch_add_explicit(&sequence,1,memory_order_relaxed)+1,v=mix(seed+n);
 int is_guest=point[0]!='h'||point[1]!='o';
 if((++local_calls==1)||(is_guest&&!guest_seen)||(local_calls%8192==0))dprintf(1,"T84_ROLE tid=%ld role=%s slot=%d cpu=%d seq=%llu seed=%llu point=%s\n",syscall(SYS_gettid),is_guest?"guest":"host_sync",is_guest?me1_current_slot():-999,sched_getcpu(),(unsigned long long)n,(unsigned long long)seed,point);
 if(is_guest)guest_seen=1;
 if(hang_at && n>=hang_at){dprintf(1,"T84_INJECTED_HANG seed=%llu seq=%llu tid=%ld\n",(unsigned long long)seed,(unsigned long long)n,syscall(SYS_gettid));for(;;){struct timespec t={0,100000000};nanosleep(&t,0);}}
 /* Serializing this bank-only decision is itself a lock boundary. Never hold
  * it across real HLE (which can switch cooperative fibers). */
 if((v&4095)==0){while(atomic_exchange_explicit(&gate,1,memory_order_acquire))sched_yield();
  if(v&4096)sched_yield();else{struct timespec t={0,(long)(1000+(v%200000))};nanosleep(&t,0);}
  atomic_store_explicit(&gate,0,memory_order_release);
  dprintf(1,"T84_PERTURB seed=%llu seq=%llu point=%s action=%s\n",(unsigned long long)seed,(unsigned long long)n,point,(v&4096)?"yield":"delay_ns_1k_to_201k");}
}
/* The third argument is an opaque HLE-result pointer; no layout is consumed. */
extern uint64_t __real_hle_dispatch_frame(const char*,const uint64_t*,void*);
uint64_t __wrap_hle_dispatch_frame(const char*n,const uint64_t*a,void*r){int lock=n&&(strstr(n,"Mutex")||strstr(n,"mutex")||strstr(n,"Rwlock"));perturb(lock?"guest_lock_enter":"hle_enter");uint64_t v=__real_hle_dispatch_frame(n,a,r);perturb(lock?"guest_lock_leave":"hle_leave");return v;}
extern int __real_pthread_mutex_lock(pthread_mutex_t*);
extern int __real_pthread_mutex_unlock(pthread_mutex_t*);
int __wrap_pthread_mutex_lock(pthread_mutex_t*m){perturb("host_lock_enter");int r=__real_pthread_mutex_lock(m);perturb("host_lock_acquired");return r;}
int __wrap_pthread_mutex_unlock(pthread_mutex_t*m){perturb("host_unlock_enter");int r=__real_pthread_mutex_unlock(m);perturb("host_unlock_leave");return r;}
