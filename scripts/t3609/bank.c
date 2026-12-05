#include "lift_async_present.h"
#include <assert.h>
#include <stdatomic.h>
#include <pthread.h>
#include <errno.h>
#include <unistd.h>
#include <stdio.h>
static pthread_mutex_t bridge=PTHREAD_MUTEX_INITIALIZER,api=PTHREAD_MUTEX_INITIALIZER;
static atomic_int allow_cp,allow_asc,entered,events,labels,seen,indirect,finished,closing;
static _Thread_local int cp_caller;
int lift_vc_is_cp_thread(void){return cp_caller;}
void lift_render_flip_at(int32_t index,int64_t arg,uint64_t address){
 (void)index;(void)arg;(void)address;
 pthread_mutex_lock(&bridge);pthread_mutex_lock(&api);
 lift_async_present_handoff();entered=1;
 while(!allow_cp)usleep(100);
 /* own ticket is insufficient: preserve suspended ASC drain before completion. */
 while(!allow_asc)usleep(100);
 seen=indirect;
 pthread_mutex_unlock(&api);pthread_mutex_unlock(&bridge);
}
static void done(const LiftAsyncPresent*p,int rc){assert(p->arg==77 && p->address==123);assert(!rc);labels=0;events++;finished=1;}
static void *close_worker(void*p){(void)p;closing=1;lift_async_present_close();closing=2;return 0;}
int main(void){
 LiftAsyncPresent p={1,0,77,123,1};
 cp_caller=1;assert(lift_async_present_submit(&p,done)==-EDEADLK);cp_caller=0;
 labels=1;indirect=11;
 assert(!lift_async_present_submit(&p,done));p.arg=999; // stack is no longer borrowed
 assert(entered && !events && labels);
 assert(lift_async_present_submit(&p,done)==-EBUSY); // no duplicate completion
 /* Cycle 1: a subsequent bridge producer cannot join the retained drain. */
 assert(pthread_mutex_trylock(&bridge)==EBUSY);
 /* Cycle 2: external CPU flags stay runnable while both reference locks are held. */
 indirect=42;allow_cp=1;usleep(10000);assert(!events && labels);
 pthread_t closer,closer2;assert(!pthread_create(&closer,0,close_worker,0));
 while(!closing)usleep(100);usleep(10000);assert(closing==1 && !finished);
 assert(!pthread_create(&closer2,0,close_worker,0));
 allow_asc=1;pthread_join(closer,0);pthread_join(closer2,0);
 assert(finished && events==1 && !labels && seen==42);
 assert(lift_async_present_submit(&p,done)==-ECANCELED);
 lift_async_present_close();
 puts("PASS owned request, prepublication CP rejection/full/closed, retained locks/drain, external producer progress, close join, unique completion; RISK_DETECTED indirect overwrite 11->42");
}
