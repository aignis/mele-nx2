
#include "lift_sync.h"
#include "hle_service_locks.h"
#include <assert.h>
#include <stdatomic.h>
#include <pthread.h>
#include <sched.h>
#include <stdio.h>
static LiftMutex lock=LIFT_NAMED_MUTEX_INITIALIZER(LIFT_LOCK_SERVICE,"misc_service");
static LiftCond changed;static int predicate;
static unsigned sum;static unsigned yields;
static _Atomic int entered;
void me1_yield(void){lift_sync_assert_unlocked();assert(atomic_load(&lock.service_owner.owner)==0);yields++;sched_yield();}
static void* other(void* p){(void)p;lift_mutex_lock(&lock);assert(lock.service_owner.depth==1);predicate=1;sum++;lift_cond_signal(&changed);lift_mutex_unlock(&lock);return NULL;}
static void* conflict(void* p){(void)p;lift_service_owner_enter(&lock.service_owner,"misc_service-negative");return NULL;}
static void* serial(void* p){(void)p;for(int i=0;i<10000;i++){lift_mutex_lock(&lock);sum++;lift_mutex_unlock(&lock);}return NULL;}
int main(int argc,char** argv){
 if(argc>1){lift_mutex_lock(&lock);pthread_t t;assert(!pthread_create(&t,NULL,conflict,NULL));pthread_join(t,NULL);return 9;}
 assert(lift_service_tid());lift_mutex_lock(&lock);lift_mutex_service_enter(&lock);assert(lock.service_owner.depth==2);
 HleServiceActivation a={&lock};hle_service_yield(&a);assert(yields==1&&lock.service_owner.depth==2&&atomic_load(&lock.service_owner.owner)==lift_service_tid());
 assert(!lift_cond_init(&changed));pthread_t t;assert(!pthread_create(&t,NULL,other,NULL));
 while(!predicate)hle_service_wait(&a,&changed,UINT64_MAX);
 assert(lock.service_owner.depth==2);lift_mutex_service_leave(&lock);lift_mutex_unlock(&lock);assert(!pthread_join(t,NULL));
 assert(!atomic_load(&lock.service_owner.owner)&&!lock.service_owner.depth);lift_sync_assert_unlocked();
 pthread_t ts[4];for(int i=0;i<4;i++)assert(!pthread_create(&ts[i],NULL,serial,NULL));for(int i=0;i<4;i++)pthread_join(ts[i],NULL);assert(sum==40001);
 puts("OWNER PASS recursive logical scope + yield/wait restore + 4-thread serial; conflict negative available");
}
