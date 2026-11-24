/* Step3a: real pthreads exercise actual runtime predicates; no guest launcher. */
#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdatomic.h>
#include <pthread.h>
#include <sched.h>
#include <sys/mman.h>
#include "lift_sync.h"
#include "hle_call.h"
uint8_t *guest;
#include "lift_threads.c"
#define CHECK(x) do { if(!(x)){fprintf(stderr,"FAIL %d %s\n",__LINE__,#x);abort();} }while(0)
#define TIMEOUT UINT64_C(0x8002003c)
unsigned me1_trace_budget;
const uint8_t toc_blob_start[1]={0},toc_blob_end[1]={0};
const char filelist_start[1]={0},filelist_end[1]={0};
void ctx_switch(ThreadCtx *a,ThreadCtx *b){(void)a;(void)b;abort();}
uint64_t call_guest_thread(uint64_t a,uint64_t b,uint64_t c,uint64_t d,uint64_t e){(void)a;(void)b;(void)c;(void)d;(void)e;abort();}
void *recomp_lookup_guest(uint64_t x){(void)x;return NULL;}
uint64_t call_guest_cb(void*a,uint64_t b,uint64_t c,uint64_t d,uint64_t e,uint64_t f,uint64_t g){(void)a;(void)b;(void)c;(void)d;(void)e;(void)f;(void)g;abort();}
void me1_log(const char*a,uint64_t b){(void)a;(void)b;}
void me1_puts(const char*a){(void)a;}
void me1_memcpy_note(uint64_t a){(void)a;}
void me1_heapwatch_memcpy(uint64_t a,uint64_t b,uint64_t c){(void)a;(void)b;(void)c;}
int me1_math_dispatch_frame(const char*a,const uint64_t*b,uint64_t*c,uint64_t d,LiftHleResult*e){(void)a;(void)b;(void)c;(void)d;(void)e;return 0;}
int me1_gnm_dispatch(const char*a,const uint64_t*b,uint64_t*c){(void)a;(void)b;(void)c;return 0;}
int64_t host_sh_call(uint64_t op,uint64_t*b){(void)op;(void)b;return -1;}
int lift_videoout_port_ok(int32_t h){return h==1;}
uint64_t lift_videoout_vblank_count(void){return 0;}
uint64_t lift_videoout_tsc(void){return 0;}
extern int lift_equeue_dispatch(const char*,const uint64_t*,uint64_t*);
static uint64_t call(const char*n,uint64_t d,uint64_t s,uint64_t x,uint64_t c,uint64_t r8){
 uint64_t a[38]={0},out;a[5]=d;a[4]=s;a[3]=x;a[2]=c;a[10]=r8;
 if(lift_equeue_dispatch(n,a,&out))return out;
 return hle_dispatch(n,a);
}

#include <limits.h>
static atomic_int seen[KEY_MAX], key_ready;
static pthread_barrier_t gate;
static int shared_key, loops=100000;
static void *creator(void *unused) {
 (void)unused;pthread_barrier_wait(&gate);
 for(int i=0;i<10000;i++) {
  int k=me1_key_create();
  if(k>=0){CHECK(k>0 && k<KEY_MAX);CHECK(atomic_fetch_add(&seen[k],1)==0);}
 }
 return NULL;
}
static void *owner(void *arg) {
 int slot=*(int*)arg;CHECK(!me1_threads_bind_current(slot));
 for(int k=1;k<KEY_MAX;k++) {
  CHECK(me1_key_get(k)==0);
  me1_key_set(k,((uint64_t)(slot+1)<<48)|(unsigned)k);
 }
 pthread_barrier_wait(&gate);
 for(int i=1;i<=loops;i++) {
  uint64_t v=((uint64_t)(slot+1)<<48)|(unsigned)i;
  me1_key_set(shared_key,v);CHECK(me1_key_get(shared_key)==v);
 }
 me1_threads_complete_current(9);return NULL;
}
static void *held_lock(void *unused) {
 (void)unused;lift_mutex_lock(&thread_lock);atomic_store(&key_ready,1);
 /* New get/set must finish while another thread retains thread_lock. */
 while(atomic_load(&key_ready)==1)sched_yield();
 lift_mutex_unlock(&thread_lock);return NULL;
}
static _Thread_local unsigned long bench_locks,bench_busy;
static _Thread_local uint64_t bench_wait;
static unsigned long locks_by_slot[48],busy_by_slot[48];
static uint64_t wait_by_slot[48];
int __real_pthread_mutex_lock(pthread_mutex_t *m);
int __wrap_pthread_mutex_lock(pthread_mutex_t *m) {
 bench_locks++;
 int rc=pthread_mutex_trylock(m);
 if(rc==EBUSY){bench_busy++;uint64_t begin=wait_now_ns();rc=__real_pthread_mutex_lock(m);bench_wait+=wait_now_ns()-begin;}
 return rc;
}
static void *bench(void *arg) {
 g_current_idx=*(int*)arg;bench_locks=bench_busy=0;bench_wait=0;pthread_barrier_wait(&gate);
 for(int i=1;i<=loops;i++){me1_key_set(shared_key,(unsigned)i);CHECK(me1_key_get(shared_key)==(unsigned)i);}
 locks_by_slot[g_current_idx]=bench_locks;busy_by_slot[g_current_idx]=bench_busy;wait_by_slot[g_current_idx]=bench_wait;return NULL;
}
int main(int argc,char **argv) {
 guest=mmap(NULL,LIFT_GUEST_SIZE,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);CHECK(guest!=MAP_FAILED);
 me1_threads_init(0x5000000);shared_key=me1_key_create();CHECK(shared_key==1);
 if(argc>1 && !strcmp(argv[1],"bench")) {
  int n=argc>2?atoi(argv[2]):8;CHECK(n>0 && n<=48);loops=200000;
  pthread_t t[48];int slots[48];pthread_barrier_init(&gate,NULL,n+1);
  for(int i=0;i<n;i++){slots[i]=i;CHECK(!pthread_create(t+i,NULL,bench,slots+i));}
  uint64_t begin=wait_now_ns();pthread_barrier_wait(&gate);
  for(int i=0;i<n;i++)CHECK(!pthread_join(t[i],NULL));
  uint64_t wall=wait_now_ns()-begin,wait=0;unsigned long locks=0,busy=0;
  for(int i=0;i<n;i++){locks+=locks_by_slot[i];busy+=busy_by_slot[i];wait+=wait_by_slot[i];}
  printf("BENCH threads=%d pairs=%d wall_ns=%llu locks=%lu busy=%lu wait_ns=%llu\n",n,n*loops,(unsigned long long)wall,locks,busy,(unsigned long long)wait);return 0;
 }
 me1_key_set(2,99);CHECK(me1_key_get(2)==0); /* Cannot pre-populate a future key. */
 int bad[]={INT_MIN,-2,-1,0,KEY_MAX,INT_MAX};
 for(unsigned i=0;i<sizeof(bad)/sizeof(*bad);i++){me1_key_set(bad[i],42);CHECK(!me1_key_get(bad[i]));}
 g_current_idx=THREAD_MAX;me1_key_set(shared_key,42);CHECK(!me1_key_get(shared_key));
 g_current_idx=-2;me1_key_set(shared_key,42);CHECK(!me1_key_get(shared_key));g_current_idx=-1;
 me1_key_set(shared_key,123);CHECK(me1_key_get(shared_key)==123);
 pthread_t lock;CHECK(!pthread_create(&lock,NULL,held_lock,NULL));while(!atomic_load(&key_ready))sched_yield();
 me1_key_set(shared_key,124);CHECK(me1_key_get(shared_key)==124);atomic_store(&key_ready,2);CHECK(!pthread_join(lock,NULL));
 /* Real HLE delete stays a no-op; it cannot clear another owner's row. */
 CHECK(!call("scePthreadKeyDelete",shared_key,0,0,0,0));CHECK(me1_key_get(shared_key)==124);
 /* Concurrent creators saturate at 64 with exactly one ticket per key. */
 pthread_t t[8];pthread_barrier_init(&gate,NULL,9);
 for(int i=0;i<8;i++)CHECK(!pthread_create(t+i,NULL,creator,NULL));
 pthread_barrier_wait(&gate);
 for(int i=0;i<loops;i++){me1_key_set(shared_key,(unsigned)i);CHECK(me1_key_get(shared_key)==(unsigned)i);}
 me1_key_set(shared_key,124);
 for(int i=0;i<8;i++)CHECK(!pthread_join(t[i],NULL));pthread_barrier_destroy(&gate);
 for(int k=2;k<KEY_MAX;k++){CHECK(atomic_load(&seen[k])==1);CHECK(!me1_key_get(k));}
 CHECK(g_key_next==KEY_MAX);CHECK(me1_key_create()==-1);
 for(int round=0;round<8;round++) {
  int slots[8];pthread_barrier_init(&gate,NULL,8);
  for(int i=0;i<8;i++){slots[i]=me1_thread_create(0x80,0);CHECK(slots[i]==i);CHECK(!pthread_create(t+i,NULL,owner,slots+i));}
  for(int i=0;i<8;i++){CHECK(!pthread_join(t[i],NULL));CHECK(me1_thread_join_ns(slots[i],0)==9);}
  pthread_barrier_destroy(&gate);CHECK(me1_key_get(shared_key)==124);
 }
 puts("B6_TLS_CONTRACT_STRESS_PASS pairs=6400000 generations=64 creators=8");return 0;
}
