/* SPDX-License-Identifier: MIT */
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
#define CHECK(x) do{if(!(x)){fprintf(stderr,"FAIL line%d %s\n",__LINE__,#x);abort();}}while(0)
uint8_t *guest;
unsigned me1_trace_budget;
static _Thread_local int slot=1;
static atomic_uint hook,yields;
static uint64_t hook_mutex,hook_cond,hook_flag;
extern uint64_t hle_dispatch(const char*,const uint64_t*);
static uint64_t call(const char*n,uint64_t d,uint64_t s,uint64_t x,uint64_t c,uint64_t r8){uint64_t a[38]={0};a[5]=d;a[4]=s;a[3]=x;a[2]=c;a[10]=r8;return hle_dispatch(n,a);}
static uint64_t g64(uint64_t p){uint64_t v;memcpy(&v,guest+p,8);return v;}
static void p64(uint64_t p,uint64_t v){memcpy(guest+p,&v,8);}
static void p32(uint64_t p,uint32_t v){memcpy(guest+p,&v,4);}
void me1_heapwatch_memcpy(uint64_t p,uint64_t n,uint64_t r){(void)p;(void)n;(void)r;}
void me1_memcpy_note(uint64_t n){(void)n;}
void me1_log(const char*n,uint64_t v){(void)n;(void)v;}
void me1_puts(const char*n){(void)n;}
int me1_current_slot(void){return slot;}
uint64_t me1_threads_current_guest_fn(void){return 0x80;}
int me1_thread_create(uint64_t n,uint64_t a){(void)n;(void)a;lift_sync_assert_unlocked();return 0;}
int me1_thread_join(int i){(void)i;lift_sync_assert_unlocked();return 7;}
int me1_thread_detach(int i){(void)i;return 0;}
void me1_switch_to(int i){(void)i;lift_sync_assert_unlocked();}
int me1_key_create(void){return 1;}
void me1_key_set(int k,uint64_t v){(void)k;(void)v;}
uint64_t me1_key_get(int k){(void)k;return 0;}
int me1_sema_create(int i){(void)i;return 1;}
int me1_sema_signal(int i){(void)i;return 0;}
int me1_sema_wait(int i,int tries){(void)i;(void)tries;lift_sync_assert_unlocked();return 0;}
int me1_gnm_dispatch(const char*n,const uint64_t*a,uint64_t*r){(void)n;(void)a;(void)r;return 0;}
int me1_math_dispatch_frame(const char*n,const uint64_t*a,uint64_t*r,uint64_t z,LiftHleResult*out){(void)n;(void)a;(void)r;(void)z;(void)out;return 0;}
void *recomp_lookup_guest(uint64_t rip){(void)rip;return NULL;}
uint64_t call_guest_cb(void *f,uint64_t b,uint64_t fs,uint64_t sp,uint64_t a,uint64_t c,uint64_t e){(void)f;(void)b;(void)fs;(void)sp;(void)a;(void)c;(void)e;lift_sync_assert_unlocked();return 0;}
void me1_time_yield(uint64_t v){(void)v;lift_sync_assert_unlocked();}
void me1_yield(void){
 lift_sync_assert_unlocked();__atomic_fetch_add(&yields,1,__ATOMIC_RELAXED);
 unsigned h=atomic_exchange(&hook,0);int old=slot;slot=2;
 if(h==1){CHECK(!call("scePthreadMutexLock",hook_mutex,0,0,0,0));CHECK(!call("scePthreadCondSignal",hook_cond,0,0,0,0));CHECK(!call("scePthreadMutexUnlock",hook_mutex,0,0,0,0));}
 if(h==2)CHECK(!call("sceKernelSetEventFlag",hook_flag,1,0,0,0));
 if(h==3){CHECK(!call("sceKernelDeleteEventFlag",hook_flag,0,0,0,0));CHECK(!call("sceKernelCreateEventFlag",0x1880,0,0,1,0));}
 if(h==4)CHECK(!call("__cxa_guard_release",0x1800,0,0,0,0));
 if(h==5){CHECK(!call("scePthreadCondDestroy",hook_cond,0,0,0,0));CHECK(!call("scePthreadCondInit",hook_cond,0,0,0,0));}
 slot=old;sched_yield();
}
static void phase(unsigned n,const char*k,const char*p){(void)n;(void)k;(void)p;}
int lift_diag_enabled(void){return 0;}
void lift_perf_note_open(const char*n){(void)n;}
#ifndef FD_FRAGMENT
#define FD_FRAGMENT "fd-fragment.inc"
#endif
#include FD_FRAGMENT
int64_t host_sh_call(uint64_t op,uint64_t *b){return nro_sh_call(op,b);}
extern FILE *lift_fopen_rb_nodir(const char*,int*);
static FILE *watched;
static atomic_uint read_active,close_started;
extern size_t __real_fread(void*,size_t,size_t,FILE*);
extern int __real_fclose(FILE*);
size_t __wrap_fread(void *p,size_t n,size_t count,FILE *f){
 if(f==watched){atomic_store(&read_active,1);while(!atomic_load(&close_started))sched_yield();}
 size_t got=__real_fread(p,n,count,f);if(f==watched)atomic_store(&read_active,0);return got;
}
int __wrap_fclose(FILE *f){if(f==watched)CHECK(!atomic_load(&read_active));return __real_fclose(f);}
static void *fd_reader(void *arg){char data[32];uint64_t b[3]={(uint64_t)(uintptr_t)arg,(uint64_t)(uintptr_t)data,32};CHECK(nro_sh_call(6,b)==0);return NULL;}
static void *fd_closer(void *arg){while(!atomic_load(&read_active))sched_yield();atomic_store(&close_started,1);uint64_t b[1]={(uint64_t)(uintptr_t)arg};CHECK(!nro_sh_call(2,b));return NULL;}
static void fd_lifetime(void){
 char path[1024];snprintf(path,sizeof path,"%sdir/a.bin",ME1_HOST_ROOT);uint64_t b[3]={(uint64_t)(uintptr_t)path,1,strlen(path)};int64_t fd=nro_sh_call(1,b);CHECK(fd>0);watched=g_files[fd];pthread_t a,c;
 CHECK(!pthread_create(&a,NULL,fd_reader,(void*)(uintptr_t)fd));CHECK(!pthread_create(&c,NULL,fd_closer,(void*)(uintptr_t)fd));CHECK(!pthread_join(a,NULL));CHECK(!pthread_join(c,NULL));watched=NULL;
 b[0]=(uint64_t)fd;CHECK(nro_sh_call(6,b)==-1);
}
static atomic_uint constructed;
static uint64_t mutex_sum;
#define COUNT 150
static uint32_t random_values[3*COUNT];
static void *stress(void *arg){
 unsigned id=(unsigned)(uintptr_t)arg;slot=(int)id+10;uint64_t base=0x10000+id*0x2000;
 const char *path=id%2?"/app0/dir/b.bin":"/app0/dir/a.bin";strcpy((char*)guest+base,path);
 for(unsigned i=0;i<COUNT;i++) {
  CHECK(!call("sceFiosFHOpenSync",0,base+1024,base,0,0));uint32_t fh=(uint32_t)g64(base+1024);
  CHECK(fh>0 && fh<64);CHECK(call("sceFiosFHReadSync",0,fh,base+1100,16,0)==16);
  for(unsigned k=0;k<16;k++)CHECK(guest[base+1100+k]==(id%2?'B':'A'));
  CHECK(call("sceFiosFHTell",fh,0,0,0,0)==16);CHECK(!call("sceFiosFHCloseSync",0,fh,0,0,0));
  CHECK(!call("scePthreadMutexLock",0x2000,0,0,0,0));mutex_sum++;CHECK(!call("scePthreadMutexUnlock",0x2000,0,0,0,0));
  random_values[id*COUNT+i]=(uint32_t)call("rand",0,0,0,0,0);
  if(call("__cxa_guard_acquire",0x1800,0,0,0,0)){atomic_fetch_add(&constructed,1);p64(0x1810,0x1234);CHECK(!call("__cxa_guard_release",0x1800,0,0,0,0));}
  CHECK(g64(0x1810)==0x1234);
 }
 return NULL;
}
static int cmp(const void*a,const void*b){uint32_t x=*(const uint32_t*)a,y=*(const uint32_t*)b;return(x>y)-(x<y);}
int main(int argc,char**argv){
 guest=mmap(NULL,3584ull*1024*1024,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);CHECK(guest!=MAP_FAILED);
 if(argc>1){LiftMutex outer=LIFT_MUTEX_INITIALIZER(LIFT_LOCK_RENDER);lift_mutex_lock(&outer);call(argv[1],0x2000,0x2010,1,0,0);return 9;}
 hook_mutex=0x2000;hook_cond=0x2010;
 CHECK(!call("scePthreadMutexLock",hook_mutex,0,0,0,0));CHECK(!call("scePthreadMutexLock",hook_mutex,0,0,0,0));
 hook=1;CHECK(!call("scePthreadCondWait",hook_cond,hook_mutex,0,0,0));
 slot=2;CHECK(call("scePthreadMutexTrylock",hook_mutex,0,0,0,0)==0x80020010);slot=1;
 CHECK(!call("scePthreadMutexUnlock",hook_mutex,0,0,0,0));CHECK(!call("scePthreadMutexUnlock",hook_mutex,0,0,0,0));
 CHECK(!call("scePthreadMutexLock",hook_mutex,0,0,0,0));hook=5;CHECK(call("scePthreadCondWait",hook_cond,hook_mutex,0,0,0)==0x80020016);
 p64(0x1800,0);guest[0x1801]=1;hook=4;CHECK(!call("__cxa_guard_acquire",0x1800,0,0,0,0));
 CHECK(!call("sceKernelCreateEventFlag",0x1880,0,0,0,0));hook_flag=g64(0x1880);hook=2;CHECK(!call("sceKernelWaitEventFlag",hook_flag,1,1,0x1900,0));
 CHECK(!call("sceKernelClearEventFlag",hook_flag,0,0,0,0));hook=3;CHECK(call("sceKernelWaitEventFlag",hook_flag,1,1,0x1900,0)==0x80020003);
 CHECK(!call("sceKernelWaitSema",1,0,0,0,0));CHECK(!call("scePthreadJoin",1,0x1920,0,0,0));CHECK(g64(0x1920)==7);
 CHECK(!call("sceKernelUsleep",1,0,0,0,0));CHECK(!call("sceKernelNanosleep",0x1940,0,0,0,0));
 strcpy((char*)guest+0x1a00,"/app0/dir/");
 uint64_t op=call("sceFiosDHOpen",0,0x1e00,0x1a00,0,0);CHECK(op>0 && op<256);
 CHECK(call("sceFiosOpIsDone",op,0,0,0,0)==1);uint64_t needed=call("sceFiosOpGetActualCount",op,0,0,0,0);CHECK(needed>0);
 CHECK(!call("sceFiosOpDelete",op,0,0,0,0));CHECK(!call("sceFiosDHOpenSync",0,0x1e00,0x1a00,0,needed));uint32_t dh=(uint32_t)g64(0x1e00);
 CHECK(!call("sceFiosDHReadSync",0,dh,0x2200,0,0));CHECK(!call("sceFiosDHReadSync",0,dh,0x2200,0,0));CHECK(call("sceFiosDHReadSync",0,dh,0x2200,0,0)!=0);CHECK(!call("sceFiosDHCloseSync",0,dh,0,0,0));
 /* Reset the guard, compare parallel RNG against the same serial API sequence. */
 p64(0x1800,0);call("srand",123,0,0,0,0);uint32_t expected[3*COUNT];for(unsigned i=0;i<3*COUNT;i++)expected[i]=(uint32_t)call("rand",0,0,0,0,0);call("srand",123,0,0,0,0);
 pthread_t workers[3];for(unsigned i=0;i<3;i++)CHECK(!pthread_create(&workers[i],NULL,stress,(void*)(uintptr_t)i));for(unsigned i=0;i<3;i++)CHECK(!pthread_join(workers[i],NULL));
 CHECK(mutex_sum==3*COUNT && atomic_load(&constructed)==1);qsort(expected,3*COUNT,4,cmp);qsort(random_values,3*COUNT,4,cmp);CHECK(!memcmp(expected,random_values,sizeof expected));
 fd_lifetime();
 /* Direct allocation and recursive bare realloc/mspace calls retain one lock. */
 uint64_t m=call("malloc",32,0,0,0,0);CHECK(m);CHECK(call("realloc",m,64,0,0,0));
 CHECK(!call("sceKernelAllocateDirectMemory",0,0,4096,4096,0));
 printf("SERVICES FIOS/FD+mutex+cond+guard+event+RNG+allocation PASS yields=%u\n",yields);return 0;
}
