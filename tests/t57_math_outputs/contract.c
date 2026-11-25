#define _GNU_SOURCE
#include "api.h"
#include "lift_sync.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <signal.h>
#include <unistd.h>
#define END 0xe0000000ULL
#define CHECK(x) do{if(!(x)){fprintf(stderr,"FAIL %d %s case=%s\n",__LINE__,#x,current.id);abort();}}while(0)
static T57Case current;static _Thread_local unsigned live;
static unsigned acquired,released;static int failure;static unsigned selected;static uint8_t before[T57_BYTES],zero[4096];
int t57_token_live(void){return live;}
extern int __real_pthread_mutex_lock(pthread_mutex_t*);
int __wrap_pthread_mutex_lock(pthread_mutex_t*m){CHECK(!live);return __real_pthread_mutex_lock(m);}
uint64_t lift_vc_memory_write_acquire(uint64_t a,uint64_t n){
 CHECK(!lift_sync_depth&&!live&&acquired<current.count);T57Write*w=current.writes+acquired;CHECK(a==w->address&&n==w->size);acquired++;
 if(failure&&acquired==selected){memcpy(before,guest+current.begin,T57_BYTES);return failure==1?0:UINT64_MAX;}live=1;return 7;
}
void lift_vc_memory_write_release(uint64_t t){CHECK(t==7&&live&&!lift_sync_depth&&released<current.count);T57Write*w=current.writes+released;CHECK(!memcmp(guest+w->address,w->data,w->size));live=0;released++;}
static uint64_t hash(const uint8_t*p,size_t n){uint64_t h=1469598103934665603ULL;for(size_t i=0;i<n;i++)h=(h^p[i])*1099511628211ULL;return h;}
static void aborted(int sig){if(sig==SIGSEGV){write(1,"BASELINE_WRAP_FAULT\n",20);_exit(78);}if(!failure)_exit(90);if(memcmp(guest+current.begin,before,T57_BYTES)||memcmp(guest,zero,sizeof zero))_exit(91);write(1,"REJECTED_BEFORE_WRITE\n",22);_exit(77);}
static void one(const char*route,const char*name,const char*mode,const char*layout){
 uint64_t begin=!strcmp(layout,"overlap-invalid")||!strcmp(layout,"end")?END-T57_BYTES:0x40000000;
 memset(guest+begin,0x11,T57_BYTES);memset(guest,0x4a,sizeof zero);memcpy(zero,guest,sizeof zero);t57_setup(&current,route,name,mode,layout,guest,begin);memcpy(before,guest+begin,T57_BYTES);
 acquired=released=0;CHECK(t57_execute(&current)==current.want.value&&!live);
 CHECK(current.result.fp_set==current.want.fp_set&&current.result.fp_bits==current.want.fp_bits);
#if defined(T57_BASELINE) || defined(T57_NO_PROVIDER)
 CHECK(!acquired&&!released);
#else
 CHECK(acquired==current.count&&released==acquired);
#endif
 CHECK(!memcmp(guest+begin,current.expected,T57_BYTES));CHECK(!memcmp(guest,zero,sizeof zero));
 printf("MATH_OUTPUT_CASE route=%s case=%s ret=%llx fp=%llu:%llx bytes=%llx PASS\n",route,current.id,(unsigned long long)current.result.value,(unsigned long long)current.result.fp_set,(unsigned long long)current.result.fp_bits,(unsigned long long)hash(guest+begin,T57_BYTES));
}
int main(int argc,char**argv){signal(SIGABRT,aborted);signal(SIGSEGV,aborted);setvbuf(stdout,0,_IONBF,0);CHECK(argc>=2);
 /* Guard pages also make the old UINT64_MAX destination check fail safely. */
 void*map=mmap(0,END+8192,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);CHECK(map!=MAP_FAILED);guest=(uint8_t*)map+4096;CHECK(!mprotect(guest,END,PROT_READ|PROT_WRITE));
 if(argc>5){failure=!strcmp(argv[5],"zero")?1:2;selected=argc>6?atoi(argv[6]):1;}
 if(argc>2){CHECK(argc>=5);one(argv[1],argv[2],argv[3],argv[4]);return 0;}
 for(size_t i=0;i<t57_name_count;i++){
  const char*name=t57_names[i];
  for(size_t k=0;t57_modes[k];k++)one(argv[1],name,t57_modes[k],"disjoint");
  const char*layouts[]={"null-a","null-both","invalid-a","end"};
  for(size_t k=0;k<sizeof layouts/sizeof *layouts;k++)one(argv[1],name,"finite",layouts[k]);
  if(i>=4){const char*pair_layouts[]={"same","forward","backward","tail","adjacent","reverse","null-b","invalid-b","overlap-invalid"};for(size_t k=0;k<sizeof pair_layouts/sizeof *pair_layouts;k++)one(argv[1],name,"fraction",pair_layouts[k]);}
 }
 return 0;
}
