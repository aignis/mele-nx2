/* SPDX-License-Identifier: MIT */
#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdatomic.h>
#include <pthread.h>
#include <signal.h>
#include <sys/mman.h>
#include "lift_sync.h"
#define CHECK(x) do{if(!(x)){fprintf(stderr,"FAIL line%d %s\n",__LINE__,#x);abort();}}while(0)
uint8_t *guest;
#ifndef THREADS_SOURCE
#define THREADS_SOURCE "lift_threads.c"
#endif
#include THREADS_SOURCE
static unsigned swaps;
static int hook,sema_id;
static volatile sig_atomic_t sampled,sample_bad;
void *recomp_lookup_guest(uint64_t rip){(void)rip;return NULL;}
uint64_t call_guest_thread(uint64_t f,uint64_t b,uint64_t sp,uint64_t fs,uint64_t a){(void)f;(void)b;(void)sp;(void)fs;(void)a;lift_sync_assert_unlocked();return 7;}
void ctx_switch(ThreadCtx *from,ThreadCtx *to){
 (void)from;(void)to;lift_sync_assert_unlocked();swaps++;
 /* Model a worker return; execution itself stays on this one owner OS thread. */
 int worker=me1_current_slot();CHECK(worker>=0);
 lift_mutex_lock(&thread_lock);g_threads[worker].result=7;state_set(&g_threads[worker],TH_DONE);__atomic_store_n(&g_current_idx,-1,__ATOMIC_RELEASE);g_main_state=TH_RUNNING;lift_mutex_unlock(&thread_lock);
 lift_guest_context_activate(&g_main_cpu);
}
void lift_pm4_resume(void){
 lift_sync_assert_unlocked();int h=hook;hook=0;
 if(h==1)CHECK(!me1_sema_signal(sema_id));
 if(h==2){CHECK(!me1_sema_delete(sema_id));CHECK(me1_sema_create(3)==sema_id);}
}
static void sample(int signo){(void)signo;if(me1_current_slot()!=-1 || me1_thread_count()!=0 || me1_threads_current_guest_fn()!=0x80)sample_bad=1;sampled++;}
static int handles[3][4],keys[3][10];
static void *stress(void *arg){
 unsigned n=(unsigned)(uintptr_t)arg;
 for(unsigned i=0;i<10;i++){
  int k=me1_key_create();CHECK(k>0);keys[n][i]=k;me1_key_set(k,1000*n+i);CHECK(me1_key_get(k)==1000*n+i);
 }
 for(unsigned i=0;i<200;i++){
  int s=me1_sema_create(1);CHECK(s>0);CHECK(!me1_sema_wait(s,1));CHECK(!me1_sema_signal(s));CHECK(!me1_sema_wait(s,1));CHECK(!me1_sema_delete(s));
 }
 for(unsigned i=0;i<4;i++){handles[n][i]=me1_thread_create(0x1234,n);CHECK(handles[n][i]>=0);}
 return NULL;
}
int main(int argc,char **argv){
 guest=mmap(NULL,LIFT_GUEST_SIZE,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);CHECK(guest!=MAP_FAILED);
 me1_threads_init(0x2fef000);
 if(argc>1){LiftMutex outer=LIFT_MUTEX_INITIALIZER(LIFT_LOCK_RENDER);lift_mutex_lock(&outer);if(!strcmp(argv[1],"join"))me1_thread_join(0);else if(!strcmp(argv[1],"wait"))me1_sema_wait(1,1);else me1_yield();return 9;}
 struct sigaction sa={0};sa.sa_handler=sample;sigemptyset(&sa.sa_mask);CHECK(!sigaction(SIGUSR1,&sa,NULL));
 lift_mutex_lock(&thread_lock);CHECK(!raise(SIGUSR1));lift_hle_enter();lift_hle_leave();lift_mutex_unlock(&thread_lock);CHECK(sampled==1 && !sample_bad && !g_hle_depth[0]);
 sema_id=me1_sema_create(0);CHECK(sema_id>0);hook=1;CHECK(!me1_sema_wait(sema_id,3));CHECK(!me1_sema_delete(sema_id));
 sema_id=me1_sema_create(0);hook=2;CHECK(me1_sema_wait(sema_id,3)==-1);CHECK(!me1_sema_wait(sema_id,1));CHECK(!me1_sema_delete(sema_id));
 pthread_t t[3];for(unsigned i=0;i<3;i++)CHECK(!pthread_create(&t[i],NULL,stress,(void*)(uintptr_t)i));for(unsigned i=0;i<3;i++)CHECK(!pthread_join(t[i],NULL));
 for(unsigned a=0;a<3;a++)for(unsigned i=0;i<10;i++)for(unsigned b=0;b<3;b++)for(unsigned j=0;j<10;j++)if(a!=b || i!=j)CHECK(keys[a][i]!=keys[b][j]);
 CHECK(me1_thread_count()==12);
 for(unsigned a=0;a<3;a++)for(unsigned i=0;i<4;i++)CHECK(me1_thread_join(handles[a][i])==7);
 CHECK(!me1_thread_count() && swaps==12);
 int key=me1_key_create(),id=me1_thread_create(0x1234,0);CHECK(id>=0);g_tls_values[id][key]=42;CHECK(me1_thread_join(id)==7);
 int reused=me1_thread_create(0x1234,0);CHECK(reused==id && !g_tls_values[reused][key]);CHECK(me1_thread_join(reused)==7);
 CHECK((int)me1_sema_wait(-1,1)==-1);
 puts("THREADS metadata/keys/semas/generations + unlocked scheduler handoff + signal getters PASS");return 0;
}
