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
void *recomp_lookup_guest(uint64_t x){(void)x;return (void*)1;}
static atomic_uint initialized,wcs_traces,fail_first,helper_reentries;
#ifndef B4_ONCE_NEGATIVE
extern unsigned b4_depth(const char*);
#endif
static uint64_t payload;
static pthread_barrier_t start_barrier;
#ifdef B4_ONCE_NEGATIVE
static pthread_barrier_t callback_barrier;
#endif
uint64_t call_guest_cb(void*a,uint64_t b,uint64_t c,uint64_t d,uint64_t e,uint64_t f,uint64_t g){
 (void)a;(void)b;(void)c;(void)d;(void)e;(void)f;(void)g;lift_sync_assert_unlocked();atomic_fetch_add(&initialized,1);
#ifdef B4_ONCE_NEGATIVE
 pthread_barrier_wait(&callback_barrier);
#else
 uint64_t args[38]={0};args[5]=5;CHECK(!hle_dispatch("sceSysmoduleLoadModule",args));
 for(int i=0;i<1000;i++)sched_yield();
 if(atomic_exchange(&fail_first,0))return 0;
 payload=0x1234abcd;
#endif
 return 1;
}
void me1_log(const char*a,uint64_t b){(void)a;(void)b;}
void me1_puts(const char*a){if(!strcmp(a,"[wcs] "))atomic_fetch_add(&wcs_traces,1);}
void me1_memcpy_note(uint64_t a){(void)a;}
void me1_heapwatch_memcpy(uint64_t a,uint64_t b,uint64_t c){(void)a;(void)b;(void)c;}
int me1_math_dispatch_frame(const char*a,const uint64_t*b,uint64_t*c,uint64_t d,LiftHleResult*e){
#ifndef B4_ONCE_NEGATIVE
 if(!strcmp(a,"malloc")){CHECK(b4_depth(a)==2);atomic_fetch_add(&helper_reentries,1);}
#endif
 (void)a;(void)b;(void)c;(void)d;(void)e;return 0;}
int me1_gnm_dispatch(const char*a,const uint64_t*b,uint64_t*c){(void)a;(void)b;(void)c;return 0;}
int64_t host_sh_call(uint64_t op,uint64_t*b){(void)op;(void)b;return -1;}
int lift_videoout_port_ok(int32_t h){return h==1;}
uint64_t lift_videoout_vblank_count(void){return 0;}
uint64_t lift_videoout_tsc(void){return 0;}

#ifndef B4_ONCE_NEGATIVE
extern int b4_classify(const char*);
#endif
typedef struct {int slot,kind,id;uint64_t flag;uint32_t requests[1000];} Worker;
static uint64_t call(const char*n,uint64_t d,uint64_t s,uint64_t x){uint64_t a[38]={0};a[5]=d;a[4]=s;a[3]=x;a[7]=0x90000;return hle_dispatch(n,a);}
static void* work(void* ptr){Worker* w=ptr;CHECK(!me1_threads_bind_current(w->slot));pthread_barrier_wait(&start_barrier);
 if(w->kind==0){uint64_t r=call("_ZSt13_Execute_onceRSt9once_flagPFiPvS1_PS1_ES1_",w->flag,1,0);
#ifndef B4_ONCE_NEGATIVE
  if(r)CHECK(payload==0x1234abcd);
#else
  (void)r;
#endif
 }
 if(w->kind==1){for(int i=0;i<1000;i++)w->requests[i]=(uint32_t)call("sceNpCreateRequest",0,0,0);}
 if(w->kind==2){uint64_t dst=0x10000+0x100*w->id,src=dst+32;uint16_t t[3]={'a','b',0};memcpy(guest+src,t,6);for(int i=0;i<1000;i++){CHECK(call("wcscpy",dst,src,0)==dst);CHECK(!memcmp(guest+dst,t,6));}}
 me1_threads_complete_current(0);return NULL;}
static int compare(const void*a,const void*b){uint32_t x=*(const uint32_t*)a,y=*(const uint32_t*)b;return (x>y)-(x<y);}
static void phase(int kind,uint64_t flag){Worker w[8];pthread_t t[8];pthread_barrier_init(&start_barrier,NULL,9);
 for(int i=0;i<8;i++){w[i]=(Worker){.slot=me1_thread_create(0x80,0),.kind=kind,.id=i,.flag=flag};CHECK(w[i].slot>=0);CHECK(!pthread_create(&t[i],NULL,work,&w[i]));}
 pthread_barrier_wait(&start_barrier);for(int i=0;i<8;i++)CHECK(!pthread_join(t[i],NULL));pthread_barrier_destroy(&start_barrier);
 if(kind==1){uint32_t all[8000];for(int i=0;i<8;i++)memcpy(all+1000*i,w[i].requests,sizeof(w[i].requests));qsort(all,8000,4,compare);for(int i=1;i<8000;i++)CHECK(all[i]==all[i-1]+1);}
}
int main(){guest=mmap(NULL,LIFT_GUEST_SIZE,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);CHECK(guest!=MAP_FAILED);me1_threads_init(0x5000000);
 int main_slot=me1_thread_create(0x80,0);CHECK(main_slot>=0);CHECK(!me1_threads_bind_current(main_slot));
#ifdef B4_IO_ONLY
 CHECK(b4_classify("sceUserServiceInitialize")==0);
 CHECK(b4_classify("scePadInit")==0);CHECK(b4_classify("sceAudioOutInit")==0);
 CHECK(b4_classify("sceImeOpen")==0);CHECK(b4_classify("localeconv")==0);
 CHECK(b4_classify("sceSysmoduleLoadModule")==1);
 CHECK(call("sceUserServiceInitialize",0,0,0)==0);
 CHECK(call("sceUserServiceGetInitialUser",0x2000,0,0)==0);
 uint32_t user=0;memcpy(&user,guest+0x2000,4);CHECK(user==0x10000001u);
 CHECK(call("scePadInit",0,0,0)==0);CHECK(call("sceAudioOutInit",0,0,0)==0);
 puts("B4_IO_ROUTING_PASS actual generated HLE enters IO4 without misc50; bare/unclassified service exclusion retained");return 0;
#endif

#ifdef B4_ONCE_NEGATIVE
 pthread_barrier_init(&callback_barrier,NULL,8);
#endif
#ifndef B4_ONCE_NEGATIVE
 uint64_t allocated=call("realloc",0,64,0);CHECK(allocated&&helper_reentries==1);CHECK(!call("free",allocated,0,0));
#endif
 phase(0,0x1000);CHECK(initialized==1);CHECK(guest[0x1000]==1&&guest[0x1001]==0);
#ifndef B4_ONCE_NEGATIVE
 initialized=0;fail_first=1;phase(0,0x1100);CHECK(initialized==2);CHECK(guest[0x1100]==1&&guest[0x1101]==0);
 phase(1,0);phase(2,0);CHECK(wcs_traces==12);
 CHECK(b4_classify("strcpy")==0);CHECK(b4_classify("strtok")==1);CHECK(b4_classify("sceSysmoduleLoadModule")==1);CHECK(b4_classify("sceNpCreateRequest")==1);
 CHECK(b4_classify("gmtime")==1);CHECK(b4_classify("localtime")==1);CHECK(b4_classify("localtime_s")==0);CHECK(b4_classify("qsort")==0);
 CHECK(b4_classify("scePthreadCreate")==0);CHECK(b4_classify("scePthreadMutexLock")==2);CHECK(b4_classify("_ZSt13_Execute_onceRSt9once_flagPFiPvS1_PS1_ES1_")==0);
#endif
 puts("B4 HLE PASS once race + retry + unlocked reentrant callback + 8000 unique requests + atomic trace limit + classification");}
