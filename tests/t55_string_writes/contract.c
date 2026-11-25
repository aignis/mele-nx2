#define _GNU_SOURCE
#include "api.h"
#include "lift_sync.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <signal.h>
#include <unistd.h>
#define CHECK(x) do{if(!(x)){fprintf(stderr,"FAIL %d %s\n",__LINE__,#x);abort();}}while(0)
static T55Case current;static _Thread_local unsigned live;
static unsigned acquired,released,selected;static int failure,growth;
static uint8_t before[T55_BYTES];static LiftMutex held=LIFT_MUTEX_INITIALIZER(LIFT_LOCK_SERVICE);
int t55_token_live(void){return live;}
extern int __real_pthread_mutex_lock(pthread_mutex_t*);
int __wrap_pthread_mutex_lock(pthread_mutex_t*m){CHECK(!live);return __real_pthread_mutex_lock(m);}
uint64_t lift_vc_memory_write_acquire(uint64_t a,uint64_t n){
 T55Step*s=current.steps+current.index;CHECK(!lift_sync_depth&&!live&&acquired<s->count);T55Write*w=s->writes+acquired;CHECK(a==w->address&&n==w->size);acquired++;
 if(failure&&acquired==selected){memcpy(before,guest+current.begin,T55_BYTES);return failure==1?0:UINT64_MAX;}
 if(growth){
  /* A readback can change source length between planning and acquisition.
     The output must stay inside the reserved plan even with unstable input. */
  uint64_t src=s->args[4];
  if(current.name[0]=='w'){uint16_t v=0x146;memcpy(guest+src+10,&v,2);v=0;memcpy(guest+src+12,&v,2);}
  else{guest[src+5]='F';guest[src+6]=0;w->data[w->size-1]='F';s->after[a-current.begin+n-1]='F';}
 }
 live=1;return 7;
}
void lift_vc_memory_write_release(uint64_t t){T55Write*w=current.steps[current.index].writes+released;CHECK(t==7&&live&&!lift_sync_depth);CHECK(!memcmp(guest+w->address,w->data,w->size));live=0;released++;}
static uint64_t hash(const uint8_t*p,size_t n){uint64_t h=1469598103934665603ULL;for(size_t i=0;i<n;i++)h=(h^p[i])*1099511628211ULL;return h;}
static void aborted(int sig){(void)sig;if(!failure)_exit(90);if(memcmp(guest+current.begin,before,T55_BYTES))_exit(91);write(1,"REJECTED_BEFORE_WRITE\n",22);_exit(77);}
static void one(const char*route,const char*id){
 uint64_t begin=strstr(id,"-end")||strstr(id,"-source-end")||strstr(id,"-full")?0xe0000000ULL-T55_BYTES:0x40000000;
 memset(guest+begin,0x11,T55_BYTES);t55_setup(&current,route,id,guest,begin);
 for(current.index=0;current.index<current.count;current.index++){
  acquired=released=0;T55Step*s=current.steps+current.index;
  uint64_t ret=t55_execute(&current);CHECK(ret==s->ret&&!live);
#if defined(T55_BASELINE) || defined(T55_NO_PROVIDER)
  CHECK(!acquired&&!released);
#else
  CHECK(acquired==s->count&&released==acquired);
#endif
  if(memcmp(guest+begin,s->after,T55_BYTES)){fprintf(stderr,"MISMATCH %s step=%u\n",id,current.index);for(unsigned j=0;j<T55_BYTES;j++)if(guest[begin+j]!=s->after[j]){fprintf(stderr,"offset=%x actual=%x expected=%x\n",j,guest[begin+j],s->after[j]);break;}abort();}
  printf("STR_CASE route=%s case=%s step=%u ret=%llx bytes=%llx PASS\n",route,id,current.index,(unsigned long long)ret,(unsigned long long)hash(guest+begin,T55_BYTES));
 }
}
int main(int argc,char**argv){signal(SIGABRT,aborted);setvbuf(stdout,0,_IONBF,0);CHECK(argc>=2);guest=mmap(0,0xe0000000ULL,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);CHECK(guest!=MAP_FAILED);
 if(argc>3){growth=!strcmp(argv[3],"growth");failure=growth?0:!strcmp(argv[3],"zero")?1:2;selected=argc>4?atoi(argv[4]):1;signal(SIGABRT,aborted);}
 if(argc>2)one(argv[1],argv[2]);else for(size_t i=0;i<t55_id_count;i++)one(argv[1],t55_ids[i]);return 0;
}
