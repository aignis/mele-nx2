#define _GNU_SOURCE
#include "cases.h"
#include "lift_sync.h"
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sched.h>
#include <signal.h>
#include <unistd.h>
#include <time.h>
#define CHECK(x) do{if(!(x)){fprintf(stderr,"FAIL %d %s\n",__LINE__,#x);abort();}}while(0)
static pthread_mutex_t memory=PTHREAD_MUTEX_INITIALIZER;
static _Thread_local int live,external;
static unsigned acquired,released,fail_at,fail_kind;
static uint8_t before[16384],failure_before[16384];static const uint64_t begin=0x40000000;
int t53_token_live(void){return live;}
extern int __real_pthread_mutex_lock(pthread_mutex_t*);
int __wrap_pthread_mutex_lock(pthread_mutex_t*m){CHECK(!live);return __real_pthread_mutex_lock(m);}
static int primary(uint64_t address,uint64_t n){return n&&address>=t53_current.address&&address-t53_current.address<t53_current.bytes;}
uint64_t lift_vc_memory_write_acquire(uint64_t address,uint64_t n){
 CHECK(!live&&!lift_sync_depth&&n);
 if(!external&&primary(address,n)){CHECK(n<=t53_current.bytes-(address-t53_current.address));++acquired;
  if(t53_current.sort){CHECK((address-t53_current.address)%t53_current.size==0&&n%t53_current.size==0);}else CHECK(address==t53_current.address&&n==2);
  if(fail_at==acquired){memcpy(failure_before,guest+begin,sizeof failure_before);return fail_kind==1?0:UINT64_MAX;}}
 CHECK(!pthread_mutex_lock(&memory));live=1;return primary(address,n)&&!external?7:9;
}
void lift_vc_memory_write_release(uint64_t token){CHECK(live&&!lift_sync_depth&&(token==7||token==9));live=0;if(token==7)++released;CHECK(!pthread_mutex_unlock(&memory));}
static void aborted(int sig){(void)sig;if(memcmp(guest+begin,failure_before,sizeof failure_before))_exit(91);write(1,"REJECTED_BEFORE_WRITE\n",22);_exit(77);}
static void wait_flag(atomic_uint*p){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);time_t end=t.tv_sec+8;while(!atomic_load(p)){clock_gettime(CLOCK_MONOTONIC,&t);CHECK(t.tv_sec<end);sched_yield();}}
static void*worker(void*p){t53_role=(int)(uintptr_t)p;t53_gsp=0x70000+0x10000*t53_role;CHECK(t53_execute(&t53_current)==1);return 0;}
static void pair(int erase){
 pthread_t a,b;CHECK(!pthread_create(&a,0,worker,(void*)1));wait_flag(&t53_ready);
 if(erase){external=1;uint64_t token=lift_vc_memory_write_acquire(t53_current.address+1,1);__atomic_store_n(guest+t53_current.address+1,0,__ATOMIC_RELAXED);lift_vc_memory_write_release(token);external=0;}
 CHECK(!pthread_create(&b,0,worker,(void*)2));
 struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);time_t end=t.tv_sec+8;
 while(!atomic_load(&t53_waiter_yields)&&atomic_load(&t53_callbacks)<2){clock_gettime(CLOCK_MONOTONIC,&t);CHECK(t.tv_sec<end);sched_yield();}
 unsigned seen=atomic_load(&t53_callbacks);atomic_store(&t53_allow,1);CHECK(!pthread_join(a,0));CHECK(!pthread_join(b,0));
#ifdef T53_BASELINE
 if(erase){CHECK(seen==2&&atomic_load(&t53_callbacks)==2);printf("BASELINE_LOST_EXECUTION_CLAIM\n");exit(42);}
#endif
 CHECK(seen==1&&atomic_load(&t53_callbacks)==1);
}
int main(int argc,char**argv){
 CHECK(argc>=2);guest=mmap(0,0xe0000000ULL,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);CHECK(guest!=MAP_FAILED);memset(guest+begin,0x11,sizeof before);
 t53_prepare(argv[1],guest,begin+0xfff,&t53_current);memcpy(before,guest+begin,sizeof before);
 if(argc>2){fail_at=(unsigned)strtoul(argv[2],0,10);fail_kind=argc>3&&!strcmp(argv[3],"max")?2:1;signal(SIGABRT,aborted);}
 uint64_t ret;
 if(!strcmp(argv[1],"once-two")||!strcmp(argv[1],"once-dma-claim")){pair(!strcmp(argv[1],"once-dma-claim"));ret=1;}
 else {ret=t53_execute(&t53_current);CHECK(ret==t53_current.ret);}
 if(!strcmp(argv[1],"once-initialized"))CHECK(t53_execute(&t53_current)==1);
 if(!strcmp(argv[1],"once-retry")){t53_current.pv=0;CHECK(t53_execute(&t53_current)==1);CHECK(t53_execute(&t53_current)==1);CHECK(t53_execute(&t53_current)==1);t53_current.expected[0]=1;CHECK(atomic_load(&t53_callbacks)==2);}
 if(t53_current.sort&&t53_current.bytes){
  for(uint64_t i=1;i<t53_current.n;i++){int32_t a,b;memcpy(&a,guest+t53_current.address+(i-1)*t53_current.size,4);memcpy(&b,guest+t53_current.address+i*t53_current.size,4);CHECK(a<=b);}
  if(!strcmp(argv[1],"sort-duplicates")){
   unsigned found[16]={0};for(uint64_t i=0;i<t53_current.n;i++){uint8_t*p=guest+t53_current.address+i*t53_current.size;unsigned id=p[4]-0x61;CHECK(id<t53_current.n&&!found[id]++);CHECK(!memcmp(p,before+0xfff+id*t53_current.size,t53_current.size));}
   memcpy(t53_current.expected,guest+t53_current.address,t53_current.bytes);
  }
 }
 uint8_t expected[sizeof before];memcpy(expected,before,sizeof expected);if(t53_current.bytes)memcpy(expected+0xfff,t53_current.expected,t53_current.bytes);CHECK(!memcmp(guest+begin,expected,sizeof expected));
 CHECK(acquired==released&&!live&&!lift_sync_depth);
#ifndef T53_BASELINE
 if(t53_current.bytes)CHECK(acquired);
#else
 CHECK(!acquired);
#endif
 uint64_t hash=0xcbf29ce484222325ULL;for(size_t i=0;i<sizeof before;i++){hash^=guest[begin+i];hash*=0x100000001b3ULL;}
 printf("T53_CASE %s ret=%llu callbacks=%u comparisons=%u hash=%llx PASS\n",argv[1],(unsigned long long)ret,atomic_load(&t53_callbacks),atomic_load(&t53_comparisons),(unsigned long long)hash);
}
