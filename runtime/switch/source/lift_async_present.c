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
static pthread_mutex_t mutex=PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t cv=PTHREAD_COND_INITIALIZER;
static pthread_t worker;
static int created,busy,stopping,failed,joining,joined;
static uint64_t seq,active_seq,handed_seq;
static LiftAsyncPresent request;
static uint64_t request_overlap;
static LiftAsyncComplete complete;
static _Thread_local int servicing,result;
int lift_async_present_enabled(void){return LIFT_EXPERIMENT_ASYNC_PRESENT;}
#if LIFT_PRESENT_TRACE
static int32_t request_slot;
/* Submitter slot of the request being served, readable from the coordinator thread. */
int lift_async_present_slot(void){return __atomic_load_n(&request_slot,__ATOMIC_RELAXED);}
#endif
void lift_async_present_handoff(void){
 if(!servicing)return;
 pthread_mutex_lock(&mutex);
 if(handed_seq<active_seq){lift_overlap_event(OV_HANDOFF,0);handed_seq=active_seq;pthread_cond_broadcast(&cv);}
 pthread_mutex_unlock(&mutex);
}
void lift_async_present_result(int rc){if(servicing && rc)result=rc;}
static void *run(void *unused){
 (void)unused;
 pthread_mutex_lock(&mutex);
 for(;;){
  while(!busy && !stopping)pthread_cond_wait(&cv,&mutex);
  if(!busy && stopping)break;
  active_seq=seq;
  const uint64_t diag=request_overlap;
  const LiftAsyncPresent value=request;const LiftAsyncComplete done=complete;
  pthread_mutex_unlock(&mutex);
  lift_overlap_bind(diag);
  servicing=1;result=0;
  lift_render_flip_at(value.index,value.arg,value.address);
  const int rc=result;
  /* Failure/blank paths can finish without entering the backend present hook. */
  lift_async_present_handoff();
  done(&value,rc);lift_overlap_event(OV_COMPLETE,(uint64_t)(int64_t)rc);servicing=0;
  pthread_mutex_lock(&mutex);if(rc)failed=rc;busy=0;pthread_cond_broadcast(&cv);
 }
 pthread_mutex_unlock(&mutex);return NULL;
}
int lift_async_present_submit(const LiftAsyncPresent *value,LiftAsyncComplete done){
 if(!LIFT_EXPERIMENT_ASYNC_PRESENT)return -ENOTSUP;
 if(!value || !done)return -EINVAL;
 /* CP must never wait for a coordinator that waits for CP. No sync retry after publish. */
 if(servicing || lift_vc_is_cp_thread())return -EDEADLK;
 pthread_mutex_lock(&mutex);
 while(busy)pthread_cond_wait(&cv,&mutex);
 if(stopping || failed){int rc=failed?failed:-ECANCELED;pthread_mutex_unlock(&mutex);return rc;}
 if(!created){int rc=pthread_create(&worker,NULL,run,NULL);if(rc){pthread_mutex_unlock(&mutex);return -rc;}created=1;}
 const uint64_t my_seq=++seq;
 request_overlap=lift_overlap_id();request=*value;complete=done;busy=1;
#if LIFT_PRESENT_TRACE
 __atomic_store_n(&request_slot,value->slot,__ATOMIC_RELAXED);
#endif
 pthread_cond_broadcast(&cv);
 if(handed_seq<my_seq){LiftMainWaitsScope mw={0};lift_main_waits_enter(&mw,LIFT_MW_VO);while(handed_seq<my_seq)pthread_cond_wait(&cv,&mutex);lift_main_waits_leave(&mw);}
 pthread_mutex_unlock(&mutex);return 0;
}
void lift_async_present_drain(void){
 if(servicing || lift_vc_is_cp_thread()){fprintf(stderr,"T3609 invalid coordinator drain from CP/service\n");abort();}
 int waited=0;LiftMainWaitsScope mw={0};
 if(pthread_mutex_trylock(&mutex)!=0){waited=1;lift_overlap_dependency(OV_DRAIN_BEGIN);lift_main_waits_enter(&mw,LIFT_MW_VO);pthread_mutex_lock(&mutex);}
 if(busy){if(!waited){waited=1;lift_overlap_dependency(OV_DRAIN_BEGIN);lift_main_waits_enter(&mw,LIFT_MW_VO);}while(busy)pthread_cond_wait(&cv,&mutex);}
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
