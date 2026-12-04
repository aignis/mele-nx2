/* Diagnostic-only, fixed storage, per-thread counters; no I/O on hot path. */
#include <stdint.h>
#include <stdatomic.h>
#include <unistd.h>
#include <sys/syscall.h>
#include <signal.h>
#define THREADS 128
#define ENTRIES 512
typedef struct { uint64_t site,target,entry,done,maxret; unsigned route,pad; } Row;
typedef struct { uint64_t tid,overflow; Row rows[ENTRIES]; } Thread;
Thread t3081_threads[THREADS];
_Atomic unsigned t3081_count;
_Atomic unsigned t3081_enabled,t3081_active;
static void control(int sig){atomic_store(&t3081_enabled,sig==SIGRTMIN+6);}
__attribute__((constructor)) static void init_control(void){struct sigaction a={0};a.sa_handler=control;sigemptyset(&a.sa_mask);sigaction(SIGRTMIN+6,&a,0);sigaction(SIGRTMIN+7,&a,0);}
_Atomic uint64_t t3081_thread_overflow;
static _Thread_local Thread *local;
static Thread *thread(void){
 if(local)return local;
 unsigned i=atomic_fetch_add(&t3081_count,1);
 if(i>=THREADS){atomic_fetch_add(&t3081_thread_overflow,1);return 0;}
 local=&t3081_threads[i];local->tid=syscall(SYS_gettid);return local;
}
void t3081_event(uint64_t site,uint64_t target,unsigned route,unsigned phase,uint64_t result){
 if(!atomic_load_explicit(&t3081_enabled,memory_order_relaxed))return;
 atomic_fetch_add(&t3081_active,1);
 if(!atomic_load(&t3081_enabled)){atomic_fetch_sub(&t3081_active,1);return;}
 Thread *t=thread();if(!t){atomic_fetch_sub(&t3081_active,1);return;}
 unsigned h=(unsigned)((site>>4)^(target>>2)^route)%ENTRIES;
 for(unsigned k=0;k<ENTRIES;k++,h=(h+1)%ENTRIES){
  Row *r=&t->rows[h];
  if(!r->route){r->site=site;r->target=target;r->route=route;}
  if(r->site==site&&r->target==target&&r->route==route){
   if(!phase)r->entry++;else {r->done++;r->maxret+=result==UINT64_MAX;}atomic_fetch_sub(&t3081_active,1);return;
  }
 }
 t->overflow++;atomic_fetch_sub(&t3081_active,1);
}

void t3081_generic_event(void *shim,uint64_t site,void *frame,unsigned phase,uint64_t result){
 (void)frame;t3081_event(site,(uintptr_t)shim,2,phase,result);
}
