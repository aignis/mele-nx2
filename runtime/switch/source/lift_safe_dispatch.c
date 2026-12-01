// SPDX-License-Identifier: GPL-2.0-or-later
#include "lift_safe_dispatch.h"
#if defined(LIFT_SAFE_PARTIAL_MODE) && LIFT_SAFE_PARTIAL_MODE
#include "partial-mode.h"
#endif
#if defined(LIFT_SAFE_DISPATCH) && LIFT_SAFE_DISPATCH
#include <string.h>
#ifdef __SWITCH__
#include <switch.h>
#else
#include <sched.h>
#endif
#define STOP (UINT64_C(1)<<63)
static _Thread_local struct { LiftSafeState *state; unsigned producer; LiftSafeAbort abort; void *cookie; uint64_t host_fpcr,host_fpsr; unsigned failed_profile; } binding;
/* A route without a producer binding cannot prove quiescence. It latches a
 * process-wide CPU record and blocks future admissions; no reset during a run. */
static _Atomic unsigned orphan_state;
static LiftSafeFrame orphan_fault;
static void orphan_record(LiftSafeFrame *f){
 unsigned expected=0;if(atomic_compare_exchange_strong_explicit(&orphan_state,&expected,1,memory_order_acq_rel,memory_order_relaxed)){orphan_fault=*f;atomic_store_explicit(&orphan_state,2,memory_order_release);}
}
int lift_safe_orphan_snapshot(LiftSafeFrame *out){
 if(!out || atomic_load_explicit(&orphan_state,memory_order_acquire)!=2)return 0;
 *out=orphan_fault;return 1;
}
int lift_safe_init(LiftSafeState *s,const LiftSafeRow *r,size_t n,uint64_t required){
 if(!s || !r || !n)return 0;
#if !defined(LIFT_SAFE_PARTIAL_MODE) || !LIFT_SAFE_PARTIAL_MODE
 if(!required)return 0;
#endif
#ifndef LIFT_SAFE_TEST_ONLY
 /* Production metadata can only be the linker's read-only exact-address rows.
  * TEST_ONLY accepts fixture arrays; it is not an activation certificate. */
 extern const LiftSafeRow __lift_safe_rows_v2_begin[],__lift_safe_rows_v2_end[];
 uintptr_t begin=(uintptr_t)__lift_safe_rows_v2_begin,end=(uintptr_t)__lift_safe_rows_v2_end;
 if(end<begin || (end-begin)%sizeof *r || r!=__lift_safe_rows_v2_begin || n!=(end-begin)/sizeof *r)return 0;
#endif
 for(size_t i=0;i<n;i++){
  if(!lift_safe_relative_host(&r[i].host_rel) || !r[i].rip || !r[i].owner || r[i].kind<1 || r[i].kind>3 || r[i].abi!=(LIFT_SAFE_ABI_TAG|r[i].kind) || (i && r[i-1].rip>r[i].rip))return 0;
  if(r[i].kind==LIFT_SAFE_ENTRY && r[i].owner!=r[i].rip)return 0;
 }
 memset(s,0,sizeof *s);s->rows=r;s->count=n;s->required=required;return 1;
}
int lift_safe_set_profile(LiftSafeState *s,LiftSafeProfile p,void *cookie){
 if(atomic_load_explicit(&s->armed,memory_order_acquire))return 0;
 s->profile=p;s->profile_cookie=cookie;return 1;
}
int lift_safe_register(LiftSafeState *s,unsigned p){
#if defined(LIFT_SAFE_PARTIAL_MODE) && LIFT_SAFE_PARTIAL_MODE
 (void)s;(void)p;return 0; /* Inventory is explicitly unknown. */
#endif
 if(p>=64 || atomic_load_explicit(&s->armed,memory_order_acquire))return 0;
 uint64_t bit=UINT64_C(1)<<p;if(!(s->required&bit))return 0;
 return !(atomic_fetch_or_explicit(&s->registered,bit,memory_order_acq_rel)&bit);
}
int lift_safe_arm(LiftSafeState *s){
 if(atomic_load_explicit(&s->registered,memory_order_acquire)!=s->required || atomic_load_explicit(&s->admission,memory_order_acquire))return 0;
 unsigned expected=0;return atomic_compare_exchange_strong_explicit(&s->armed,&expected,1,memory_order_release,memory_order_relaxed);
}
int lift_safe_enter(LiftSafeState *s){
 if(!atomic_load_explicit(&s->armed,memory_order_acquire) || atomic_load_explicit(&orphan_state,memory_order_acquire))return 0;
 uint64_t v=atomic_load_explicit(&s->admission,memory_order_acquire);
 do{if(v&STOP || v==STOP-1)return 0;}while(!atomic_compare_exchange_weak_explicit(&s->admission,&v,v+1,memory_order_acq_rel,memory_order_acquire));if(atomic_load_explicit(&orphan_state,memory_order_acquire)){lift_safe_leave(s);return 0;}return 1;
}
void lift_safe_leave(LiftSafeState *s){
 uint64_t v=atomic_load_explicit(&s->admission,memory_order_acquire);
 do{if(!(v&~STOP))return;}while(!atomic_compare_exchange_weak_explicit(&s->admission,&v,v-1,memory_order_acq_rel,memory_order_acquire));
}
int lift_safe_stop_requested(const LiftSafeState *s){return !!(atomic_load_explicit(&s->admission,memory_order_acquire)&STOP) || atomic_load_explicit(&orphan_state,memory_order_acquire)!=0;}
void lift_safe_request_stop(LiftSafeState *s){
 atomic_fetch_or_explicit(&s->admission,STOP,memory_order_acq_rel);
 unsigned expected=LIFT_SAFE_RUNNING;atomic_compare_exchange_strong_explicit(&s->phase,&expected,LIFT_SAFE_STOPPING,memory_order_release,memory_order_relaxed);
}
int lift_safe_acknowledge(LiftSafeState *s,unsigned p){
#if defined(LIFT_SAFE_PARTIAL_MODE) && LIFT_SAFE_PARTIAL_MODE
 (void)s;(void)p;return 0;
#endif
 if(p>=64 || !lift_safe_stop_requested(s))return 0;
 uint64_t bit=UINT64_C(1)<<p;if(!(atomic_load_explicit(&s->registered,memory_order_acquire)&bit))return 0;
 atomic_fetch_or_explicit(&s->acknowledged,bit,memory_order_release);return 1;
}
unsigned lift_safe_poll(LiftSafeState *s,int expired){
#if defined(LIFT_SAFE_PARTIAL_MODE) && LIFT_SAFE_PARTIAL_MODE
 (void)expired;if(lift_safe_stop_requested(s))atomic_store(&s->phase,LIFT_SAFE_PARTIAL);return atomic_load(&s->phase);
#endif
 if(atomic_load_explicit(&orphan_state,memory_order_acquire)){
  lift_safe_request_stop(s);atomic_store_explicit(&s->phase,LIFT_SAFE_PARTIAL,memory_order_release);return LIFT_SAFE_PARTIAL;
 }
 unsigned phase=atomic_load_explicit(&s->phase,memory_order_acquire);
 if(phase==LIFT_SAFE_RUNNING && lift_safe_stop_requested(s)){
  unsigned prior=LIFT_SAFE_RUNNING;atomic_compare_exchange_strong_explicit(&s->phase,&prior,LIFT_SAFE_STOPPING,memory_order_acq_rel,memory_order_acquire);phase=atomic_load_explicit(&s->phase,memory_order_acquire);
 }
 if(phase==LIFT_SAFE_CLEAN || phase==LIFT_SAFE_PARTIAL || !lift_safe_stop_requested(s))return phase;
 if(phase==LIFT_SAFE_QUIESCENT || phase==LIFT_SAFE_CLOSING){
  if(expired)atomic_compare_exchange_strong_explicit(&s->phase,&phase,LIFT_SAFE_PARTIAL,memory_order_acq_rel,memory_order_acquire);
  return atomic_load_explicit(&s->phase,memory_order_acquire);
 }
 unsigned desired=expired?LIFT_SAFE_PARTIAL:((!atomic_load_explicit(&orphan_state,memory_order_acquire) && atomic_load_explicit(&s->admission,memory_order_acquire)==STOP && !atomic_load_explicit(&s->unwinding,memory_order_acquire) && atomic_load_explicit(&s->acknowledged,memory_order_acquire)==s->required)?LIFT_SAFE_QUIESCENT:LIFT_SAFE_STOPPING);
 while(phase==LIFT_SAFE_STOPPING && !atomic_compare_exchange_weak_explicit(&s->phase,&phase,desired,memory_order_acq_rel,memory_order_acquire)){}
 return atomic_load_explicit(&s->phase,memory_order_acquire);
}
int lift_safe_close_once(LiftSafeState *s,int(*close_resources)(void*),void *cookie){
#if defined(LIFT_SAFE_PARTIAL_MODE) && LIFT_SAFE_PARTIAL_MODE
 (void)s;(void)close_resources;(void)cookie;return 0; /* No teardown in this mode. */
#endif
 /* Invoke on a dedicated closer thread. The supervisor must remain free to poll
  * the deadline: a blocked close callback is CLOSING, never CLEAN. */
 if(!close_resources || atomic_load_explicit(&orphan_state,memory_order_acquire) || lift_safe_poll(s,0)!=LIFT_SAFE_QUIESCENT)return 0;
 unsigned expected=0;if(!atomic_compare_exchange_strong_explicit(&s->close_claimed,&expected,1,memory_order_acq_rel,memory_order_relaxed))return 0;
 expected=LIFT_SAFE_QUIESCENT;if(!atomic_compare_exchange_strong_explicit(&s->phase,&expected,LIFT_SAFE_CLOSING,memory_order_acq_rel,memory_order_acquire))return 0;
 int ok=close_resources(cookie);expected=LIFT_SAFE_CLOSING;
 atomic_compare_exchange_strong_explicit(&s->phase,&expected,ok && !atomic_load_explicit(&orphan_state,memory_order_acquire)?LIFT_SAFE_CLEAN:LIFT_SAFE_PARTIAL,memory_order_acq_rel,memory_order_acquire);
 return atomic_load_explicit(&s->phase,memory_order_acquire)==LIFT_SAFE_CLEAN;
}
int lift_safe_bind(LiftSafeState *s,unsigned p,LiftSafeAbort abort,void *cookie){
 if(binding.state || !abort || p>=64)return 0;
#if !defined(LIFT_SAFE_PARTIAL_MODE) || !LIFT_SAFE_PARTIAL_MODE
 if(!(atomic_load_explicit(&s->registered,memory_order_acquire)&(UINT64_C(1)<<p)))return 0;
#endif
 if(!lift_safe_enter(s))return 0;
 binding.state=s;binding.producer=p;binding.abort=abort;binding.cookie=cookie;
#if defined(__aarch64__)
 __asm__ volatile("mrs %0,fpcr\n mrs %1,fpsr":"=r"(binding.host_fpcr),"=r"(binding.host_fpsr));
#endif
 return 1;
}
void lift_safe_unbind(void){LiftSafeState *s=binding.state;unsigned p=binding.producer;memset(&binding,0,sizeof binding);if(s){lift_safe_leave(s);if(lift_safe_stop_requested(s))lift_safe_acknowledge(s,p);}}
int lift_safe_abort_complete(LiftSafeState *s){
 uint64_t n=atomic_load_explicit(&s->unwinding,memory_order_acquire);
 do{if(!n)return 0;}while(!atomic_compare_exchange_weak_explicit(&s->unwinding,&n,n-1,memory_order_acq_rel,memory_order_acquire));return 1;
}
static LiftSafeResult fail(LiftSafeFrame *f,uint64_t error){
 f->error=error;
#if defined(LIFT_SAFE_PARTIAL_MODE) && LIFT_SAFE_PARTIAL_MODE
 lift_partial_capture(f);
#endif
 LiftSafeState *s=binding.state;
 if(!s)orphan_record(f);
 if(s){unsigned expected=0;if(atomic_compare_exchange_strong_explicit(&s->fault_state,&expected,1,memory_order_acq_rel,memory_order_relaxed)){
  s->fault=*f;atomic_store_explicit(&s->fault_state,2,memory_order_release);
 }lift_safe_request_stop(s);if(s->profile && !binding.failed_profile){binding.failed_profile=1;s->profile(s->profile_cookie,f,0);}}return (LiftSafeResult){0,0};
}
LiftSafeResult lift_safe_resolve_frame(LiftSafeFrame *f){
 LiftSafeState *s=binding.state;if(!s)return fail(f,LIFT_SAFE_UNBOUND);
#if defined(LIFT_SAFE_PARTIAL_MODE) && LIFT_SAFE_PARTIAL_MODE
 if(f->operation!=LIFT_SAFE_JUMP_LIVE)return fail(f,LIFT_SAFE_MISSING);
#endif
 if(!atomic_load_explicit(&s->armed,memory_order_acquire) || lift_safe_stop_requested(s))return fail(f,LIFT_SAFE_STOPPED);
 if(f->operation!=LIFT_SAFE_CALL && f->operation!=LIFT_SAFE_JUMP_LIVE)return fail(f,LIFT_SAFE_MISSING);
 size_t lo=0,hi=s->count;while(lo<hi){size_t m=lo+(hi-lo)/2;if(s->rows[m].rip<f->target)lo=m+1;else hi=m;}
 const LiftSafeRow *entry=0,*local=0;unsigned ec=0,lc=0;
 for(size_t i=lo;i<s->count && s->rows[i].rip==f->target;i++){
  const LiftSafeRow *r=&s->rows[i];
  if(r->kind==LIFT_SAFE_ENTRY){entry=r;ec++;}
  else if(r->owner==f->owner && ((f->operation==LIFT_SAFE_JUMP_LIVE && r->kind==LIFT_SAFE_LOCAL) || (f->operation==LIFT_SAFE_CALL && r->kind==LIFT_SAFE_CALL_VENEER))){local=r;lc++;}
 }
 if(lc>1 || (!lc && ec>1))return fail(f,LIFT_SAFE_AMBIGUOUS);
 const LiftSafeRow *r;
#if defined(LIFT_SAFE_PARTIAL_MODE) && LIFT_SAFE_PARTIAL_MODE
 r=local; /* Bounded 130: same-owner local JMP only; never ENTRY/veneer fallback. */
#else
 r=local?local:entry;
#endif
 if(!r)return fail(f,LIFT_SAFE_MISSING);
 if(r->kind==LIFT_SAFE_ENTRY)atomic_fetch_add_explicit(&s->entries,1,memory_order_relaxed);
 else if(r->kind==LIFT_SAFE_LOCAL)atomic_fetch_add_explicit(&s->locals,1,memory_order_relaxed);
 else atomic_fetch_add_explicit(&s->veneers,1,memory_order_relaxed);
 if(s->profile)s->profile(s->profile_cookie,f,r->kind);
 return (LiftSafeResult){lift_safe_relative_host(&r->host_rel),r->kind};
}
_Noreturn void lift_safe_unresolved(LiftSafeFrame *f){
 /* fail() published a CPU-owned snapshot before stop; no guest pointer is read. */
 if(binding.state && !lift_safe_stop_requested(binding.state))(void)fail(f,LIFT_SAFE_MISSING);
#if defined(LIFT_SAFE_PARTIAL_MODE) && LIFT_SAFE_PARTIAL_MODE
 if(!f->error)f->error=binding.state?LIFT_SAFE_MISSING:LIFT_SAFE_UNBOUND;
 lift_partial_capture(f);
#endif
 #if defined(__aarch64__)
 __asm__ volatile("msr fpcr,%0\n msr fpsr,%1"::"r"(binding.host_fpcr),"r"(binding.host_fpsr));
#endif
 if(binding.state)atomic_fetch_add_explicit(&binding.state->unwinding,1,memory_order_acq_rel);
 if(binding.abort){binding.abort(binding.cookie);f->error=LIFT_SAFE_ABORT_RETURNED;}
 orphan_record(f);
 /* Missing/broken supervisor binding parks this worker; never returns into guest. */
 for(;;){
#ifdef __SWITCH__
 svcSleepThread(1000000);
#else
 sched_yield();
#endif
 }
}

#endif /* LIFT_SAFE_DISPATCH */
