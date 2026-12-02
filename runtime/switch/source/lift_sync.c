#include "partial-mode.h"
/* SPDX-License-Identifier: MIT */
#include "lift_sync.h"
#include <time.h>
uint64_t lift_wait_clock_ns(int realtime) {
 struct timespec t;if(clock_gettime(realtime?CLOCK_REALTIME:CLOCK_MONOTONIC,&t))abort();
 return (uint64_t)t.tv_sec*1000000000ull+t.tv_nsec;
}
#ifdef LIFT_SYNC_CHECKS
_Thread_local unsigned lift_sync_depth;
_Thread_local const LiftMutex *lift_sync_stack[16];
#endif

#ifdef LIFT_SYNC_CHECKS
#include <stdio.h>
#ifndef __SWITCH__
#include <unistd.h>
#include <sys/syscall.h>
#endif
uint64_t lift_service_tid(void){
 static _Thread_local uint64_t tid;
 if(!tid){
#ifdef __SWITCH__
  if(R_FAILED(svcGetThreadId(&tid,CUR_THREAD_HANDLE)))abort();
#else
  long id=syscall(SYS_gettid);if(id<=0)abort();tid=(uint64_t)id;
#endif
  if(!tid)abort();
 }return tid;
}
static void owner_fail(const char* name,uint64_t owner,uint64_t actual){
 fprintf(stderr,"LIFT_SERVICE_OWNER_CONFLICT service=%s owner=%llu actual=%llu\n",name?name:"unnamed",(unsigned long long)owner,(unsigned long long)actual);abort();
}
void lift_service_owner_enter(LiftServiceOwner* o,const char* name){
 uint64_t tid=lift_service_tid(),seen=atomic_load_explicit(&o->owner,memory_order_acquire);
 if(seen==tid){if(o->depth==UINT32_MAX)abort();++o->depth;return;}
 if(seen || !atomic_compare_exchange_strong_explicit(&o->owner,&seen,tid,memory_order_acquire,memory_order_relaxed))owner_fail(name,seen,tid);
 if(o->depth)abort();o->depth=1;
}
void lift_service_owner_leave(LiftServiceOwner* o,const char* name){
 uint64_t tid=lift_service_tid(),owner=atomic_load_explicit(&o->owner,memory_order_relaxed);
 if(owner!=tid || !o->depth)owner_fail(name,owner,tid);
 if(!--o->depth)atomic_store_explicit(&o->owner,0,memory_order_release);
}
unsigned lift_service_owner_pause(LiftServiceOwner* o){
 if(atomic_load_explicit(&o->owner,memory_order_relaxed)!=lift_service_tid() || !o->depth)abort();
 unsigned saved=o->depth;o->depth=1;return saved;
}
void lift_service_owner_restore(LiftServiceOwner* o,unsigned depth){
 if(!depth || o->depth!=1 || atomic_load_explicit(&o->owner,memory_order_relaxed)!=lift_service_tid())abort();o->depth=depth;
}
#endif

#ifdef LIFT_WG_ENABLED
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <sys/syscall.h>
/* Each native guest owner writes its own slot. All fields are atomic, with a
 * bounded seqlock read; a busy record is reported, never waited upon. */
extern int me1_current_slot(void);
static LiftWgSnapshot wg[49];
static _Thread_local uint64_t wg_tid;
static uint64_t wg_start_ns,wg_last_flip,wg_flips,wg_submits,wg_started;
static uint64_t wg_tid_get(void){if(!wg_tid)wg_tid=(uint64_t)syscall(SYS_gettid);return wg_tid;}
static LiftWgSnapshot *wg_current(void){int s=me1_current_slot();return s>=-1 && s<48?&wg[s+1]:NULL;}
#define WG_LOAD(p,f) __atomic_load_n(&(p)->f,__ATOMIC_RELAXED)
#define WG_STORE(p,f,v) __atomic_store_n(&(p)->f,(uint64_t)(v),__ATOMIC_RELAXED)
static void wg_begin(LiftWgSnapshot *p){__atomic_add_fetch(&p->seq,1,__ATOMIC_ACQ_REL);}
static void wg_end(LiftWgSnapshot *p){__atomic_add_fetch(&p->seq,1,__ATOMIC_RELEASE);}
int lift_wg_read(int s,LiftWgSnapshot *o){
 if(s< -1 || s>=48)return 0;LiftWgSnapshot *p=&wg[s+1];
 for(int n=0;n<3;n++){
  uint64_t a=__atomic_load_n(&p->seq,__ATOMIC_ACQUIRE);if(a&1)continue;
  o->rbp=WG_LOAD(p,rbp);o->tid=WG_LOAD(p,tid);o->name=WG_LOAD(p,name);o->phase=WG_LOAD(p,phase);o->since=WG_LOAD(p,since);o->predicate=WG_LOAD(p,predicate);o->active=WG_LOAD(p,active);o->calls=WG_LOAD(p,calls);
  for(int i=0;i<8;i++)o->args[i]=__atomic_load_n(&p->args[i],__ATOMIC_RELAXED);
  if(a==__atomic_load_n(&p->seq,__ATOMIC_ACQUIRE)){o->seq=a;return 1;}
 }return 0;
}
void lift_wg_enter(const char *name,const uint64_t *a,uint64_t ret,LiftWgFrame *f){
 LiftWgSnapshot *p=wg_current();memset(f,0,sizeof *f);if(!p)return;
 f->rbp=WG_LOAD(p,rbp);f->name=WG_LOAD(p,name);f->phase=WG_LOAD(p,phase);f->since=WG_LOAD(p,since);f->predicate=WG_LOAD(p,predicate);f->active=WG_LOAD(p,active);
 for(int i=0;i<8;i++)f->args[i]=__atomic_load_n(&p->args[i],__ATOMIC_RELAXED);
 wg_begin(p);WG_STORE(p,rbp,a[6]);WG_STORE(p,tid,wg_tid_get());WG_STORE(p,name,(uintptr_t)name);WG_STORE(p,phase,1);WG_STORE(p,active,f->active+1);WG_STORE(p,since,lift_wait_clock_ns(0));WG_STORE(p,calls,WG_LOAD(p,calls)+1);WG_STORE(p,predicate,0);
 uint64_t v[8]={a[5],a[4],a[3],a[2],a[10],a[7],a[1],ret};
 for(int i=0;i<8;i++)__atomic_store_n(&p->args[i],v[i],__ATOMIC_RELAXED);wg_end(p);
}
void lift_wg_name(const char *n){LiftWgSnapshot *p=wg_current();if(p){wg_begin(p);WG_STORE(p,name,(uintptr_t)n);wg_end(p);}}
void lift_wg_leave(const LiftWgFrame *f){
 LiftWgSnapshot *p=wg_current();if(!p)return;wg_begin(p);
 WG_STORE(p,active,f->active);WG_STORE(p,phase,f->active?f->phase:0);
 if(f->active){WG_STORE(p,rbp,f->rbp);WG_STORE(p,name,f->name);WG_STORE(p,since,f->since);WG_STORE(p,predicate,f->predicate);for(int i=0;i<8;i++)__atomic_store_n(&p->args[i],f->args[i],__ATOMIC_RELAXED);}
 wg_end(p);
}
void lift_wg_wait(int waiting){LiftWgSnapshot *p=wg_current();if(!p)return;wg_begin(p);WG_STORE(p,tid,wg_tid_get());WG_STORE(p,phase,waiting?2:WG_LOAD(p,active)?1:0);WG_STORE(p,since,lift_wait_clock_ns(0));wg_end(p);}
void lift_wg_predicate(uint64_t v){LiftWgSnapshot *p=wg_current();if(!p)return;wg_begin(p);WG_STORE(p,predicate,v);wg_end(p);}
/* Owner metadata is observational: zero includes the tiny acquire/release
 * publication windows. A busy native lock never causes the dumper to wait. */
static struct { uint64_t address,tid; } wg_owners[256];
static unsigned wg_lock_slot(const void *m){
 uint64_t a=(uintptr_t)m;unsigned h=(unsigned)(a>>4)&255;
 for(unsigned i=0;i<256;i++){
  unsigned k=(h+i)&255;uint64_t key=__atomic_load_n(&wg_owners[k].address,__ATOMIC_RELAXED);
  if(key==a)return k;
  if(!key && __atomic_compare_exchange_n(&wg_owners[k].address,&key,a,0,__ATOMIC_RELAXED,__ATOMIC_RELAXED))return k;
 }return 256;
}
void lift_wg_lock(const void *m,int held){unsigned k=wg_lock_slot(m);if(k<256)__atomic_store_n(&wg_owners[k].tid,held?wg_tid_get():0,__ATOMIC_RELAXED);}
uint64_t lift_wg_owner(const void *m){unsigned k=wg_lock_slot(m);return k<256?__atomic_load_n(&wg_owners[k].tid,__ATOMIC_RELAXED):0;}
void lift_wg_flip(uint64_t f,int index,int complete){
 uint64_t now=lift_wait_clock_ns(0);if(complete){__atomic_store_n(&wg_flips,f,__ATOMIC_RELAXED);__atomic_store_n(&wg_last_flip,now,__ATOMIC_RELEASE);}else __atomic_store_n(&wg_submits,f,__ATOMIC_RELAXED);
 dprintf(STDOUT_FILENO,"WG_FLIP phase=%s mono_ns=%llu elapsed_s=%.6f flip=%llu index=%d slot=%d\n",complete?"complete":"submit",(unsigned long long)now,(double)(now-wg_start_ns)/1e9,(unsigned long long)f,index,me1_current_slot());
}
void me1_wg_dump_threads(void) __attribute__((weak));
void me1_wg_dump_hle(void) __attribute__((weak));
/* Limits are configurable; defaults keep budget 210 s and stall 30 s. Out-of-range or
 * malformed values abort instead of silently falling back to a default. */
static unsigned wg_limit(const char *name,unsigned def,unsigned lo,unsigned hi){
 const char *e=getenv(name);if(!e||!*e)return def;char *end=NULL;unsigned long n=strtoul(e,&end,10);
 if(*end||n<lo||n>hi){dprintf(2,"WG_LIMIT_INVALID %s=%s range=%u..%u\n",name,e,lo,hi);abort();}
 return (unsigned)n;
}
static unsigned wg_budget(void){return wg_limit("ME1_WAIT_GRAPH_SECONDS",210,1,1200);}
static unsigned wg_stall(void){return wg_limit("ME1_WAIT_GRAPH_STALL_SECONDS",30,1,1200);}
static void *wg_monitor(void *unused){
 (void)unused;uint64_t last_report=0;unsigned seconds=wg_budget();uint64_t stall_ns=(uint64_t)wg_stall()*1000000000ull;
 for(;;){
#if defined(LIFT_SAFE_PARTIAL_MODE) && LIFT_SAFE_PARTIAL_MODE
  if(lift_partial_stopped())lift_partial_park();
#endif
  struct timespec nap={0,100000000};nanosleep(&nap,NULL);uint64_t now=lift_wait_clock_ns(0),last=__atomic_load_n(&wg_last_flip,__ATOMIC_ACQUIRE),flips=__atomic_load_n(&wg_flips,__ATOMIC_RELAXED);
  if(now-last_report>=1000000000ull){uint64_t calls=0;for(int s=-1;s<48;s++){LiftWgSnapshot x;if(lift_wg_read(s,&x))calls+=x.calls;}dprintf(STDOUT_FILENO,"WG_PROGRESS elapsed_s=%.3f flips=%llu hle_calls=%llu\n",(double)(now-wg_start_ns)/1e9,(unsigned long long)flips,(unsigned long long)calls);last_report=now;}
  if((last && now-last>=stall_ns) || now-wg_start_ns>=(uint64_t)seconds*1000000000ull){
   dprintf(STDOUT_FILENO,"WG_BEGIN reason=%s elapsed_s=%.6f flips=%llu submits=%llu since_flip_s=%.6f snapshot=per-domain-not-global\n",last && now-last>=stall_ns?(stall_ns==30000000000ull?"FLIP_STALL_30S":"FLIP_STALL"):"BUDGET",(double)(now-wg_start_ns)/1e9,(unsigned long long)flips,(unsigned long long)__atomic_load_n(&wg_submits,__ATOMIC_RELAXED),last?(double)(now-last)/1e9:-1.0);
   for(int s=-1;s<48;s++){LiftWgSnapshot x;if(!lift_wg_read(s,&x)){dprintf(1,"WG_THREAD slot=%d snapshot=busy\n",s);continue;}if(!x.tid)continue;dprintf(1,"WG_THREAD slot=%d tid=%llu phase=%s active=%llu hle=%s calls=%llu since_s=%.6f rdi=0x%llx rsi=0x%llx rdx=0x%llx rcx=0x%llx r8=0x%llx rsp=0x%llx rbx=0x%llx ret=0x%llx predicate=%llu\n",s,(unsigned long long)x.tid,x.phase==2?"COND_WAIT_CALL":x.phase==1?"HLE":"GUEST_OR_BETWEEN_HLE",(unsigned long long)x.active,x.name?(const char*)(uintptr_t)x.name:"none",(unsigned long long)x.calls,(now>=x.since?(double)(now-x.since)/1e9:0.0),(unsigned long long)x.args[0],(unsigned long long)x.args[1],(unsigned long long)x.args[2],(unsigned long long)x.args[3],(unsigned long long)x.args[4],(unsigned long long)x.args[5],(unsigned long long)x.args[6],(unsigned long long)x.args[7],(unsigned long long)x.predicate);}
   if(me1_wg_dump_threads)me1_wg_dump_threads();if(me1_wg_dump_hle)me1_wg_dump_hle();dprintf(1,"WG_END\n");
#if defined(LIFT_SAFE_PARTIAL_MODE) && LIFT_SAFE_PARTIAL_MODE
   lift_partial_park();
#endif
   _exit(124);
  }
 }
}
void lift_wg_start(void){
 if(__atomic_exchange_n(&wg_started,1,__ATOMIC_RELAXED))return;
 wg_start_ns=lift_wait_clock_ns(0);dprintf(1,"WG_START mono_ns=%llu budget_s=%u stall_s=%u\n",(unsigned long long)wg_start_ns,wg_budget(),wg_stall());pthread_t t;if(pthread_create(&t,NULL,wg_monitor,NULL))abort();pthread_detach(t);
}
#endif

#if LIFT_RUNTIME_TRACE
static uint64_t rt_wait_ids,rt_object_ids;
uint64_t lift_rt_object_id(void){return __atomic_add_fetch(&rt_object_ids,1,__ATOMIC_RELAXED);}
static _Thread_local uint64_t rt_wait_stack[16];
static _Thread_local unsigned rt_wait_depth;
uint64_t lift_rt_wait_begin(const void *object,uint64_t generation,uint64_t timeout) {
 uint64_t id=__atomic_add_fetch(&rt_wait_ids,1,__ATOMIC_RELAXED);
 uint64_t parent=rt_wait_depth && rt_wait_depth<=16?rt_wait_stack[rt_wait_depth-1]:0;
 lift_rt_emit(LIFT_RT_WAIT_BEGIN,id,generation,(uintptr_t)object,parent);
 lift_rt_emit(LIFT_RT_TIMEOUT,id,generation,(uintptr_t)object,timeout);
 if(rt_wait_depth<16)rt_wait_stack[rt_wait_depth]=id;
 else lift_rt_emit(LIFT_RT_PARENT,id,generation,(uintptr_t)object,UINT64_MAX);
 ++rt_wait_depth;return id;
}
void lift_rt_wait_end(uint64_t id,const void *object,uint64_t generation,int result) {
 lift_rt_emit(LIFT_RT_WAIT_END,id,generation,(uintptr_t)object,(uint64_t)(int64_t)result);
 if(rt_wait_depth)--rt_wait_depth;
}
#endif

#if LIFT_RUNTIME_TRACE
#include <stdatomic.h>
#ifndef __SWITCH__
#include <unistd.h>
#include <sys/syscall.h>
#endif
typedef struct {atomic_uint ready,retired;uint64_t tid,handle,entry;_Atomic uint64_t role;} RtNative;
static RtNative rt_natives[256];
static _Atomic unsigned rt_native_count;
static _Thread_local unsigned rt_native_index;
uint64_t lift_rt_native_created(uint64_t handle,uint64_t tid,uint64_t entry){
 unsigned i=atomic_fetch_add_explicit(&rt_native_count,1,memory_order_relaxed);
 if(i>=256){lift_rt_emit(LIFT_RT_UNTRACKED_NATIVE,tid,0,handle,1);return 0;}
 RtNative *r=&rt_natives[i];r->handle=handle;r->tid=tid;r->entry=entry;r->role=UINT64_MAX;
 atomic_store_explicit(&r->ready,1,memory_order_release);
 lift_rt_emit(LIFT_RT_NATIVE,tid,i+1,handle,UINT64_MAX);
 lift_rt_emit(LIFT_RT_NATIVE_ENTRY,tid,i+1,handle,entry);return i+1;
}
void lift_rt_native_register(uint64_t role){
 if(rt_native_index){if(role!=UINT64_MAX)atomic_store_explicit(&rt_natives[rt_native_index-1].role,role,memory_order_relaxed);return;}
 uint64_t handle=0,tid=0;
#ifdef __SWITCH__
 Thread *self=threadGetSelf();handle=self?self->handle:0;svcGetThreadId(&tid,CUR_THREAD_HANDLE);
#else
 tid=(uint64_t)syscall(SYS_gettid);
#endif
 unsigned n=atomic_load_explicit(&rt_native_count,memory_order_acquire);if(n>256)n=256;
 for(unsigned i=0;i<n;i++)if(atomic_load_explicit(&rt_natives[i].ready,memory_order_acquire) && !atomic_load(&rt_natives[i].retired) && rt_natives[i].tid==tid){rt_native_index=i+1;break;}
 if(!rt_native_index)rt_native_index=(unsigned)lift_rt_native_created(handle,tid,0);
 if(rt_native_index && role!=UINT64_MAX)atomic_store_explicit(&rt_natives[rt_native_index-1].role,role,memory_order_relaxed);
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
void lift_rt_native_before_close(uint64_t handle){
 unsigned n=atomic_load_explicit(&rt_native_count,memory_order_acquire);if(n>256)n=256;
 for(unsigned i=0;i<n;i++)if(atomic_load_explicit(&rt_natives[i].ready,memory_order_acquire) && !atomic_load(&rt_natives[i].retired) && rt_natives[i].handle==handle)rt_native_cpu(i,1);
}
void lift_rt_native_after_close(uint64_t handle,int result){
 unsigned n=atomic_load_explicit(&rt_native_count,memory_order_acquire);if(n>256)n=256;
 for(unsigned i=0;i<n;i++)if(atomic_load_explicit(&rt_natives[i].ready,memory_order_acquire) && !atomic_load(&rt_natives[i].retired) && rt_natives[i].handle==handle){
  lift_rt_emit(LIFT_RT_CLOSE_RESULT,rt_natives[i].tid,i+1,handle,(uint64_t)(int64_t)result);
  if(!result){atomic_store(&rt_natives[i].retired,1);lift_rt_emit(LIFT_RT_NATIVE_RETIRED,rt_natives[i].tid,i+1,handle,0);}
 }
}
void lift_rt_native_snapshot(void){
 unsigned n=atomic_load_explicit(&rt_native_count,memory_order_acquire);
 if(n>256){lift_rt_emit(LIFT_RT_UNTRACKED_NATIVE,0,0,0,n-256);n=256;}
#ifdef __SWITCH__
 lift_rt_emit(LIFT_RT_CPU_FREQUENCY,0,0,0,armGetSystemTickFreq());
 u64 tids[256];s32 count=0;Result list_rc=svcGetThreadList(&count,tids,256,CUR_PROCESS_HANDLE);
 lift_rt_emit(LIFT_RT_UNTRACKED_NATIVE,0,0,(uint64_t)(uint32_t)list_rc,(uint64_t)(uint32_t)count);
 if(!list_rc)for(unsigned j=0;j<(unsigned)count && j<256;j++){
  int found=0;for(unsigned i=0;i<n;i++)if(atomic_load_explicit(&rt_natives[i].ready,memory_order_acquire)&&rt_natives[i].tid==tids[j]){found=1;break;}
  if(!found)lift_rt_emit(LIFT_RT_UNTRACKED_NATIVE,tids[j],0,0,UINT64_MAX);
 }
#endif
 for(unsigned i=0;i<n;i++){
  RtNative *r=&rt_natives[i];if(!atomic_load_explicit(&r->ready,memory_order_acquire))continue;
  lift_rt_emit(LIFT_RT_NATIVE,r->tid,i+1,r->handle,r->role);
  lift_rt_emit(LIFT_RT_NATIVE_ENTRY,r->tid,i+1,r->handle,r->entry);
  if(atomic_load(&r->retired))lift_rt_emit(LIFT_RT_NATIVE_RETIRED,r->tid,i+1,r->handle,0);
  else rt_native_cpu(i,0);
 }
}
#endif
