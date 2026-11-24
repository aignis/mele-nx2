/* C1/C2 host contracts: native waiters on the real sceKernel*Sema HLE paths.
 * Expected values follow shadPS4 f952 core/libraries/kernel/threads/semaphore.cpp
 * (OrbisSem::Wait/Signal/Cancel), pending Investigador confirmation.
 * Waiter entry is synchronized explicitly: real pthread_cond_wait calls on
 * sema_changed are counted (--wrap) while sema_lock is still held, then the
 * checker takes sema_lock once, so every counted waiter is atomically parked.
 * Timeouts are safety bounds only, never performance requirements. */
#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <stdatomic.h>
#include <pthread.h>
#include <sched.h>
#include <time.h>
#include <sys/mman.h>
#include "lift_sync.h"
#include "hle_call.h"
uint8_t *guest;
#include "lift_threads.c"
#ifdef SEMA_TSAN_HOST
/* Native synchronization only: architectural guest bridges are never called. */
void ctx_switch(ThreadCtx *a,ThreadCtx *b){(void)a;(void)b;abort();}
uint64_t call_guest_thread(uint64_t a,uint64_t b,uint64_t c,uint64_t d,uint64_t e){(void)a;(void)b;(void)c;(void)d;(void)e;abort();}
uint64_t call_guest_cb(void*a,uint64_t b,uint64_t c,uint64_t d,uint64_t e,uint64_t f,uint64_t g){(void)a;(void)b;(void)c;(void)d;(void)e;(void)f;(void)g;abort();}
#endif
unsigned me1_trace_budget;
const uint8_t toc_blob_start[1]={0},toc_blob_end[1]={0};
const char filelist_start[1]={0},filelist_end[1]={0};
void *recomp_lookup_guest(uint64_t x){(void)x;return NULL;}
void me1_log(const char*a,uint64_t b){(void)a;(void)b;}
void me1_puts(const char*a){(void)a;}
void me1_memcpy_note(uint64_t a){(void)a;}
void me1_heapwatch_memcpy(uint64_t a,uint64_t b,uint64_t c){(void)a;(void)b;(void)c;}
int me1_math_dispatch_frame(const char*a,const uint64_t*b,uint64_t*c,uint64_t d,LiftHleResult*e){(void)a;(void)b;(void)c;(void)d;(void)e;return 0;}
int me1_gnm_dispatch(const char*a,const uint64_t*b,uint64_t*c){(void)a;(void)b;(void)c;return 0;}
int64_t host_sh_call(uint64_t op,uint64_t*b){(void)op;(void)b;return -1;}
int lift_videoout_port_ok(int32_t h){return h==1;}
uint64_t lift_videoout_vblank_count(void){return 0;}
uint64_t lift_videoout_tsc(void){return 0;}
extern int lift_equeue_dispatch(const char*,const uint64_t*,uint64_t*);

#define SCE_OK 0u
#define SCE_ETIMEDOUT 0x8002003cu
#define SCE_ECANCELED 0x80020055u
#define SAFETY_NS 3000000000ull

static uint64_t call(const char*n,uint64_t d,uint64_t s,uint64_t x,uint64_t c,uint64_t r8){
 uint64_t a[38]={0},out;a[5]=d;a[4]=s;a[3]=x;a[2]=c;a[10]=r8;
 if(lift_equeue_dispatch(n,a,&out))return out;
 return hle_dispatch(n,a);
}
static void p32(uint64_t p,uint32_t v){memcpy(guest+p,&v,4);}
static uint32_t g32(uint64_t p){uint32_t v;memcpy(&v,guest+p,4);return v;}

#ifdef WAKE_OLD_GLOBAL
static int is_sema_cond(pthread_cond_t *c){return c==&sema_changed.native;}
#else
static int is_sema_cond(pthread_cond_t *c){return lift_wake_owns(&sema_wake,c);}
#endif
int __real_pthread_cond_wait(pthread_cond_t*,pthread_mutex_t*);
static atomic_uint parked;
static _Thread_local int hold_after_wake;
static atomic_int old_suspended,old_resume;
/* Delay the old waiter before returning with its mutex owned. This models a
 * scheduling gap while allowing Delete/Create/Signal on the reused slot. */
static int after_wait(pthread_cond_t *c,pthread_mutex_t *m,int rc){
 if(is_sema_cond(c) && hold_after_wake){
  hold_after_wake=0;
  if(pthread_mutex_unlock(m))abort();
  atomic_store(&old_suspended,1);
  uint64_t until=lift_wait_clock_ns(0)+SAFETY_NS;
  while(!atomic_load(&old_resume)){if(lift_wait_clock_ns(0)>until)_exit(3);sched_yield();}
  if(pthread_mutex_lock(m))abort();
 }
 return rc;
}
int __wrap_pthread_cond_wait(pthread_cond_t *c,pthread_mutex_t *m){
 if(is_sema_cond(c))atomic_fetch_add(&parked,1); /* still under sema_lock */
 return after_wait(c,m,__real_pthread_cond_wait(c,m));
}
int __real_pthread_cond_timedwait(pthread_cond_t*,pthread_mutex_t*,const struct timespec*);
int __wrap_pthread_cond_timedwait(pthread_cond_t *c,pthread_mutex_t *m,const struct timespec *t){
 if(is_sema_cond(c))atomic_fetch_add(&parked,1); /* timed waiters, same rule */
 return after_wait(c,m,__real_pthread_cond_timedwait(c,m,t));
}

static int fails;
static void expect(const char *what,uint64_t got,uint64_t want){
 int ok=got==want;if(!ok)fails++;
 printf("CHECK %s got=0x%llx upstream=0x%llx %s\n",what,(unsigned long long)got,(unsigned long long)want,ok?"PASS":"FAIL");
}
static void expect_quiet(int ok){if(!ok){fails++;puts("CHECK quiet FAIL");}}
typedef struct { uint32_t id,need; uint64_t rc; atomic_int done; pthread_t th; } Waiter;
static void *waiter_main(void *p){
 Waiter *w=p;lift_preemptive_mode=1;                    /* native waiter, as a bound guest owner */
 w->rc=call("sceKernelWaitSema",w->id,w->need,0,0,0);   /* NULL timeout: infinite */
 atomic_store(&w->done,1);return NULL;
}
static void start(Waiter *w,uint32_t id,uint32_t need){
 w->id=id;w->need=need;w->rc=~0ull;atomic_store(&w->done,0);
 if(pthread_create(&w->th,NULL,waiter_main,w))abort();
}
static void await_parked(unsigned n){
 uint64_t until=lift_wait_clock_ns(0)+SAFETY_NS;
 while(atomic_load(&parked)<n){
  if(lift_wait_clock_ns(0)>until){printf("SETUP_FAIL waiters_not_parked=%u/%u\n",atomic_load(&parked),n);fflush(stdout);_exit(3);}
  sched_yield();
 }
 lift_mutex_lock(&sema_lock);lift_mutex_unlock(&sema_lock);
}
/* 1 if the waiter returned within the safety bound; a blocked waiter is left behind. */
static int flag_done(atomic_int *d){
 uint64_t until=lift_wait_clock_ns(0)+SAFETY_NS;
 while(!atomic_load(d)){if(lift_wait_clock_ns(0)>until)return 0;struct timespec t={0,1000000};nanosleep(&t,NULL);}
 return 1;
}
static int finished(Waiter *w){if(!flag_done(&w->done))return 0;pthread_join(w->th,NULL);return 1;}
static uint32_t make_sema(int init,int max){
 uint64_t rc=call("sceKernelCreateSema",0x3000,0x3100,0,(uint64_t)init,(uint64_t)max);
 if(rc){printf("SETUP_FAIL create rc=0x%llx\n",(unsigned long long)rc);fflush(stdout);_exit(3);}
 return g32(0x3000);
}
/* Zero timeout: take tokens only if immediately available (upstream Wait with *timeout==0). */
static uint64_t try_take(uint32_t id,uint32_t need){p32(0x3200,0);return call("sceKernelWaitSema",id,need,0x3200,0,0);}

/* C1: CancelSema(S,setCount=3,&n) releases the parked waiter with ECANCELED, n=1, count=3. */
static void case_cancel(void){
 uint32_t id=make_sema(0,8);Waiter w;start(&w,id,1);await_parked(1);
 p32(0x3300,0xffffffffu);
 expect("cancel.rc",call("sceKernelCancelSema",id,3,0x3300,0,0),SCE_OK);
 int fin=finished(&w);expect("cancel.waiter_released",(uint64_t)fin,1);
 if(fin)expect("cancel.waiter_rc",w.rc,SCE_ECANCELED);
 expect("cancel.num_waiters",g32(0x3300),1);
 if(fin){
  for(int i=0;i<3;i++)expect("cancel.token_from_setcount",try_take(id,1),SCE_OK);
  expect("cancel.no_fourth_token",try_take(id,1),SCE_ETIMEDOUT);
 }
}
/* C2: SignalSema(S,2) releases two parked need-1 waiters. */
static void case_signal2(void){
 uint32_t id=make_sema(0,8);Waiter a,b;start(&a,id,1);start(&b,id,1);await_parked(2);
 expect("signal2.rc",call("sceKernelSignalSema",id,2,0,0,0),SCE_OK);
 int fa=finished(&a),fb=finished(&b);
 expect("signal2.waiters_released",(uint64_t)(fa+fb),2);
 if(fa)expect("signal2.waiter_a_rc",a.rc,SCE_OK);
 if(fb)expect("signal2.waiter_b_rc",b.rc,SCE_OK);
}
/* C2b: a need-2 waiter is not released by one token, and is released by the second. */
static void case_need2(void){
 uint32_t id=make_sema(0,8);Waiter w;start(&w,id,2);await_parked(1);
 unsigned before=atomic_load(&parked);
 expect("need2.signal1_rc",call("sceKernelSignalSema",id,1,0,0,0),SCE_OK);
 /* Synchronize on the waiter, not on time: it either re-parks (rechecked predicate) or returns. */
 uint64_t until=lift_wait_clock_ns(0)+SAFETY_NS;
 while(!atomic_load(&w.done) && atomic_load(&parked)==before){if(lift_wait_clock_ns(0)>until)break;sched_yield();}
 lift_mutex_lock(&sema_lock);lift_mutex_unlock(&sema_lock);
 expect("need2.not_released_by_one_token",(uint64_t)atomic_load(&w.done),0);
 if(!atomic_load(&w.done))expect("need2.signal2_rc",call("sceKernelSignalSema",id,1,0,0,0),SCE_OK);
 int fin=finished(&w);expect("need2.released_after_two_tokens",(uint64_t)fin,1);
 if(fin)expect("need2.waiter_rc",w.rc,SCE_OK);
 expect("need2.no_leftover_token",try_take(id,1),SCE_ETIMEDOUT);
}
#define SCE_ESRCH 0x80020003u
#define SCE_EACCES 0x8002000du
#define SCE_EBUSY 0x80020010u
#define SCE_EINVAL 0x80020016u
static uint32_t create_raw(uint64_t name,uint64_t attr,int init,int max,uint64_t *rc){
 *rc=call("sceKernelCreateSema",0x3000,name,attr,(uint64_t)init,(uint64_t)max);return g32(0x3000);
}
static uint32_t make_sema_attr(int init,int max,uint64_t attr){uint64_t rc;uint32_t id=create_raw(0x3100,attr,init,max,&rc);if(rc){printf("SETUP_FAIL create rc=0x%llx\n",(unsigned long long)rc);_exit(3);}return id;}
static void errors_and_counts(int native){
 uint64_t rc;
 create_raw(0,1,0,1,&rc);expect("err.create_null_name",rc,SCE_EINVAL);
 create_raw(0x3100,3,0,1,&rc);expect("err.create_attr3",rc,SCE_EINVAL);
 create_raw(0x3100,1,-1,1,&rc);expect("err.create_negative_init",rc,SCE_EINVAL);
 create_raw(0x3100,1,0,0,&rc);expect("err.create_zero_max",rc,SCE_EINVAL);
 create_raw(0x3100,1,3,2,&rc);expect("err.create_init_over_max",rc,SCE_EINVAL);
 expect("err.signal_esrch",call("sceKernelSignalSema",0,1,0,0,0),SCE_ESRCH);
 expect("err.wait_esrch",call("sceKernelWaitSema",SEMA_MAX-1,1,0,0,0),SCE_ESRCH);
 p32(0x3600,1234);
 expect("err.wait_esrch_timeout_rc",call("sceKernelWaitSema",SEMA_MAX-1,1,0x3600,0,0),SCE_ESRCH);
 expect("err.wait_esrch_timeout_intact",g32(0x3600),1234);
 expect("err.poll_esrch",call("sceKernelPollSema",0,1,0,0,0),SCE_ESRCH);
 expect("err.cancel_esrch",call("sceKernelCancelSema",SEMA_MAX-1,0,0,0,0),SCE_ESRCH);
 expect("err.delete_esrch",call("sceKernelDeleteSema",SEMA_MAX-1,0,0,0,0),SCE_ESRCH);
 uint32_t id=make_sema_attr(2,2,1);
 expect("max.signal_over_max",call("sceKernelSignalSema",id,1,0,0,0),SCE_EINVAL);
 expect("count.poll_need2",call("sceKernelPollSema",id,2,0,0,0),SCE_OK);
 expect("count.poll_empty",call("sceKernelPollSema",id,1,0,0,0),SCE_EBUSY);
 expect("count.signal2",call("sceKernelSignalSema",id,2,0,0,0),SCE_OK);
 expect("count.wait_need2_immediate",call("sceKernelWaitSema",id,2,0,0,0),SCE_OK);
 expect("count.poll_after_need2",call("sceKernelPollSema",id,1,0,0,0),SCE_EBUSY);
 int n=-1;p32(0x3300,0x55);
 expect("cancel.negative_setcount_rc",call("sceKernelCancelSema",id,(uint64_t)-1,0x3300,0,0),SCE_OK);
 expect("cancel.no_waiters_count",g32(0x3300),0);(void)n;
 expect("cancel.negative_restores_init",call("sceKernelPollSema",id,2,0,0,0),SCE_OK);
 expect("delete.rc",call("sceKernelDeleteSema",id,0,0,0,0),SCE_OK);
 expect("delete.signal_after_esrch",call("sceKernelSignalSema",id,1,0,0,0),SCE_ESRCH);
 (void)native;
}
static atomic_int finish_seq;
typedef struct { Waiter w; int slot,prio,order; uint32_t timeout; int use_timeout,hold_wake; } OWaiter;
static void *owaiter_main(void *p){
 OWaiter *o=p;lift_preemptive_mode=1;
 g_current_idx=o->slot;hold_after_wake=o->hold_wake;
 if(o->use_timeout){p32(0x3400+0x10*(uint64_t)(o->slot+1),o->timeout);o->w.rc=call("sceKernelWaitSema",o->w.id,o->w.need,0x3400+0x10*(uint64_t)(o->slot+1),0,0);o->timeout=g32(0x3400+0x10*(uint64_t)(o->slot+1));}
 else o->w.rc=call("sceKernelWaitSema",o->w.id,o->w.need,0,0,0);
 o->order=atomic_fetch_add(&finish_seq,1);atomic_store(&o->w.done,1);return NULL;
}
static void ostart(OWaiter *o,uint32_t id,int need,int slot,int prio){
 o->w.id=id;o->w.need=(uint32_t)need;o->w.rc=~0ull;o->slot=slot;o->prio=prio;o->order=-1;atomic_store(&o->w.done,0);
 lift_mutex_lock(&thread_lock);
 if(slot>=0){g_threads[slot].ps4_priority=prio;g_threads[slot].state=TH_RUNNING;}
 else main_ps4_priority=prio;
 lift_mutex_unlock(&thread_lock);
 unsigned before=atomic_load(&parked);
 if(pthread_create(&o->w.th,NULL,owaiter_main,o))abort();
 await_parked(before+1);
}
static void case_regress(void){
 errors_and_counts(1);
 /* timeout: no token -> ETIMEDOUT, remaining 0, waiter unlinked (later token stays). */
 uint32_t id=make_sema_attr(0,8,1);p32(0x3500,20000);
 expect("timeout.rc",call("sceKernelWaitSema",id,1,0x3500,0,0),SCE_ETIMEDOUT);
 expect("timeout.remaining_zero",g32(0x3500),0);
 expect("timeout.signal",call("sceKernelSignalSema",id,1,0,0,0),SCE_OK);
 expect("timeout.waiter_unlinked_token_kept",call("sceKernelPollSema",id,1,0,0,0),SCE_OK);
 /* signalled before timeout: OK and remaining time not larger than requested. */
 OWaiter t={0};t.use_timeout=1;t.timeout=2000000;ostart(&t,id,1,0,700);
 expect("timedwait.signal",call("sceKernelSignalSema",id,1,0,0,0),SCE_OK);
 expect("timedwait.released",(uint64_t)finished(&t.w),1);expect("timedwait.rc",t.w.rc,SCE_OK);
 expect("timedwait.remaining_strict",(uint64_t)(t.timeout>0 && t.timeout<2000000),1);
 /* delete + recreate: parked waiter gets EACCES and never consumes the new object's tokens. */
 OWaiter d={0};d.hold_wake=1;ostart(&d,id,1,1,700);
 expect("delete.parked_rc",call("sceKernelDeleteSema",id,0,0,0,0),SCE_OK);
 uint64_t hold_limit=lift_wait_clock_ns(0)+SAFETY_NS;
 while(!atomic_load(&old_suspended)){if(lift_wait_clock_ns(0)>hold_limit)_exit(3);sched_yield();}
 uint32_t id2=make_sema_attr(0,8,1);
 expect("recreate.reuses_slot",(uint64_t)(id2==id),1);
 expect("recreate.signal",call("sceKernelSignalSema",id2,1,0,0,0),SCE_OK);
 expect("recreate.old_not_resumed",(uint64_t)atomic_load(&d.w.done),0);
 atomic_store(&old_resume,1);
 expect("delete.waiter_released",(uint64_t)finished(&d.w),1);expect("delete.waiter_eacces",d.w.rc,SCE_EACCES);
 expect("recreate.token_kept_after_old_return",call("sceKernelPollSema",id2,1,0,0,0),SCE_OK);
 /* FIFO grant order (attr 1). */
 atomic_store(&finish_seq,0);OWaiter f[3]={0};
 for(int i=0;i<3;i++){f[i].use_timeout=0;ostart(&f[i],id2,1,2+i,900-100*i);}
 for(int i=0;i<3;i++){expect("fifo.signal",call("sceKernelSignalSema",id2,1,0,0,0),SCE_OK);expect("fifo.released",(uint64_t)finished(&f[i].w),1);}
 for(int i=0;i<3;i++)expect("fifo.order",(uint64_t)f[i].order,(uint64_t)i);
 /* Priority grant order (attr 0): lower number first, equal priority keeps arrival order. */
 uint32_t idp=make_sema_attr(0,8,0);atomic_store(&finish_seq,0);OWaiter q[4]={0};int pr[4]={900,300,600,300};
 for(int i=0;i<4;i++){q[i].use_timeout=0;ostart(&q[i],idp,1,5+i,pr[i]);}
 int want[4]={3,0,2,1};               /* 300(first), 300(second), 600, 900 */
 for(int i=0;i<4;i++){
  expect("prio.signal",call("sceKernelSignalSema",idp,1,0,0,0),SCE_OK);
  uint64_t until=lift_wait_clock_ns(0)+SAFETY_NS;while(atomic_load(&finish_seq)<=i && lift_wait_clock_ns(0)<until)sched_yield();
 }
 for(int i=0;i<4;i++){expect("prio.released",(uint64_t)finished(&q[i].w),1);expect("prio.order",(uint64_t)q[i].order,(uint64_t)want[i]);}
 /* Skip: a need-3 head does not block a later need-1 waiter (OrbisSem::Signal continue). */
 uint32_t ids=make_sema_attr(0,8,1);OWaiter big={0},small={0};big.use_timeout=small.use_timeout=0;
 ostart(&big,ids,3,9,700);ostart(&small,ids,1,10,700);
 expect("skip.signal1",call("sceKernelSignalSema",ids,1,0,0,0),SCE_OK);
 expect("skip.small_released",(uint64_t)finished(&small.w),1);expect("skip.small_rc",small.w.rc,SCE_OK);
 expect("skip.big_still_parked",(uint64_t)atomic_load(&big.w.done),0);
 expect("skip.signal3",call("sceKernelSignalSema",ids,3,0,0,0),SCE_OK);
 expect("skip.big_released",(uint64_t)finished(&big.w),1);expect("skip.big_rc",big.w.rc,SCE_OK);
 expect("skip.no_leftover",call("sceKernelPollSema",ids,1,0,0,0),SCE_EBUSY);
}
/* Priority is captured at entry, not re-read/re-sorted when Setprio changes metadata. */
static void case_snapshot(void){
 for(int changed=0;changed<2;changed++){
  uint32_t id=make_sema_attr(0,8,2);OWaiter b={0},a={0};atomic_store(&finish_seq,0);
  ostart(&b,id,1,20,900);
  if(changed)expect("snapshot.setprio_B50",call("scePthreadSetprio",21,50,0,0,0),SCE_OK);
  ostart(&a,id,1,21,100);
  /* Time must elapse before signaling to make timeout writeback observable;
   * no wall-clock completion threshold is used as a performance assertion. */
  expect("snapshot.signal_A",call("sceKernelSignalSema",id,1,0,0,0),SCE_OK);
  expect("snapshot.A_first",(uint64_t)finished(&a.w),1);
  expect("snapshot.B_still_parked",(uint64_t)atomic_load(&b.w.done),0);
  expect("snapshot.A_rc",a.w.rc,SCE_OK);expect("snapshot.A_order",(uint64_t)a.order,0);
  expect("snapshot.signal_B",call("sceKernelSignalSema",id,1,0,0,0),SCE_OK);
  expect("snapshot.B_released",(uint64_t)finished(&b.w),1);expect("snapshot.B_rc",b.w.rc,SCE_OK);
  expect("snapshot.B_order",(uint64_t)b.order,1);
  expect("snapshot.delete",call("sceKernelDeleteSema",id,0,0,0,0),SCE_OK);
 }
 /* attr=2 plus strictly positive, decreased timeout. */
 uint32_t id=make_sema_attr(0,8,2);OWaiter t={0};t.use_timeout=1;t.timeout=2000000;
 uint64_t begin=lift_wait_clock_ns(0);ostart(&t,id,1,22,100);
 while(lift_wait_clock_ns(0)-begin<2000000ull)sched_yield();
 expect("prio_timeout.signal",call("sceKernelSignalSema",id,1,0,0,0),SCE_OK);
 expect("prio_timeout.released",(uint64_t)finished(&t.w),1);expect("prio_timeout.rc",t.w.rc,SCE_OK);
 expect("prio_timeout.remaining_strict",(uint64_t)(t.timeout>0 && t.timeout<2000000),1);
}
static void case_esrch(void){
 p32(0x7000,1234);
 /* An unchanged value alone would miss a forbidden write of identical bytes. */
 if(mprotect(guest+0x7000,4096,PROT_READ))abort();
 expect("esrch.readonly_timeout_rc",call("sceKernelWaitSema",SEMA_MAX-1,1,0x7000,0,0),SCE_ESRCH);
 expect("esrch.timeout_intact",g32(0x7000),1234);
 if(mprotect(guest+0x7000,4096,PROT_READ|PROT_WRITE))abort();
}
#define RACE_ITERATIONS 10000
static uint32_t race_id;
static atomic_int race_go,race_stop,race_poll_done,race_block_done;
static atomic_uint race_set_ops;
static void race_check(int ok){if(!ok){fputs("SETUP_FAIL race operation\n",stderr);abort();}}
static void race_start(void){while(!atomic_load(&race_go))sched_yield();}
static void *race_setter(void *unused){
 (void)unused;lift_preemptive_mode=1;race_start();unsigned n=0;
 do{
  uint32_t pr=(n&1)?767:256;p32(0x6000,pr);
  for(int target=0;target<2;target++){
   uint64_t handle=target?0x100:31;
   race_check(call("scePthreadSetprio",handle,pr,0,0,0)==SCE_OK);
   race_check(call("scePthreadSetschedparam",handle,1,0x6000,0,0)==SCE_OK);
  }
  n++;atomic_fetch_add(&race_set_ops,1);
 }while(n<RACE_ITERATIONS || !atomic_load(&race_stop));
 return NULL;
}
static void *race_poller(void *unused){
 (void)unused;g_current_idx=30;lift_preemptive_mode=1;race_start();
 for(int i=0;i<RACE_ITERATIONS;i++){
  p32(0x6010,0);uint64_t rc=call("sceKernelWaitSema",race_id,1,0x6010,0,0);
  race_check(rc==SCE_OK || rc==SCE_ETIMEDOUT);
  rc=call("sceKernelPollSema",race_id,1,0,0,0);race_check(rc==SCE_OK || rc==SCE_EBUSY);
 }
 atomic_store(&race_poll_done,1);return NULL;
}
static void *race_blocker(void *unused){
 (void)unused;g_current_idx=-1;lift_preemptive_mode=1;race_start();
 for(int i=0;i<RACE_ITERATIONS;i++){
  g_current_idx=(i&1)?-1:30;
  race_check(call("sceKernelWaitSema",race_id,1,0,0,0)==SCE_OK);
  atomic_fetch_add(&race_block_done,1);
 }
 return NULL;
}
static void case_race(void){
 race_id=make_sema_attr(0,8,2);
 lift_mutex_lock(&thread_lock);g_threads[30].state=TH_RUNNING;g_threads[30].ps4_priority=700;lift_mutex_unlock(&thread_lock);
 pthread_t setter,poller,blocker;
 if(pthread_create(&setter,NULL,race_setter,NULL) || pthread_create(&poller,NULL,race_poller,NULL) || pthread_create(&blocker,NULL,race_blocker,NULL))abort();
 atomic_store(&race_go,1);uint64_t until=lift_wait_clock_ns(0)+60000000000ull;
 while(atomic_load(&race_block_done)<RACE_ITERATIONS){
  /* Only signal an enqueued blocking waiter; the poller cannot steal grants. */
  lift_mutex_lock(&sema_lock);int queued=g_semas[race_id].waiters!=NULL;lift_mutex_unlock(&sema_lock);
  if(queued)race_check(call("sceKernelSignalSema",race_id,1,0,0,0)==SCE_OK);
  if(lift_wait_clock_ns(0)>until){fputs("SETUP_FAIL race watchdog\n",stderr);_exit(3);}sched_yield();
 }
 pthread_join(blocker,NULL);pthread_join(poller,NULL);atomic_store(&race_stop,1);pthread_join(setter,NULL);
 expect("race.poll_iterations",atomic_load(&race_poll_done)?RACE_ITERATIONS:0,RACE_ITERATIONS);
 expect("race.block_iterations",atomic_load(&race_block_done),RACE_ITERATIONS);
 expect("race.setter_iterations_ge_10000",atomic_load(&race_set_ops)>=RACE_ITERATIONS,1);
 printf("RACE_ITERATIONS poll=%d block=%d setter=%u\n",RACE_ITERATIONS,RACE_ITERATIONS,atomic_load(&race_set_ops));
}
/* Wake storm: STORM_N waiters, each looping STORM_ITER infinite waits on its own semaphore while
 * the main thread signals them round-robin. Every grant must arrive (no lost wakeup, no deadlock);
 * `parked` counts every condition-wait entry on the semaphore domain, so parks/grant measures
 * how many waiters each signal wakes (old global cond: all parked waiters; sharded: its own). */
#define STORM_N 8
#define STORM_ITER 1500
typedef struct { uint32_t id; atomic_int done; unsigned ok; pthread_t th; } StormWaiter;
static void *storm_main(void *p){StormWaiter *w=p;lift_preemptive_mode=1;
 for(unsigned i=0;i<STORM_ITER;i++)if(call("sceKernelWaitSema",w->id,1,0,0,0)==SCE_OK)w->ok++;
 atomic_store(&w->done,1);return NULL;}
static void case_storm(void){
 StormWaiter w[STORM_N];
 for(int i=0;i<STORM_N;i++){w[i].id=make_sema(0,1<<20);w[i].ok=0;atomic_store(&w[i].done,0);}
 for(int i=0;i<STORM_N;i++)if(pthread_create(&w[i].th,NULL,storm_main,&w[i]))abort();
 await_parked(STORM_N);unsigned base=atomic_load(&parked);
 uint64_t t0=lift_wait_clock_ns(0);
 for(unsigned r=0;r<STORM_ITER;r++)for(int i=0;i<STORM_N;i++){
  expect_quiet(call("sceKernelSignalSema",w[i].id,1,0,0,0)==SCE_OK);
  if(!(r&15))sched_yield();
 }
 int all=1;for(int i=0;i<STORM_N;i++){int f=flag_done(&w[i].done);all&=f;if(f)pthread_join(w[i].th,NULL);}
 unsigned grants=0;for(int i=0;i<STORM_N;i++)grants+=w[i].ok;
 uint64_t ns=lift_wait_clock_ns(0)-t0;unsigned parks=atomic_load(&parked)-base;
 expect("storm.all_waiters_finished",(uint64_t)all,1);
 expect("storm.all_grants_delivered",grants,STORM_N*STORM_ITER);
 printf("WAKE_STORM waiters=%d grants=%u parks=%u parks_per_grant=%.3f ms=%.1f\n",STORM_N,grants,parks,(double)parks/grants,ns/1e6);
}
/* Backoff on one core: while another bound guest thread is runnable (busy, not blocked),
 * native_backoff must yield instead of sleeping; once it has completed, sleeps resume. */
static atomic_int busy_stop,busy_bound;
static void *busy_main(void *p){int idx=(int)(intptr_t)p;if(me1_threads_bind_current(idx))abort();atomic_store(&busy_bound,1);
 while(!atomic_load(&busy_stop))sched_yield();me1_threads_complete_current(0);return NULL;}
static void case_backoff(void){
 int idx=me1_thread_create(0x1100,0);if(idx<0)abort();
 pthread_t b;if(pthread_create(&b,NULL,busy_main,(void*)(intptr_t)idx))abort();
 while(!atomic_load(&busy_bound))sched_yield();
 unsigned long long s0=lift_native_sleeps,y0=lift_native_yields;native_backoff_rounds=0;
 for(int i=0;i<2048;i++)native_backoff();
 unsigned long long busy_sleeps=lift_native_sleeps-s0,busy_yields=lift_native_yields-y0;
 atomic_store(&busy_stop,1);pthread_join(b,NULL);
 unsigned long long s1=lift_native_sleeps;native_backoff_rounds=0;
 for(int i=0;i<256;i++)native_backoff();
 unsigned long long idle_sleeps=lift_native_sleeps-s1;
 printf("WAKE_BACKOFF busy_rounds=2048 busy_sleeps=%llu busy_yields=%llu idle_rounds=256 idle_sleeps=%llu\n",busy_sleeps,busy_yields,idle_sleeps);
 expect("backoff.idle_still_sleeps",idle_sleeps>=200,1);
#ifndef WAKE_OLD_GLOBAL
 expect("backoff.busy_sleeps_bounded",busy_sleeps<=2048/32+1,1);
#endif
}
/* Cooperative mode (ME1_NATIVE_THREADS unset): same counts/errors, retained 64-yield deviation. */
static void case_coop(void){
 expect("coop.mode",(uint64_t)lift_preemptive_mode,0);
 errors_and_counts(0);
 uint32_t id=make_sema_attr(0,8,1);
 expect("coop.null_timeout_bounded",call("sceKernelWaitSema",id,1,0,0,0),SCE_ETIMEDOUT);
 p32(0x3500,5);
 expect("coop.timeout_value_ignored_rc",call("sceKernelWaitSema",id,1,0x3500,0,0),SCE_ETIMEDOUT);
 expect("coop.no_writeback",g32(0x3500),5);
 expect("coop.signal",call("sceKernelSignalSema",id,1,0,0,0),SCE_OK);
 expect("coop.waiters_unlinked_token_kept",call("sceKernelWaitSema",id,1,0,0,0),SCE_OK);
 expect("coop.signal3",call("sceKernelSignalSema",id,3,0,0,0),SCE_OK);
 expect("coop.need2",call("sceKernelWaitSema",id,2,0,0,0),SCE_OK);
 expect("coop.need2_short",call("sceKernelWaitSema",id,2,0,0,0),SCE_ETIMEDOUT);
 expect("coop.need1_rest",call("sceKernelPollSema",id,1,0,0,0),SCE_OK);
 expect("coop.legacy_wait_esrch",(uint64_t)(int64_t)me1_sema_wait(SEMA_MAX-1,4),(uint64_t)(int64_t)-1);
}
int main(int argc,char **argv){
 setvbuf(stdout,NULL,_IOLBF,0);
 guest=mmap(NULL,LIFT_GUEST_SIZE,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);if(guest==MAP_FAILED)abort();
 memcpy(guest+0x3100,"c1c2",5);
 me1_threads_init(0x5000000);
 const char *c=argc>1?argv[1]:"";
 int coop=!strcmp(c,"coop");
 if(coop ? native_enabled : (!native_enabled || me1_native_main_start()))abort();
 if(!strcmp(c,"cancel"))case_cancel();
 else if(!strcmp(c,"signal2"))case_signal2();
 else if(!strcmp(c,"need2"))case_need2();
 else if(!strcmp(c,"regress"))case_regress();
 else if(!strcmp(c,"snapshot"))case_snapshot();
 else if(!strcmp(c,"esrch"))case_esrch();
 else if(!strcmp(c,"race"))case_race();
 else if(!strcmp(c,"storm"))case_storm();
 else if(!strcmp(c,"backoff"))case_backoff();
 else if(coop)case_coop();
 else{puts("usage: cancel|signal2|need2|regress|snapshot|esrch|race|coop");return 2;}
 printf("CASE %s %s fails=%d\n",c,fails?"FAIL":"PASS",fails);fflush(stdout);
 _exit(fails?1:0); /* blocked waiters may remain; never join them */
}
