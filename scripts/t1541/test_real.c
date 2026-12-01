#define _GNU_SOURCE
#include "lift_real_stop.h"
#include "lift_safe_producers.h"
#include <assert.h>
#include <pthread.h>
#include <stdatomic.h>
#include <errno.h>
#include <string.h>
#include <stdio.h>
#include <unistd.h>
/* Exact auxiliary lifecycle functions are included from their production TUs;
 * the worker handles here are real pthreads, no logical-done wait surrogate. */
static pthread_t worker,heartbeat_thread,g_sampler;
static unsigned stop_requested,heartbeat_run=1,g_sampler_run=1;
#include "actual_aux.h"
static _Atomic int release_worker,ready,permit_publish;
static int blocked,closed;
static void stop(void *p){(void)p;if(!blocked)atomic_store(&release_worker,1);}
static void *work(void *p){(void)p;atomic_store(&ready,1);while(!atomic_load(&release_worker))usleep(1000);return 0;}
static int close_handle(void *p){closed++;return lift_real_os_close(p);}
static int error_wait(void *p,uint64_t ns){(void)p;(void)ns;return -EIO;}
static void *launch(void *p){(void)p;assert(lift_real_reserve(1,1));atomic_store(&ready,1);while(!atomic_load(&permit_publish))usleep(1000);assert(!pthread_create(&worker,0,work,0));assert(lift_real_publish(1,1,(LiftRealOps){stop,lift_real_os_wait,close_handle,&worker}));return 0;}
static void wake(void *p){(void)p;lift_real_stop_all();}
static int joined(void *p){(void)p;return lift_real_poll_all();}
static int close_resources(void *p){(void)p;assert(lift_real_all_exited());closed++;return 1;}
static void *aux_work(void *p){unsigned *flag=p;while(__atomic_load_n(flag,__ATOMIC_ACQUIRE))usleep(1000);return 0;}
static void *audio_work(void *p){unsigned *flag=p;while(!__atomic_load_n(flag,__ATOMIC_ACQUIRE))usleep(1000);return 0;}
int main(int argc,char **argv){assert(argc==2);const char *mode=argv[1];
 if(!strcmp(mode,"aux")){
  assert(lift_real_reserve(LRS_HEARTBEAT,1));assert(!pthread_create(&heartbeat_thread,0,aux_work,&heartbeat_run));assert(heartbeat_real_publish());
  assert(lift_real_reserve(LRS_SAMPLER,1));assert(!pthread_create(&g_sampler,0,aux_work,&g_sampler_run));assert(sampler_real_publish());
  assert(lift_real_reserve(LRS_AUDIO,1));stop_requested=0;assert(!pthread_create(&worker,0,audio_work,&stop_requested));assert(audio_real_publish());
  lift_real_stop_all();assert(!heartbeat_run&&!g_sampler_run&&stop_requested);
  for(int n=0;n<1000&&(!lift_real_all_exited());n++){lift_real_poll_all();usleep(1000);}assert(lift_real_all_exited());assert(lift_heartbeat_real_close()==1);assert(lift_sampler_real_close()==1);assert(lift_audio_real_close()==1);puts("PASS actual auxiliary functions / OS exit");return 0;
 }
 if(!strcmp(mode,"generation")){
  atomic_store(&release_worker,1);assert(lift_real_reserve(1,1));assert(!pthread_create(&worker,0,work,0));assert(lift_real_publish(1,1,(LiftRealOps){stop,lift_real_os_wait,close_handle,&worker}));
  while(lift_real_poll(1,1,0)==0)usleep(1000);assert(lift_real_close(1,1)==1);assert(!lift_real_reserve(1,1));assert(lift_real_reserve(1,2));assert(lift_real_poll(1,1,0)==-ESTALE);assert(lift_real_cancel(1,2));puts("PASS generation reuse rejects stale token");return 0;
 }
 pthread_t launcher;int pending=!strcmp(mode,"concurrent");blocked=!strcmp(mode,"blocked")||!strcmp(mode,"timeout");
 if(pending){assert(!pthread_create(&launcher,0,launch,0));while(!atomic_load(&ready))usleep(1000);}
 else{assert(lift_real_reserve(1,1));assert(!pthread_create(&worker,0,work,0));while(!atomic_load(&ready))usleep(1000);assert(lift_real_publish(1,1,(LiftRealOps){stop,!strcmp(mode,"error")?error_wait:lift_real_os_wait,close_handle,&worker}));}
 assert(!lift_real_close(1,1));
 LiftSafeState state;const LiftSafeRow rows[]={{16,16,32,1,1}};assert(lift_safe_init(&state,rows,1,1u<<LSP_NATIVE));LiftProducerHooks h[LSP_ROLES]={0};h[LSP_NATIVE]=(LiftProducerHooks){wake,joined,0};assert(lift_producers_install(&state,1u<<LSP_NATIVE,h));
 unsigned phase=lift_producers_poll(0);assert(!lift_real_reserve(2,1));
 if(pending){assert(!lift_real_all_exited());assert(phase==LIFT_SAFE_STOPPING);atomic_store(&permit_publish,1);pthread_join(launcher,0);}
 if(blocked||!strcmp(mode,"error")){
  assert(lift_producers_poll(1)==LIFT_SAFE_PARTIAL);assert(!lift_producers_close(close_resources,0));assert(!closed);atomic_store(&release_worker,1);
  if(!strcmp(mode,"error")){assert(lift_real_poll(1,1,0)==-EIO);pthread_join(worker,0);assert(!lift_real_close(1,1));}
  else{while(!lift_real_poll(1,1,0))usleep(1000);assert(lift_producers_poll(0)==LIFT_SAFE_PARTIAL);assert(lift_real_close(1,1)==1);}
 }else{
  for(int n=0;n<1000&&phase!=LIFT_SAFE_QUIESCENT;n++){usleep(1000);phase=lift_producers_poll(0);}assert(phase==LIFT_SAFE_QUIESCENT);assert(lift_real_close(1,1)==1);assert(!lift_real_close(1,1));assert(closed==1);assert(lift_producers_close(close_resources,0));assert(closed==2);
 }
 printf("PASS %s real OS lifecycle\n",mode);return 0;
}
