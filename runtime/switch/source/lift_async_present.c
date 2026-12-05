/* SPDX-License-Identifier: MIT */
#include "lift_async_present.h"
#include <pthread.h>
#include <stdlib.h>
#include <errno.h>
#include <stdio.h>
#ifndef LIFT_EXPERIMENT_ASYNC_PRESENT
#define LIFT_EXPERIMENT_ASYNC_PRESENT 0
#endif
extern void lift_render_flip_at(int32_t,int64_t,uint64_t);
static pthread_mutex_t mutex=PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t cv=PTHREAD_COND_INITIALIZER;
static pthread_t worker;
static int created,busy,handed,stopping,failed,joining,joined;
static LiftAsyncPresent request;
static LiftAsyncComplete complete;
static _Thread_local int servicing,result;
int lift_async_present_enabled(void){return LIFT_EXPERIMENT_ASYNC_PRESENT;}
void lift_async_present_handoff(void){
 if(!servicing)return;
 pthread_mutex_lock(&mutex);handed=1;pthread_cond_broadcast(&cv);pthread_mutex_unlock(&mutex);
}
void lift_async_present_result(int rc){if(servicing && rc)result=rc;}
static void *run(void *unused){
 (void)unused;
 pthread_mutex_lock(&mutex);
 for(;;){
  while(!busy && !stopping)pthread_cond_wait(&cv,&mutex);
  if(!busy && stopping)break;
  const LiftAsyncPresent value=request;const LiftAsyncComplete done=complete;
  pthread_mutex_unlock(&mutex);
  servicing=1;result=0;
  lift_render_flip_at(value.index,value.arg,value.address);
  const int rc=result;
  /* Failure/blank paths can finish without entering the backend present hook. */
  lift_async_present_handoff();
  done(&value,rc);servicing=0;
  pthread_mutex_lock(&mutex);if(rc)failed=rc;busy=0;pthread_cond_broadcast(&cv);
 }
 pthread_mutex_unlock(&mutex);return NULL;
}
int lift_async_present_submit(const LiftAsyncPresent *value,LiftAsyncComplete done){
 if(!LIFT_EXPERIMENT_ASYNC_PRESENT)return -ENOTSUP;
 if(!value || !done)return -EINVAL;
 /* CP must never wait for a coordinator that waits for CP. No sync retry after publish. */
 if(lift_vc_is_cp_thread())return -EDEADLK;
 pthread_mutex_lock(&mutex);
 if(stopping || failed){int rc=failed?failed:-ECANCELED;pthread_mutex_unlock(&mutex);return rc;}
 if(busy){pthread_mutex_unlock(&mutex);return -EBUSY;}
 if(!created){int rc=pthread_create(&worker,NULL,run,NULL);if(rc){pthread_mutex_unlock(&mutex);return -rc;}created=1;}
 request=*value;complete=done;handed=0;busy=1;pthread_cond_broadcast(&cv);
 while(!handed)pthread_cond_wait(&cv,&mutex);
 pthread_mutex_unlock(&mutex);return 0;
}
void lift_async_present_drain(void){
 if(servicing || lift_vc_is_cp_thread()){fprintf(stderr,"T3609 invalid coordinator drain from CP/service\n");abort();}
 pthread_mutex_lock(&mutex);while(busy)pthread_cond_wait(&cv,&mutex);pthread_mutex_unlock(&mutex);
}
void lift_async_present_close(void){
 if(servicing || (LIFT_EXPERIMENT_ASYNC_PRESENT && lift_vc_is_cp_thread())){fprintf(stderr,"T3609 invalid coordinator close from CP/service\n");abort();}
 pthread_mutex_lock(&mutex);
 if(joining){while(!joined)pthread_cond_wait(&cv,&mutex);pthread_mutex_unlock(&mutex);return;}
 joining=1;stopping=1;pthread_cond_broadcast(&cv);int join=created;pthread_mutex_unlock(&mutex);
 if(join)pthread_join(worker,NULL);
 pthread_mutex_lock(&mutex);joined=1;pthread_cond_broadcast(&cv);pthread_mutex_unlock(&mutex);
}
