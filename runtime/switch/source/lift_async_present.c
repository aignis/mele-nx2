/* SPDX-License-Identifier: MIT */
#include "lift_async_present.h"
#include <pthread.h>
#include <stdlib.h>
#include <errno.h>
#include <stdio.h>
#ifndef LIFT_EXPERIMENT_ASYNC_PRESENT
#define LIFT_EXPERIMENT_ASYNC_PRESENT 0
#endif
#ifndef LIFT_PRESENT_TRACE
#define LIFT_PRESENT_TRACE 0
#endif
extern void lift_render_flip_at(int32_t,int64_t,uint64_t);
#include "lift_overlap.inc"
#include "lift_main_waits.h"
#if defined(LIFT_DIAG_OVERLAP) && LIFT_DIAG_OVERLAP
#include "lift_main_waits.inc"
#endif
#define LIFT_ASYNC_QUEUE_CAP 16u
typedef struct {
 LiftAsyncPresent value;
 LiftAsyncComplete cp_done;
 LiftAsyncComplete finish;
 uint64_t overlap;
} LiftAsyncSlot;
static pthread_mutex_t mutex=PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t cv=PTHREAD_COND_INITIALIZER;
static pthread_t worker;
static int created,active,stopping,failed,joining,joined;
static LiftAsyncSlot queue[LIFT_ASYNC_QUEUE_CAP];
static unsigned q_head,q_tail,q_count;
static _Thread_local int servicing,servicing_cp_done,result;
static _Thread_local LiftAsyncPresent active_value;
static _Thread_local LiftAsyncComplete active_cp_done;
int lift_async_present_enabled(void){return LIFT_EXPERIMENT_ASYNC_PRESENT;}
#if LIFT_PRESENT_TRACE
static int32_t request_slot;
/* Submitter slot of the request being served, readable from the coordinator thread. */
int lift_async_present_slot(void){return __atomic_load_n(&request_slot,__ATOMIC_RELAXED);}
#endif
void lift_async_present_handoff(void){
 if(!LIFT_EXPERIMENT_ASYNC_PRESENT || !servicing)return;
 lift_overlap_event(OV_HANDOFF,0);
}
void lift_async_present_complete_flip(void){
 if(!LIFT_EXPERIMENT_ASYNC_PRESENT || !servicing || servicing_cp_done)return;
 servicing_cp_done=1;
 if(active_cp_done)active_cp_done(&active_value,0);
 lift_overlap_event(OV_COMPLETE,0);
}
void lift_async_present_result(int rc){if(servicing && rc)result=rc;}
static void *run(void *unused){
 (void)unused;
 pthread_mutex_lock(&mutex);
 for(;;){
  while(q_count==0 && !stopping)pthread_cond_wait(&cv,&mutex);
  if(q_count==0 && stopping)break;
  const LiftAsyncSlot slot=queue[q_head];
  q_head=(q_head+1u)%LIFT_ASYNC_QUEUE_CAP;
  q_count--;
  active=1;
  pthread_mutex_unlock(&mutex);
  lift_overlap_bind(slot.overlap);
  servicing=1;servicing_cp_done=0;result=0;
  active_value=slot.value;active_cp_done=slot.cp_done;
#if LIFT_PRESENT_TRACE
 __atomic_store_n(&request_slot,slot.value.slot,__ATOMIC_RELAXED);
#endif
  lift_render_flip_at(slot.value.index,slot.value.arg,slot.value.address);
  const int rc=result;
  /* Failure/blank paths can finish without entering the backend present hook. */
  lift_async_present_handoff();
  if(!servicing_cp_done){
   servicing_cp_done=1;
   if(slot.cp_done)slot.cp_done(&slot.value,rc);
   lift_overlap_event(OV_COMPLETE,(uint64_t)(int64_t)rc);
  }
  if(slot.finish)slot.finish(&slot.value,rc);
  servicing=0;active_cp_done=NULL;
  pthread_mutex_lock(&mutex);if(rc)failed=rc;active=0;pthread_cond_broadcast(&cv);
 }
 pthread_mutex_unlock(&mutex);return NULL;
}
int lift_async_present_submit_ex(const LiftAsyncPresent *value,LiftAsyncComplete cp_done,LiftAsyncComplete finish){
 if(!LIFT_EXPERIMENT_ASYNC_PRESENT)return -ENOTSUP;
 if(!value || !cp_done)return -EINVAL;
 /* CP must never wait for a coordinator that waits for CP. No sync retry after publish. */
 if(servicing || lift_vc_is_cp_thread())return -EDEADLK;
 pthread_mutex_lock(&mutex);
 if(q_count==LIFT_ASYNC_QUEUE_CAP && !stopping && !failed){
  LiftMainWaitsScope mw={0};lift_main_waits_enter(&mw,LIFT_MW_VO);
  while(q_count==LIFT_ASYNC_QUEUE_CAP && !stopping && !failed)pthread_cond_wait(&cv,&mutex);
  lift_main_waits_leave(&mw);
 }
 if(stopping || failed){int rc=failed?failed:-ECANCELED;pthread_mutex_unlock(&mutex);return rc;}
 if(!created){int rc=pthread_create(&worker,NULL,run,NULL);if(rc){pthread_mutex_unlock(&mutex);return -rc;}created=1;}
 queue[q_tail].value=*value;
 queue[q_tail].cp_done=cp_done;
 queue[q_tail].finish=finish;
 queue[q_tail].overlap=lift_overlap_id();
 q_tail=(q_tail+1u)%LIFT_ASYNC_QUEUE_CAP;
 q_count++;
 pthread_cond_broadcast(&cv);
 pthread_mutex_unlock(&mutex);
 return 0;
}
int lift_async_present_submit(const LiftAsyncPresent *value,LiftAsyncComplete done){
 return lift_async_present_submit_ex(value,done,NULL);
}
void lift_async_present_drain(void){
 if(!LIFT_EXPERIMENT_ASYNC_PRESENT)return;
 if(servicing || lift_vc_is_cp_thread()){fprintf(stderr,"T3609 invalid coordinator drain from CP/service\n");abort();}
 int waited=0;LiftMainWaitsScope mw={0};
 if(pthread_mutex_trylock(&mutex)!=0){waited=1;lift_overlap_dependency(OV_DRAIN_BEGIN);lift_main_waits_enter(&mw,LIFT_MW_VO);pthread_mutex_lock(&mutex);}
 if(q_count>0 || active){if(!waited){waited=1;lift_overlap_dependency(OV_DRAIN_BEGIN);lift_main_waits_enter(&mw,LIFT_MW_VO);}while(q_count>0 || active)pthread_cond_wait(&cv,&mutex);}
 pthread_mutex_unlock(&mutex);
 if(waited){lift_main_waits_leave(&mw);lift_overlap_event(OV_DRAIN_END,0);}
}
extern int lift_vc_drain_cp(void) __attribute__((weak));
void lift_async_present_drain_all(void){
 /* Drain async present worker first, then wait on any queued CP submits/idle. */
 if(LIFT_EXPERIMENT_ASYNC_PRESENT)lift_async_present_drain();
 if(lift_vc_drain_cp)lift_vc_drain_cp();
}
void lift_async_present_close(void){
 if(servicing || (LIFT_EXPERIMENT_ASYNC_PRESENT && lift_vc_is_cp_thread())){fprintf(stderr,"T3609 invalid coordinator close from CP/service\n");abort();}
 pthread_mutex_lock(&mutex);
 if(joining){while(!joined)pthread_cond_wait(&cv,&mutex);pthread_mutex_unlock(&mutex);return;}
 joining=1;stopping=1;pthread_cond_broadcast(&cv);int join=created;pthread_mutex_unlock(&mutex);
 if(join)pthread_join(worker,NULL);
 pthread_mutex_lock(&mutex);joined=1;pthread_cond_broadcast(&cv);pthread_mutex_unlock(&mutex);
}
