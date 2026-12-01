#define _GNU_SOURCE
#include "lift_safe_producers.h"
#include <assert.h>
#include <pthread.h>
#include <sched.h>
#include <stdio.h>
#include <string.h>
static LiftSafeState state;
static pthread_t worker[2];
static _Atomic int ready,release_work,wakes,closed;
static int joined[2],blocked,abort_test,close_blocked,close_failed;
static const LiftSafeRow rows[]={{16,16,32,1,1}};
static void wake(void *p){(void)p;atomic_fetch_add(&wakes,1);if(!blocked)atomic_store(&release_work,1);}
static int all_joined(void *p){(void)p;int all=1;for(int i=0;i<2;i++){if(!joined[i]){int rc=pthread_tryjoin_np(worker[i],0);if(!rc)joined[i]=1;else all=0;}}return all;}
static int sync_join(void *p){(void)p;return 1;}
static void *run(void *arg){
 (void)arg;assert(lift_producer_root_begin(LSP_NATIVE));
 /* callback -> HLE -> callback uses the existing root binding, no TLS replacement. */
 assert(lift_producer_begin(LSP_HLE));assert(lift_producer_begin(LSP_HLE));
 LiftSafeFrame f={.target=16,.owner=16,.operation=LIFT_SAFE_CALL};
 assert(lift_safe_resolve_frame(&f).host==32);
 lift_producer_end(LSP_HLE);lift_producer_end(LSP_HLE);
 atomic_fetch_add(&ready,1);
 while(!atomic_load(&release_work))sched_yield();
 assert(!lift_producer_begin(LSP_HLE));
 if(abort_test){f.target=17;assert(!lift_safe_resolve_frame(&f).host);lift_safe_unresolved(&f);}
 lift_producer_root_end(LSP_NATIVE);return 0;
}
static int close_fn(void *p){(void)p;assert(joined[0]&&joined[1]);atomic_fetch_add(&closed,1);while(close_blocked && !atomic_load(&release_work))sched_yield();return !close_failed;}
static void *closer(void *p){(void)p;lift_producers_close(close_fn,0);return 0;}
int main(int argc,char **argv){
 assert(argc==2);blocked=!strcmp(argv[1],"blocked");abort_test=!strcmp(argv[1],"abort");close_blocked=!strcmp(argv[1],"blocked-close");close_failed=!strcmp(argv[1],"failed-close");
 const uint64_t mask=(1u<<LSP_NATIVE)|(1u<<LSP_HLE);
 assert(lift_safe_init(&state,rows,1,mask));LiftProducerHooks h[LSP_ROLES]={0};
 h[LSP_NATIVE]=(LiftProducerHooks){wake,all_joined,0};h[LSP_HLE]=(LiftProducerHooks){wake,sync_join,0};
 assert(!lift_producers_install(&state,mask^(1u<<LSP_HLE),h));assert(!atomic_load(&state.armed));
 h[LSP_HLE].joined=0;assert(!lift_producers_install(&state,mask,h));assert(!atomic_load(&state.registered));h[LSP_HLE].joined=sync_join;
 assert(lift_producers_install(&state,mask,h));
 for(int i=0;i<2;i++)assert(!pthread_create(&worker[i],0,run,0));
 while(atomic_load(&ready)!=2)sched_yield();
 assert(!lift_producers_close(close_fn,0));assert(!atomic_load(&closed));
 unsigned phase=lift_producers_poll(0);assert(phase==LIFT_SAFE_STOPPING || phase==LIFT_SAFE_QUIESCENT);
 assert(!lift_producer_begin(LSP_NATIVE));
 if(blocked || abort_test){
  for(int n=0;n<100;n++)lift_producers_poll(0);
  assert(lift_producers_wait(0)==LIFT_SAFE_PARTIAL);assert(!lift_producers_close(close_fn,0));assert(!atomic_load(&closed));
  if(blocked){atomic_store(&release_work,1);for(int i=0;i<2;i++){pthread_join(worker[i],0);joined[i]=1;}assert(lift_producers_poll(0)==LIFT_SAFE_PARTIAL);}
 }else{
  for(int n=0;n<1000000 && lift_producers_poll(0)!=LIFT_SAFE_QUIESCENT;n++)sched_yield();
  assert(lift_safe_poll(&state,0)==LIFT_SAFE_QUIESCENT);
  if(close_blocked){atomic_store(&release_work,0);pthread_t c;assert(!pthread_create(&c,0,closer,0));while(!atomic_load(&closed))sched_yield();assert(lift_producers_poll(1)==LIFT_SAFE_PARTIAL);atomic_store(&release_work,1);pthread_join(c,0);assert(lift_producers_poll(0)==LIFT_SAFE_PARTIAL);}
  else{assert(lift_producers_close(close_fn,0)==!close_failed);assert(atomic_load(&state.phase)==(close_failed?LIFT_SAFE_PARTIAL:LIFT_SAFE_CLEAN));}
  assert(!lift_producers_close(close_fn,0));assert(atomic_load(&closed)==1);
 }
 assert(atomic_load(&wakes)==2);printf("PASS %s\n",argv[1]);return 0;
}
