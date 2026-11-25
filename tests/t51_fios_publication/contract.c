#define _GNU_SOURCE
#include "cases.h"
#include "lift_sync.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <pthread.h>
#include <stdatomic.h>
#include <sched.h>
#include <signal.h>
#include <unistd.h>
#define CHECK(x) do{if(!(x)){fprintf(stderr,"FAIL %d %s\n",__LINE__,#x);abort();}}while(0)
static T51Case current;
static _Thread_local int live,query_role;
static unsigned acquired,released;static int monitor,blocked,failure;
static atomic_uint attempted,allow,query_waiting,query_done;
int t51_token_live(void){return live;}
extern int __real_pthread_mutex_lock(pthread_mutex_t*);extern int __real_pthread_cond_wait(pthread_cond_t*,pthread_mutex_t*);
int __wrap_pthread_mutex_lock(pthread_mutex_t*m){CHECK(!live);return __real_pthread_mutex_lock(m);}
int __wrap_pthread_cond_wait(pthread_cond_t*c,pthread_mutex_t*m){if(query_role)atomic_store(&query_waiting,1);return __real_pthread_cond_wait(c,m);}
uint64_t lift_vc_memory_write_acquire(uint64_t address,uint64_t bytes){
 CHECK(!lift_sync_depth&&!live);
 if(monitor){CHECK(address==current.address&&bytes==current.size);acquired++;if(blocked){atomic_store(&attempted,1);while(!atomic_load(&allow))sched_yield();}if(failure)return failure==1?0:UINT64_MAX;}
 live=1;return 7;
}
void lift_vc_memory_write_release(uint64_t token){CHECK(token==7&&!lift_sync_depth&&live);live=0;if(monitor){released++;CHECK(!memcmp(t51_guest+current.address,current.expected,current.size));}}
static void*reader(void*p){(void)p;CHECK(t51_execute(&current)==current.ret);return 0;}
static void*query(void*p){(void)p;query_role=1;CHECK(t51_call("sceFiosFHTell",current.fh,0,0,0,0)==current.pos);atomic_store(&query_done,1);return 0;}
static void aborted(int sig){(void)sig;for(size_t i=0;i<current.size;i++)if(t51_guest[current.address+i]!=0xa5)_exit(91);write(1,"REJECTED_BEFORE_PUBLICATION\n",28);_exit(77);}
int main(int argc,char**argv){
 CHECK(argc>=2);uint8_t*arena=mmap(0,0xe0000000ULL,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);CHECK(arena!=MAP_FAILED);
 const char*id=argv[1];blocked=!strcmp(id,"ordered");t51_prepare(blocked?"read-large":id,arena,0xfff,&current);memset(arena+current.address-16,0xa5,(current.size?current.size:64)+32);
 if(!strcmp(id,"open-alias"))strcpy((char*)arena+current.address,"data.bin");
 uint8_t tail[16];memcpy(tail,arena+current.address+(current.size?current.size:64),16);
 acquired=released=0;monitor=1;
 if(argc>2){failure=!strcmp(argv[2],"zero")?1:2;signal(SIGABRT,aborted);}
 if(blocked){pthread_t a,b;CHECK(!pthread_create(&a,0,reader,0));while(!atomic_load(&attempted))sched_yield();CHECK(t51_try_fios_lock());CHECK(!pthread_create(&b,0,query,0));while(!atomic_load(&query_waiting)&&!atomic_load(&query_done))sched_yield();CHECK(atomic_load(&query_waiting)&&!atomic_load(&query_done));CHECK(t51_live_allocations()==1&&t51_peak_allocations()==1);atomic_store(&allow,1);CHECK(!pthread_join(a,0));CHECK(!pthread_join(b,0));}
 else CHECK(t51_execute(&current)==current.ret);
 #ifdef T51_BASELINE
 CHECK(!acquired&&!released);
#else
 CHECK(acquired==(current.size?1u:0u)&&released==acquired);
#endif
 if(current.size)CHECK(!memcmp(arena+current.address,current.expected,current.size));else for(unsigned j=0;j<64;j++)CHECK(arena[current.address+j]==0xa5);
 for(unsigned j=0;j<16;j++)CHECK(arena[current.address-16+j]==0xa5&&arena[current.address+(current.size?current.size:64)+j]==tail[j]);
 monitor=0;t51_post(&current);CHECK(!t51_live_allocations()&&t51_peak_allocations()<=1);
 printf("FIOS_CASE %s bytes=%zu ret=%llx position=%llu read_calls=%u PASS\n",id,current.size,(unsigned long long)current.ret,(unsigned long long)current.pos,t51_read_calls);
}
