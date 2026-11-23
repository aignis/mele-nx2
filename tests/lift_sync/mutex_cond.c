/* SPDX-License-Identifier: MIT */
#include "lift_sync.h"
#include <stdio.h>
#include <string.h>
#include <stdatomic.h>
#define CHECK(x) do { if(!(x)) { fprintf(stderr,"FAIL line%d: %s\n",__LINE__,#x); abort(); } } while(0)
static LiftMutex m=LIFT_MUTEX_INITIALIZER(LIFT_LOCK_HEAP);
static LiftCond c;
static unsigned ready,woken,done;
static atomic_uint attempted;
static void *worker(void *unused) {
 (void)unused; CHECK(!lift_mutex_try_lock(&m)); atomic_store(&attempted,1);
 lift_mutex_lock(&m); ready++; lift_cond_broadcast(&c);
 while(!done) CHECK(!lift_cond_wait_ns(&c,&m,UINT64_MAX));
 woken++; lift_mutex_unlock(&m); return NULL;
}
static void *broadcast_worker(void *unused) {
 (void)unused; lift_mutex_lock(&m); ready++;lift_cond_broadcast(&c);
 while(!done) CHECK(!lift_cond_wait_ns(&c,&m,UINT64_MAX));
 woken++;lift_mutex_unlock(&m);return NULL;
}
int main(int argc,char **argv) {
 if(argc>1) {
  LiftMutex outer=LIFT_MUTEX_INITIALIZER(LIFT_LOCK_RENDER);
  LiftMutex inner=LIFT_MUTEX_INITIALIZER(LIFT_LOCK_HEAP);
  if(!strcmp(argv[1],"rank")) {lift_mutex_lock(&inner);lift_mutex_lock(&outer);}
  else if(!strcmp(argv[1],"yield")) {lift_mutex_lock(&inner);lift_sync_assert_unlocked();}
  else {CHECK(!lift_cond_init(&c));lift_mutex_lock(&outer);lift_mutex_lock(&inner);lift_cond_wait_ns(&c,&inner,0);}
  return 9;
 }
 CHECK(!lift_cond_init(&c)); CHECK(lift_mutex_try_lock(&m));
 struct timespec a,b;clock_gettime(CLOCK_MONOTONIC,&a);
 CHECK(lift_cond_wait_ns(&c,&m,2000000)==ETIMEDOUT);
 clock_gettime(CLOCK_MONOTONIC,&b);
 uint64_t dt=(uint64_t)(b.tv_sec-a.tv_sec)*1000000000ull+b.tv_nsec-a.tv_nsec;
 CHECK(dt>=2000000 && dt<2000000000ull); lift_mutex_unlock(&m);
 for(unsigned i=0;i<3;i++) {
  atomic_store(&attempted,0);lift_mutex_lock(&m);pthread_t t;
  CHECK(!pthread_create(&t,NULL,worker,NULL));while(!atomic_load(&attempted)) { }
  lift_mutex_unlock(&m);lift_mutex_lock(&m);
  while(ready<i+1) CHECK(!lift_cond_wait_ns(&c,&m,UINT64_MAX));
  done=1;lift_cond_signal(&c);lift_mutex_unlock(&m);CHECK(!pthread_join(t,NULL));
  lift_mutex_lock(&m);done=0;lift_mutex_unlock(&m);
 }
 CHECK(woken==3);ready=done=0;pthread_t many[3];
 for(unsigned i=0;i<3;i++)CHECK(!pthread_create(&many[i],NULL,broadcast_worker,NULL));
 lift_mutex_lock(&m);while(ready!=3)CHECK(!lift_cond_wait_ns(&c,&m,UINT64_MAX));
 done=1;lift_cond_broadcast(&c);lift_mutex_unlock(&m);
 for(unsigned i=0;i<3;i++)CHECK(!pthread_join(many[i],NULL));
 CHECK(woken==6);CHECK(!lift_cond_destroy(&c));CHECK(!lift_mutex_destroy(&m));
 LiftMutex dynamic;CHECK(!lift_mutex_init(&dynamic,LIFT_LOCK_HEAP));lift_mutex_lock(&dynamic);lift_mutex_unlock(&dynamic);CHECK(!lift_mutex_destroy(&dynamic));
 puts("MUTEX_COND monotonic timeout, contention, wait/signal: PASS");return 0;
}
