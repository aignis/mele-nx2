/* SPDX-License-Identifier: MIT. Included by lift_sync.c; one registry instance. */
#include <stdatomic.h>
#ifndef __SWITCH__
#include <unistd.h>
#include <sys/syscall.h>
#endif
typedef struct {atomic_uint ready,retired;uint64_t tid,handle,entry;_Atomic uint64_t role;} RtNative;
static RtNative rt_natives[256];
/* Append-only generations: never recycle an index while a producer TLS can hold it.
 * Capacity is 256 successful registrations over process lifetime, not live threads.
 * Only wrapped libnx creates and explicit self registration are covered. */
static _Atomic unsigned rt_native_count;
#ifdef __SWITCH__
static Mutex rt_native_lock;
static void rt_lock(void){mutexLock(&rt_native_lock);}
static void rt_unlock(void){mutexUnlock(&rt_native_lock);}
#else
static pthread_mutex_t rt_native_lock=PTHREAD_MUTEX_INITIALIZER;
static void rt_lock(void){pthread_mutex_lock(&rt_native_lock);}
static void rt_unlock(void){pthread_mutex_unlock(&rt_native_lock);}
#endif
static _Thread_local unsigned rt_native_index;
static uint64_t rt_created(uint64_t handle,uint64_t tid,uint64_t entry){
 unsigned i=atomic_fetch_add_explicit(&rt_native_count,1,memory_order_relaxed);
 if(i>=256){lift_rt_emit(LIFT_RT_UNTRACKED_NATIVE,tid,0,handle,1);return 0;}
 RtNative *r=&rt_natives[i];r->handle=handle;r->tid=tid;r->entry=entry;r->role=UINT64_MAX;
 atomic_store_explicit(&r->ready,1,memory_order_release);
 lift_rt_emit(LIFT_RT_NATIVE,tid,i+1,handle,UINT64_MAX);
 lift_rt_emit(LIFT_RT_NATIVE_ENTRY,tid,i+1,handle,entry);return i+1;
}
uint64_t lift_rt_native_created(uint64_t handle,uint64_t tid,uint64_t entry){
 rt_lock();uint64_t id=rt_created(handle,tid,entry);rt_unlock();return id;
}
void lift_rt_native_register(uint64_t role){
 if(rt_native_index){if(role!=UINT64_MAX)atomic_store_explicit(&rt_natives[rt_native_index-1].role,role,memory_order_relaxed);return;}
 uint64_t handle=0,tid=0;
#ifdef __SWITCH__
 Thread *self=threadGetSelf();handle=self?self->handle:0;Result query=svcGetThreadId(&tid,CUR_THREAD_HANDLE);
 if(query || !tid){lift_rt_emit(LIFT_RT_UNTRACKED_NATIVE,0,0,handle,query);return;}
#else
 tid=(uint64_t)syscall(SYS_gettid);
#endif
 rt_lock();
 unsigned n=atomic_load_explicit(&rt_native_count,memory_order_acquire);if(n>256)n=256;
 for(unsigned i=0;i<n;i++)if(atomic_load_explicit(&rt_natives[i].ready,memory_order_acquire) && !atomic_load(&rt_natives[i].retired) && rt_natives[i].tid==tid){rt_native_index=i+1;break;}
 if(!rt_native_index)rt_native_index=(unsigned)rt_created(handle,tid,0);
 if(rt_native_index && role!=UINT64_MAX)atomic_store_explicit(&rt_natives[rt_native_index-1].role,role,memory_order_relaxed);
 rt_unlock();
}
static void rt_native_cpu(unsigned i,int final){
#ifdef __SWITCH__
 RtNative *r=&rt_natives[i];u64 tid=0,after=0,ticks=0;
 Result rc=r->handle?svcGetThreadId(&tid,(Handle)r->handle):1;
 if(!rc && tid!=r->tid)rc=2;
 if(!rc)rc=svcGetInfo(&ticks,InfoType_ThreadTickCount,(Handle)r->handle,TickCountInfo_Total);
 if(!rc)rc=svcGetThreadId(&after,(Handle)r->handle);
 if(!rc && after!=r->tid)rc=2;
 lift_rt_emit(LIFT_RT_CPU_RESULT,r->tid,i+1,r->handle,rc);
 if(!rc)lift_rt_emit(final?LIFT_RT_CPU_FINAL:LIFT_RT_CPU,r->tid,i+1,r->handle,ticks);
#else
 (void)i;(void)final;
#endif
}
/* Hold the lifetime lease through the real threadClose, including failed closes.
 * after_close must always pair with before_close on the same thread. */
void lift_rt_native_before_close(uint64_t handle){
 rt_lock();
 unsigned n=atomic_load_explicit(&rt_native_count,memory_order_acquire);if(n>256)n=256;
 for(unsigned i=0;i<n;i++)if(atomic_load_explicit(&rt_natives[i].ready,memory_order_acquire) && !atomic_load(&rt_natives[i].retired) && rt_natives[i].handle==handle)rt_native_cpu(i,1);
}
void lift_rt_native_after_close(uint64_t handle,int result){
 unsigned n=atomic_load_explicit(&rt_native_count,memory_order_acquire);if(n>256)n=256;
 for(unsigned i=0;i<n;i++)if(atomic_load_explicit(&rt_natives[i].ready,memory_order_acquire) && !atomic_load(&rt_natives[i].retired) && rt_natives[i].handle==handle){
  lift_rt_emit(LIFT_RT_CLOSE_RESULT,rt_natives[i].tid,i+1,handle,(uint64_t)(int64_t)result);
  if(!result){atomic_store(&rt_natives[i].retired,1);lift_rt_emit(LIFT_RT_NATIVE_RETIRED,rt_natives[i].tid,i+1,handle,0);}
 }
 rt_unlock();
}
void lift_rt_native_snapshot(void){
 rt_lock();
 unsigned n=atomic_load_explicit(&rt_native_count,memory_order_acquire);
 if(n>256){lift_rt_emit(LIFT_RT_UNTRACKED_NATIVE,0,0,0,n-256);n=256;}
#ifdef __SWITCH__
 lift_rt_emit(LIFT_RT_CPU_FREQUENCY,0,0,0,armGetSystemTickFreq());
 /* No process-wide or debug SVC enumeration. This is intentionally incomplete. */

#endif
 for(unsigned i=0;i<n;i++){
  RtNative *r=&rt_natives[i];if(!atomic_load_explicit(&r->ready,memory_order_acquire))continue;
  lift_rt_emit(LIFT_RT_NATIVE,r->tid,i+1,r->handle,r->role);
  lift_rt_emit(LIFT_RT_NATIVE_ENTRY,r->tid,i+1,r->handle,r->entry);
  if(atomic_load(&r->retired))lift_rt_emit(LIFT_RT_NATIVE_RETIRED,r->tid,i+1,r->handle,0);
  else rt_native_cpu(i,0);
 }
 rt_unlock();
}
