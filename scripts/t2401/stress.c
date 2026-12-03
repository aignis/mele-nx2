#define _GNU_SOURCE
#include "witness.h"
#include "lift_sync.h"
#include <string.h>
#include <time.h>
_Thread_local unsigned char lift_host_main_context_v2[832];
_Thread_local void *lift_host_active_context_v2;
extern void give_back(void *,uint64_t);
extern uint64_t observe(void *);
static void *arena;static uint64_t W;static RingWitness witness;
static LiftMutex mutex=LIFT_MUTEX_INITIALIZER(LIFT_LOCK_SERVICE);
static LiftCond cond;static unsigned turn,rounds=1000,wraps,padding,pressure;static int enabled=1;
static void *worker(void *arg) {
 unsigned who=(unsigned)(uintptr_t)arg;printf("NATIVE_TID role=producer%u tid=%ld\n",who,syscall(SYS_gettid));
 for(unsigned n=who;n<rounds;n+=2) {
  lift_mutex_lock(&mutex);
  while(turn!=n)if(lift_cond_wait_ns(&cond,&mutex,5000000000ull))abort();
  uint64_t old=W,r=observe(arena),start=old==8?0:old,size=1+(n*17u%5),end=start+size;if(end>8)end=8;
  long tid=enabled?witness_enter(&witness,old,r,8):0;
  if(r!=old)witness_fail("reuse_before_completion",tid,0,old,r);
  if(old==8){wraps++;__asm__ volatile("dmb ish" ::: "memory");*(uint64_t*)((char*)arena+0x27477b8)=0;}
  padding+=end-start<size;
  if(enabled)witness_publish(&witness,tid,old,end,observe(arena),8);
  W=end;
  /* Probe projected admission while live interval remains outstanding. */
  r=observe(arena);uint64_t next=W==8?0:W;
  pressure+=!(r==W||r<next||r>8);
  give_back(arena,end-start);
  if(enabled)witness_complete(W,observe(arena));
  if(enabled)witness_leave(&witness,tid);
  turn++;lift_cond_broadcast(&cond);lift_mutex_unlock(&mutex);
 }
 return 0;
}
int main(int argc,char **argv) {
 setbuf(stdout,0);printf("NATIVE_TID role=main tid=%ld\n",syscall(SYS_gettid));
 if(argc>1&&!strcmp(argv[1],"negative")) {
  long tid=witness_enter(&witness,0,0,8);
  if(!strcmp(argv[2],"reentry"))witness_enter(&witness,0,0,8);
  if(!strcmp(argv[2],"overlap")){atomic_store(&witness.owner,tid+100000);witness_enter(&witness,0,0,8);}
  if(!strcmp(argv[2],"publish"))witness_publish(&witness,tid,4,3,0,8);
  if(!strcmp(argv[2],"return"))witness_complete(3,2);
  return 81;
 }
 if(argc>1)rounds=strtoul(argv[1],0,10);if(argc>2)enabled=atoi(argv[2]);
 arena=calloc(1,0x2748000);if(!arena||rounds<10)return 2;
 lift_cond_init(&cond);struct timespec a,b;clock_gettime(CLOCK_MONOTONIC,&a);
 pthread_t t[2];for(unsigned k=0;k<2;k++)if(pthread_create(&t[k],0,worker,(void*)(uintptr_t)k))return 3;
 for(int k=0;k<2;k++)pthread_join(t[k],0);clock_gettime(CLOCK_MONOTONIC,&b);
 printf("RESULT pass=1 rounds=%u wraps=%u padding=%u pressure=%u witness=%d elapsed_ns=%lu\n",rounds,wraps,padding,pressure,enabled,(b.tv_sec-a.tv_sec)*1000000000ul+b.tv_nsec-a.tv_nsec);
 return wraps&&padding&&pressure?0:4;
}
