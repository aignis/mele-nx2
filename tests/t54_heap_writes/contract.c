#define _GNU_SOURCE
#include "api.h"
#include "lift_sync.h"
#include "lift_guest_write.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <pthread.h>
#include <stdatomic.h>
#include <sched.h>
#include <time.h>
#include <signal.h>
#include <unistd.h>
#include <sys/mman.h>
#define CHECK(x) do{if(!(x)){fprintf(stderr,"FAIL %d %s\n",__LINE__,#x);exit(20);}}while(0)
static pthread_mutex_t memory=PTHREAD_MUTEX_INITIALIZER;
static _Thread_local int live,role;
static atomic_uint attempted,allow,waiting,second_done,requests;
static unsigned block_at,fail_at,fail_kind;static int monitor;
static uint8_t failure_before[65536],failure_out[32];static const uint64_t region=0x10000000,bytes=65536,out=0x200fff;
static T54Case current;
int t54_token_live(void){return live;}
extern int __real_pthread_mutex_lock(pthread_mutex_t*);extern int __real_pthread_cond_wait(pthread_cond_t*,pthread_mutex_t*);
int __wrap_pthread_mutex_lock(pthread_mutex_t*m){CHECK(!live);return __real_pthread_mutex_lock(m);}
int __wrap_pthread_cond_wait(pthread_cond_t*c,pthread_mutex_t*m){if(role==2)atomic_store(&waiting,1);return __real_pthread_cond_wait(c,m);}
uint64_t lift_vc_memory_write_acquire(uint64_t address,uint64_t n){
 CHECK(!live&&!lift_sync_depth&&n&&address<0xe0000000ULL&&n<=0xe0000000ULL-address);
 if(monitor){unsigned count=atomic_fetch_add(&requests,1)+1;
  CHECK((address>=0x10000000&&address<0x40000000&&n==0x40000000-address)||(address==out&&(n==8||n==32)));
  if(fail_at==count){memcpy(failure_before,guest+region,bytes);memcpy(failure_out,guest+out,32);return fail_kind==1?0:UINT64_MAX;}
  if(block_at==count){atomic_store(&attempted,1);while(!atomic_load(&allow))sched_yield();}}
 CHECK(!pthread_mutex_lock(&memory));live=1;return 7;
}
void lift_vc_memory_write_release(uint64_t token){CHECK(token==7&&live&&!lift_sync_depth);live=0;CHECK(!pthread_mutex_unlock(&memory));}
static void aborted(int sig){(void)sig;if(memcmp(guest+region,failure_before,bytes)||memcmp(guest+out,failure_out,32))_exit(91);write(1,"REJECTED_BEFORE_WRITE\n",22);_exit(77);}
static void normalise(uint8_t*data,uint8_t*base,uint8_t*actual){for(size_t i=0;i<bytes;i+=8){uint64_t v;memcpy(&v,data+i,8);if(v>=(uintptr_t)base&&v-(uintptr_t)base<0xe0000000ULL){v=(uintptr_t)actual+v-(uintptr_t)base;memcpy(data+i,&v,8);}}}
static uint64_t hash(const uint8_t*p,size_t n){uint64_t h=0xcbf29ce484222325ULL;for(size_t i=0;i<n;i++){h^=p[i];h*=0x100000001b3ULL;}return h;}
static void wait_for(atomic_uint*p){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);time_t end=t.tv_sec+8;while(!atomic_load(p)){clock_gettime(CLOCK_MONOTONIC,&t);CHECK(t.tv_sec<end);sched_yield();}}
static void*blocked_owner(void*x){(void)x;role=1;uint64_t value=t54_step(&current,0);CHECK(!strcmp(current.id,"posix")?value==0:value!=0);return 0;}
static void*blocked_waiter(void*x){(void)x;role=2;T54Case c=current;CHECK(t54_call(&c,0,"malloc",64,0,0,0));atomic_store(&second_done,1);return 0;}
static void blocked(void){
 pthread_t a,b;block_at=!strcmp(current.id,"posix")?2:1;monitor=1;uint64_t old=current.provider==2?t54_bare_top():t54_core_top();CHECK(!pthread_create(&a,0,blocked_owner,0));wait_for(&attempted);
 CHECK(current.provider==2?t54_bare_try_lock():t54_core_try_lock());if(block_at==1)CHECK((current.provider==2?t54_bare_top():t54_core_top())==old);
 uint64_t args[40]={0},untouched=0x1234;CHECK(!lift_heap_dispatch("unrelated",args,&untouched)&&untouched==0x1234);
 CHECK(!pthread_create(&b,0,blocked_waiter,0));wait_for(&waiting);CHECK(!atomic_load(&second_done));atomic_store(&allow,1);CHECK(!pthread_join(a,0));CHECK(!pthread_join(b,0));monitor=0;printf("HEAP_GATE phase=%u lock_available=1 second_waits=1 pre_mutation_top_checked=%u PASS\n",block_at,block_at==1);
}
static void*churn(void*x){role=(int)(uintptr_t)x;T54Case c=current;
 for(unsigned i=0;i<1000;i++){uint64_t p=t54_call(&c,0,"malloc",64,0,0,0);CHECK(p);uint64_t token=lift_guest_write_begin(p,64);memset(guest+p,role,64);lift_guest_write_end(token);
  uint64_t q=t54_call(&c,0,"realloc",p,384,0,0);CHECK(q);for(unsigned j=0;j<64;j++)CHECK(guest[q+j]==role);CHECK(!t54_call(&c,0,"free",q,0,0,0));}
 return 0;}
int main(int argc,char**argv){
 CHECK(argc>=3);int provider=!strcmp(argv[1],"bare")?2:!strcmp(argv[1],"fast")?1:0;const char*id=argv[2];if(!strcmp(id,"zero-env"))CHECK(!setenv("ME1_HEAP_ZERO","1",1));
 guest=mmap(0,0xe0000000ULL,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);t54_model_guest=mmap(0,0xe0000000ULL,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);CHECK(guest!=MAP_FAILED&&t54_model_guest!=MAP_FAILED);memset(guest+region,0x22,bytes);memset(t54_model_guest+region,0x22,bytes);
 T54Case model;t54_setup(&model,provider,t54_model_guest,!strcmp(id,"blocked-output")?"posix":(!strcmp(id,"blocked")||!strcmp(id,"concurrent"))?"malloc":id,out);t54_setup(&current,provider,guest,!strcmp(id,"blocked-output")?"posix":(!strcmp(id,"blocked")||!strcmp(id,"concurrent"))?"malloc":id,out);
 if(!strcmp(id,"blocked")||!strcmp(id,"blocked-output")){blocked();return 0;}
 if(!strcmp(id,"concurrent")){pthread_t a,b;CHECK(!pthread_create(&a,0,churn,(void*)1));CHECK(!pthread_create(&b,0,churn,(void*)2));CHECK(!pthread_join(a,0));CHECK(!pthread_join(b,0));if(provider!=2)CHECK(!t54_core_check());printf("HEAP_CONCURRENT 2x1000 malloc_realloc_free contents=PASS\n");return 0;}
 t54_step(&model,1);uint8_t expected[bytes];memcpy(expected,t54_model_guest+region,bytes);normalise(expected,t54_model_guest,guest);uint8_t expected_out[32];memcpy(expected_out,t54_model_guest+out,32);
 if(argc>3){fail_at=(unsigned)strtoul(argv[3],0,10);fail_kind=argc>4&&!strcmp(argv[4],"max")?2:1;signal(SIGABRT,aborted);}monitor=1;
 t54_step(&current,0);monitor=0;
 CHECK(current.result==model.result);CHECK(!memcmp(guest+region,expected,bytes));CHECK(!memcmp(guest+out,expected_out,32));if(provider!=2)CHECK(!t54_core_check());t54_verify(&model,1);t54_verify(&current,0);
 /* Hash only normalised allocator metadata; guest pointers remain offsets. */
 uint8_t stable[bytes];memcpy(stable,expected,bytes);normalise(stable,guest,0);
 printf("T54_CASE route=%s case=%s ret=%llx heap_hash=%llx out_hash=%llx PASS\n",argv[1],id,(unsigned long long)current.result,(unsigned long long)hash(stable,bytes),(unsigned long long)hash(expected_out,32));
}
