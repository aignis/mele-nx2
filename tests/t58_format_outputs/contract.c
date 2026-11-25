#define _GNU_SOURCE
#include "api.h"
#include "lift_sync.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <signal.h>
#include <unistd.h>
#include <stdatomic.h>
#define END 0xe0000000ULL
#define CHECK(x) do{if(!(x)){fprintf(stderr,"FAIL %d %s %s\n",__LINE__,#x,current.id);abort();}}while(0)
static T58Case current;static _Thread_local unsigned live;static unsigned acquired,released,selected=1;
static int failure,alloc_fail,allocations,waiting;static uint8_t before[T58_BYTES];
static atomic_int first_blocked,release_first,second_done,waiters;
int t58_token_live(void){return live;}
void t58_format_waiting(void){atomic_fetch_add(&waiters,1);}
extern int __real_pthread_mutex_lock(pthread_mutex_t*);
int __wrap_pthread_mutex_lock(pthread_mutex_t*m){CHECK(!live);return __real_pthread_mutex_lock(m);}
extern void*__real_malloc(size_t);extern void*__real_realloc(void*,size_t);extern void __real_free(void*);
void*__wrap_malloc(size_t n){CHECK(!live);if(alloc_fail&&!t58_model_running&&++allocations==alloc_fail)return 0;return __real_malloc(n);}
void*__wrap_realloc(void*p,size_t n){CHECK(!live);if(alloc_fail&&!t58_model_running&&++allocations==alloc_fail)return 0;return __real_realloc(p,n);}
void __wrap_free(void*p){CHECK(!live);__real_free(p);}
static void await(atomic_int*p){for(unsigned i=0;i<5000;i++){if(atomic_load(p))return;usleep(1000);}CHECK(0);}
uint64_t lift_vc_memory_write_acquire(uint64_t a,uint64_t n){CHECK(!lift_sync_depth&&!live&&acquired<current.count);T58Write*w=current.writes+acquired;CHECK(a==w->address&&n==w->size);acquired++;
 if(failure&&acquired==selected){memcpy(before,guest+T58_BEGIN,T58_BYTES);return failure==1?0:UINT64_MAX;}
 if(waiting&&acquired==selected){CHECK(t58_try_format_lock());atomic_store(&first_blocked,1);await(&release_first);}
 live=1;return 7;
}
void lift_vc_memory_write_release(uint64_t t){CHECK(t==7&&live&&!lift_sync_depth&&released<current.count);T58Write*w=current.writes+released;CHECK(!memcmp(guest+w->address,current.expected+w->address-T58_BEGIN,w->size));live=0;released++;}
static uint64_t hash(const uint8_t*p,size_t n){uint64_t h=1469598103934665603ULL;for(size_t i=0;i<n;i++)h=(h^p[i])*1099511628211ULL;return h;}
static void aborted(int sig){(void)sig;if(!failure&&!alloc_fail)_exit(90);if(memcmp(guest+T58_BEGIN,before,T58_BYTES))_exit(91);if(lift_sync_depth||!t58_try_format_lock())_exit(92);write(1,"REJECTED_BEFORE_WRITE_UNLOCKED\n",31);_exit(77);}
static void*second(void*unused){(void)unused;uint64_t a[38]={0};a[5]=T58_BEGIN+0xe000;LiftHleResult r={0};CHECK(hle_dispatch_frame("puts",a,&r)==0);atomic_store(&second_done,1);return 0;}
static void*controller(void*unused){(void)unused;await(&first_blocked);CHECK(t58_try_format_lock());pthread_t thread;CHECK(!pthread_create(&thread,0,second,0));await(&waiters);CHECK(!atomic_load(&second_done));uint64_t a[38]={0};a[5]=T58_BEGIN+0xe000;LiftHleResult r={0};CHECK(hle_dispatch_frame("strlen",a,&r)==5);CHECK(!atomic_load(&second_done));atomic_store(&release_first,1);CHECK(!pthread_join(thread,0));return 0;}
static void one(const char*route,const char*name,const char*mode){
 memset(guest+T58_BEGIN,0x11,T58_BYTES);t58_setup(&current,route,name,mode,guest);memcpy(guest+T58_BEGIN+0xe000,"other",6);memcpy(t58_model_guest+T58_BEGIN+0xe000,"other",6);memcpy(current.expected+0xe000,"other",6);memcpy(before,guest+T58_BEGIN,T58_BYTES);acquired=released=allocations=0;
 pthread_t helper;if(waiting)CHECK(!pthread_create(&helper,0,controller,0));
 CHECK(t58_execute(&current)==current.ret&&!live);
 if(waiting)CHECK(!pthread_join(helper,0));
#if defined(T58_BASELINE) || defined(T58_NO_PROVIDER)
 CHECK(!acquired&&!released);
#else
 CHECK(acquired==current.count&&released==acquired);
#endif
 if(memcmp(guest+T58_BEGIN,current.expected,T58_BYTES)){for(unsigned i=0;i<T58_BYTES;i++)if(guest[T58_BEGIN+i]!=current.expected[i]){fprintf(stderr,"BYTE_MISMATCH offset=%x actual=%x expected=%x\n",i,guest[T58_BEGIN+i],current.expected[i]);break;}CHECK(0);}
 if(!waiting)CHECK(!strcmp(t58_logs(0),t58_logs(1)));
 printf("FORMAT_CASE route=%s case=%s ret=%llx bytes=%llx intervals=%u PASS\n",route,current.id,(unsigned long long)current.ret,(unsigned long long)hash(guest+T58_BEGIN,T58_BYTES),current.count);
}
int main(int argc,char**argv){signal(SIGABRT,aborted);setvbuf(stdout,0,_IONBF,0);CHECK(argc>=2);guest=mmap(0,END,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);t58_model_guest=mmap(0,END,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);CHECK(guest!=MAP_FAILED&&t58_model_guest!=MAP_FAILED);
 if(argc>4){if(!strcmp(argv[4],"wait")){waiting=1;selected=argc>5?atoi(argv[5]):1;}else if(!strcmp(argv[4],"alloc"))alloc_fail=argc>5?atoi(argv[5]):1;else{failure=!strcmp(argv[4],"zero")?1:2;selected=argc>5?atoi(argv[5]):1;}}
 if(argc>2){one(argv[1],argv[2],argv[3]);return 0;}
 const char*modes[]={"gp","literal","empty","truncate","one","zero","null-output","invalid-output","invalid-format","float","mixed","overflow-gp","overflow-fp","star","string","long","alias-string-forward","alias-string-backward","alias-padding","alias-format","alias-format-future","alias-va","alias-va-tail","alias-rsa","alias-stack"};
 for(size_t i=0;i<t58_name_count;i++)for(size_t j=0;j<sizeof modes/sizeof*modes;j++)one(argv[1],t58_names[i],modes[j]);return 0;
}
