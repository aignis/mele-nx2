#define _GNU_SOURCE
#include "cases.h"
#include "lift_sync.h"
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <signal.h>
#include <unistd.h>
#define CHECK(x) do{if(!(x)){fprintf(stderr,"FAIL %d %s\n",__LINE__,#x);abort();}}while(0)
static T52Case current;static _Thread_local int live;static unsigned acquired,released;static int failure;static LiftMutex held=LIFT_MUTEX_INITIALIZER(LIFT_LOCK_SERVICE);
extern unsigned t52_notes,t52_heapwatch,t52_invalidates,hle_guard_hits;
static uint8_t before[16384];static const uint64_t begin=0x40000000;
int t52_token_live(void){return live;}
extern int __real_pthread_mutex_lock(pthread_mutex_t*);
int __wrap_pthread_mutex_lock(pthread_mutex_t*m){CHECK(!live);return __real_pthread_mutex_lock(m);}
uint64_t lift_vc_memory_write_acquire(uint64_t a,uint64_t n){CHECK(!lift_sync_depth&&!live&&n&&a==current.dst&&n==current.n);acquired++;if(failure==1||failure==2)return failure==1?0:UINT64_MAX;live=1;return 7;}
void lift_vc_memory_write_release(uint64_t token){CHECK(token==7&&live&&!lift_sync_depth);CHECK(!memcmp(guest+current.dst,current.expected,current.size));live=0;released++;}
static void aborted(int sig){(void)sig;if(memcmp(guest+begin,before,sizeof before))_exit(91);write(1,"REJECTED_BEFORE_WRITE\n",22);_exit(77);}
static void one(const char*route,const char*id){
 memset(guest+begin,0x11,sizeof before);t52_prepare(route,id,guest,begin+0xfff,&current);memcpy(before,guest+begin,sizeof before);
 acquired=released=t52_notes=t52_heapwatch=t52_invalidates=hle_guard_hits=0;
 if(failure==3)lift_mutex_lock(&held);
 CHECK(t52_execute(&current)==current.ret);CHECK(!live);
#ifdef T52_BASELINE
 CHECK(!acquired&&!released);
#else
 CHECK(acquired==(current.size?1u:0u)&&released==acquired);
#endif
 uint8_t expected[sizeof before];memcpy(expected,before,sizeof before);if(current.size)memcpy(expected+current.dst-begin,current.expected,current.size);CHECK(!memcmp(guest+begin,expected,sizeof expected));
 CHECK(t52_notes==(!strcmp(route,"bare")&&!strcmp(current.name,"memcpy")&&current.valid));
#ifdef __aarch64__
 CHECK(t52_heapwatch==t52_notes);
#endif
 CHECK(t52_invalidates==(!strcmp(route,"bare")?0u:(current.size?1u:0u)));
 printf("LIBC_CASE route=%s case=%s bytes=%zu ret=%llx guard=%u notes=%u invalidates=%u PASS\n",route,id,current.size,(unsigned long long)current.ret,hle_guard_hits,t52_notes,t52_invalidates);
}
int main(int argc,char**argv){CHECK(argc>=2);guest=mmap(0,0xe0000000ULL,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);CHECK(guest!=MAP_FAILED);
 if(argc>3){failure=!strcmp(argv[3],"zero")?1:!strcmp(argv[3],"max")?2:3;signal(SIGABRT,aborted);}
 if(argc>2)one(argv[1],argv[2]);else for(size_t i=0;i<t52_id_count;i++)one(argv[1],t52_ids[i]);return 0;}
