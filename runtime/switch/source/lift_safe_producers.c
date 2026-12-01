#include "lift_real_stop.h"
/* SPDX-License-Identifier: GPL-2.0-or-later */
#include "lift_safe_producers.h"
#if defined(LIFT_SAFE_DISPATCH) && LIFT_SAFE_DISPATCH
#if !defined(LIFT_SAFE_TEST_ONLY) && !defined(LIFT_SAFE_PRODUCERS_CERTIFIED)
#error T1536: complete game producer certificate is absent; ON remains blocked
#endif
#include <string.h>
#include <time.h>
static LiftSafeState *session;
static LiftProducerHooks hooks[LSP_ROLES];
static _Atomic uint64_t active[LSP_ROLES];
static unsigned woke;
static _Thread_local unsigned root_depth,root_role;
/* No nonlocal unwind across unknown C++/HLE frames or held locks. The safe
 * coordinator retains pending unwind and admission; supervisor times out PARTIAL. */
_Noreturn void lift_producers_park(void){for(;;){struct timespec t={0,1000000};nanosleep(&t,0);}}
static void abort_park(void *p){(void)p;lift_producers_park();}
int lift_producers_install(LiftSafeState *s,uint64_t certified,const LiftProducerHooks h[LSP_ROLES]){
#ifndef LIFT_SAFE_TEST_ONLY
 if(!s || s->required!=((UINT64_C(1)<<LSP_ROLES)-1))return 0;
#endif
 if(session || !s || !h || !s->required || s->required>>LSP_ROLES || certified!=s->required || atomic_load(&s->armed))return 0;
 for(unsigned p=0;p<LSP_ROLES;p++)if(s->required&(UINT64_C(1)<<p)){
  if(!h[p].wake || !h[p].joined)return 0;
 }
 /* Must be called by the sole supervisor before any producer is published. */
 if(atomic_load(&s->registered))return 0;
 for(unsigned p=0;p<LSP_ROLES;p++)if(s->required&(UINT64_C(1)<<p))if(!lift_safe_register(s,p))return 0;
 memcpy(hooks,h,sizeof hooks);if(!lift_safe_arm(s))return 0;session=s;return 1;
}
int lift_producer_begin(unsigned p){
 if(!session || p>=LSP_ROLES || !(session->required&(UINT64_C(1)<<p)) || !lift_safe_enter(session))return 0;
 atomic_fetch_add_explicit(&active[p],1,memory_order_acq_rel);return 1;
}
void lift_producer_end(unsigned p){
 if(!session || p>=LSP_ROLES)return;
 uint64_t n=atomic_load_explicit(&active[p],memory_order_acquire);
 do{if(!n)return;}while(!atomic_compare_exchange_weak_explicit(&active[p],&n,n-1,memory_order_acq_rel,memory_order_acquire));
 lift_safe_leave(session);
}
int lift_producer_root_begin(unsigned p){
 if(root_depth || !lift_producer_begin(p))return 0;
 if(!lift_safe_bind(session,p,abort_park,0)){lift_producer_end(p);return 0;}
 root_role=p;root_depth=1;return 1;
}
void lift_producer_root_end(unsigned p){
 if(!root_depth || root_role!=p)return;
 root_depth=0;lift_safe_unbind();lift_producer_end(p);
}
int lift_producers_stopping(void){return !session || lift_safe_stop_requested(session);}
unsigned lift_producers_poll(int expired){
 if(!session)return LIFT_SAFE_PARTIAL;
 lift_safe_request_stop(session);lift_real_stop_all();
 int real=lift_real_poll_all();if(real<0)expired=1;
 /* Only the control thread calls poll. A pending/failed join retains the
  * required acknowledgement even when a role currently has zero work. */
 for(unsigned p=0;p<LSP_ROLES;p++)if(session->required&(UINT64_C(1)<<p)){
  unsigned bit=1u<<p;if(!(woke&bit)){woke|=bit;hooks[p].wake(hooks[p].cookie);}
  int joined=hooks[p].joined(hooks[p].cookie);
  if(joined<0)expired=1;
  if(joined>0 && real>0 && lift_real_all_exited() && !atomic_load_explicit(&active[p],memory_order_acquire))lift_safe_acknowledge(session,p);
 }
 return lift_safe_poll(session,expired);
}
unsigned lift_producers_wait(uint64_t deadline){
 for(;;){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))return lift_producers_poll(1);
 uint64_t now=(uint64_t)t.tv_sec*UINT64_C(1000000000)+(uint64_t)t.tv_nsec;
 unsigned phase=lift_producers_poll(now>=deadline);
 if(phase==LIFT_SAFE_PARTIAL || phase==LIFT_SAFE_QUIESCENT || phase==LIFT_SAFE_CLEAN)return phase;
 struct timespec delay={0,1000000};nanosleep(&delay,0);
 }
}
int lift_producers_close(int (*close_fn)(void *),void *p){
 return session && lift_safe_close_once(session,close_fn,p);
}
#endif
