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
static uint64_t g64(uint64_t p){uint64_t v;memcpy(&v,guest+p,8);return v;}
static void p32(uint64_t p,uint32_t v){memcpy(guest+p,&v,4);}
static void delay(void){struct timespec t={0,10000000};nanosleep(&t,NULL);}
static void ready(atomic_int *p){uint64_t until=lift_wait_clock_ns(0)+2000000000;while(!atomic_load(p)){CHECK(lift_wait_clock_ns(0)<until);sched_yield();}}
static uint64_t mutex=0x1000,cond=0x1010,ef,eq;
static int sema,total,predicate;
typedef struct { int slot,kind; pthread_t thread; atomic_int ready,done; uint64_t result; } Worker;
static void *work(void *opaque){
 Worker *w=opaque;CHECK(!me1_threads_bind_current(w->slot));CHECK(me1_current_slot()==w->slot);
 lift_quota_left=1000+w->slot;lift_hle_enter();CHECK(g_hle_depth[w->slot+1]==1);
 delay();CHECK(lift_quota_left==1000u+w->slot);lift_hle_leave();
 if(w->kind==0){atomic_store(&w->ready,1);w->result=(uint32_t)me1_sema_wait_ns(sema,UINT64_MAX);}
 if(w->kind==1){atomic_store(&w->ready,1);w->result=call("scePthreadMutexLock",mutex,0,0,0,0);if(!w->result)CHECK(!call("scePthreadMutexUnlock",mutex,0,0,0,0));}
 if(w->kind==2){CHECK(!call("scePthreadMutexLock",mutex,0,0,0,0));atomic_store(&w->ready,1);while(!predicate)CHECK(!call("scePthreadCondWait",cond,mutex,0,0,0));CHECK(!call("scePthreadMutexUnlock",mutex,0,0,0,0));}
 if(w->kind==3){atomic_store(&w->ready,1);w->result=call("sceKernelWaitEventFlag",ef,1,1,0x4000+16*w->slot,0);}
 if(w->kind==4){atomic_store(&w->ready,1);w->result=call("sceKernelWaitEqueue",eq,0x8000+64*w->slot,1,0x8000+64*w->slot+32,0);}
 if(w->kind==6){atomic_store(&w->ready,1);uint64_t begin=lift_wait_clock_ns(0);w->result=call("scePthreadMutexTimedlock",mutex,20000,0,0,0);CHECK(lift_wait_clock_ns(0)-begin>=15000000);}
 if(w->kind==7){atomic_store(&w->ready,1);atomic_store(&w->done,1);me1_thread_exit(7);abort();}
 if(w->kind==8){
  atomic_store(&w->ready,1);uint64_t ts=0x1800+16*w->slot;CHECK(!call("clock_gettime",0,ts,0,0,0));
  uint64_t sec=g64(ts),ns=g64(ts+8)+20000000;sec+=ns/1000000000;ns%=1000000000;memcpy(guest+ts,&sec,8);memcpy(guest+ts+8,&ns,8);
  uint64_t begin=lift_wait_clock_ns(0);w->result=call("pthread_mutex_timedlock",mutex,ts,0,0,0);CHECK(lift_wait_clock_ns(0)-begin>=15000000);
 }
 if(w->kind==5){atomic_store(&w->ready,1);for(int i=0;i<300;i++){CHECK(!call("scePthreadMutexLock",mutex,0,0,0,0));total++;CHECK(!call("scePthreadMutexUnlock",mutex,0,0,0,0));}}
 atomic_store(&w->done,1);me1_threads_complete_current(7);return NULL;
}
static void start(Worker *w,int kind){memset(w,0,sizeof(*w));w->kind=kind;w->slot=me1_thread_create(0x80,0);CHECK(w->slot>=0);CHECK(!pthread_create(&w->thread,NULL,work,w));ready(&w->ready);}
static void finish(Worker *w){CHECK(me1_thread_join(w->slot)==7);CHECK(!pthread_join(w->thread,NULL));CHECK(atomic_load(&w->done));}
static void *activate_entry(void *unused){
 (void)unused;CHECK(me1_current_slot()==-1 && lift_quota_left==0xffffffffu);
 me1_threads_activate_main();CHECK(lift_quota_left==lift_yield_quota && !me1_wait_concurrent());
 CHECK(!g_hle_depth[0]);return NULL;
}
int main(void){
 guest=mmap(NULL,LIFT_GUEST_SIZE,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);CHECK(guest!=MAP_FAILED);
 me1_threads_init(0x5000000);int control=me1_thread_create(0x80,0);CHECK(control>=0);CHECK(!me1_threads_bind_current(control));
 CHECK(me1_wait_concurrent());lift_quota_left=999;pthread_t entry;CHECK(!pthread_create(&entry,NULL,activate_entry,NULL));CHECK(!pthread_join(entry,NULL));CHECK(lift_quota_left==999);lift_hle_enter();lift_quota_tick();CHECK(lift_quota_left==999);lift_hle_leave();
 CHECK(!call("scePthreadMutexInit",mutex,0,0,0,0));CHECK(!call("scePthreadCondInit",cond,0,0,0,0));
 CHECK(!call("sceKernelCreateEventFlag",0x1020,0,0,0,0));ef=g64(0x1020);
 strcpy((char*)guest+0x1100,"native-wait");CHECK(!call("sceKernelCreateEqueue",0x1030,0x1100,0,0,0));eq=g64(0x1030);CHECK(!call("sceKernelAddUserEventEdge",eq,42,0,0,0));
 sema=me1_sema_create(0);CHECK(sema>0);Worker a,b;
 start(&a,0);delay();CHECK(!atomic_load(&a.done));CHECK(me1_thread_join_ns(a.slot,20000000)==(int)TIMEOUT);CHECK(!me1_sema_signal(sema));finish(&a);CHECK(!a.result);
 start(&a,0);start(&b,0);CHECK(!me1_sema_signal(sema));
 uint64_t wake_limit=lift_wait_clock_ns(0)+2000000000;while(!atomic_load(&a.done) && !atomic_load(&b.done)){CHECK(lift_wait_clock_ns(0)<wake_limit);sched_yield();}
 CHECK(atomic_load(&a.done)+atomic_load(&b.done)==1);CHECK(!me1_sema_signal(sema));finish(&a);finish(&b);CHECK(!a.result && !b.result);
 uint64_t now=lift_wait_clock_ns(0);CHECK(me1_sema_wait_ns(sema,20000000)==(int)TIMEOUT);CHECK(lift_wait_clock_ns(0)-now>=15000000);
 p32(0x1200,20000);CHECK(call("sceKernelWaitSema",sema,1,0x1200,0,0)==TIMEOUT);
 start(&a,0);delay();CHECK(!me1_sema_delete(sema));CHECK(me1_sema_create(0)==sema);finish(&a);CHECK(a.result==(uint32_t)-1);
 CHECK(!call("scePthreadMutexLock",mutex,0,0,0,0));start(&a,6);finish(&a);CHECK(a.result==TIMEOUT);start(&a,8);finish(&a);CHECK(a.result==60);start(&a,1);delay();CHECK(!atomic_load(&a.done));CHECK(!call("scePthreadMutexUnlock",mutex,0,0,0,0));finish(&a);CHECK(!a.result);
 start(&a,2);CHECK(!call("scePthreadMutexLock",mutex,0,0,0,0));predicate=1;CHECK(!call("scePthreadCondSignal",cond,0,0,0,0));CHECK(!call("scePthreadMutexUnlock",mutex,0,0,0,0));finish(&a);
 CHECK(!call("scePthreadMutexLock",mutex,0,0,0,0));predicate=0;CHECK(!call("scePthreadMutexUnlock",mutex,0,0,0,0));start(&a,2);start(&b,2);
 CHECK(!call("scePthreadMutexLock",mutex,0,0,0,0));predicate=1;CHECK(!call("scePthreadCondBroadcast",cond,0,0,0,0));CHECK(!call("scePthreadMutexUnlock",mutex,0,0,0,0));finish(&a);finish(&b);
 CHECK(!call("scePthreadMutexLock",mutex,0,0,0,0));now=lift_wait_clock_ns(0);CHECK(call("scePthreadCondTimedwait",cond,mutex,20000,0,0)==TIMEOUT);CHECK(lift_wait_clock_ns(0)-now>=15000000);uint64_t ts=0x1300;CHECK(!call("clock_gettime",0,ts,0,0,0));
 uint64_t sec=g64(ts),ns=g64(ts+8)+20000000;sec+=ns/1000000000;ns%=1000000000;memcpy(guest+ts,&sec,8);memcpy(guest+ts+8,&ns,8);
 now=lift_wait_clock_ns(0);CHECK(call("pthread_cond_timedwait",cond,mutex,ts,0,0)==60);CHECK(lift_wait_clock_ns(0)-now>=15000000);
 CHECK(!call("scePthreadMutexUnlock",mutex,0,0,0,0));
 start(&a,3);delay();CHECK(!atomic_load(&a.done));CHECK(!call("sceKernelSetEventFlag",ef,1,0,0,0));finish(&a);CHECK(!a.result);
 CHECK(!call("sceKernelClearEventFlag",ef,0,0,0,0));p32(0x1200,20000);CHECK(call("sceKernelWaitEventFlag",ef,1,1,0x1210,0x1200)==TIMEOUT);
 start(&a,3);delay();CHECK(!call("sceKernelDeleteEventFlag",ef,0,0,0,0));CHECK(!call("sceKernelCreateEventFlag",0x1020,0,0,0,0));CHECK(g64(0x1020)==ef);finish(&a);CHECK(a.result==0x80020003);
 start(&a,4);delay();CHECK(!atomic_load(&a.done));CHECK(!call("sceKernelTriggerUserEvent",eq,42,9,0,0));finish(&a);CHECK(!a.result);
 p32(0x1200,20000);CHECK(call("sceKernelWaitEqueue",eq,0x2000,1,0x2100,0x1200)==TIMEOUT);
 start(&a,4);delay();CHECK(!call("sceKernelDeleteEqueue",eq,0,0,0,0));CHECK(!call("sceKernelCreateEqueue",0x1030,0x1100,0,0,0));CHECK(g64(0x1030)==eq);finish(&a);CHECK(a.result==0x80020009);
 Worker w[4];for(int i=0;i<4;i++)start(&w[i],5);for(int i=0;i<4;i++)finish(&w[i]);CHECK(total==1200);
 start(&a,7);finish(&a);
 CHECK(lift_quota_left==999 && me1_current_slot()==control && !g_hle_depth[control+1]);CHECK(me1_thread_join_ns(control,0)==-1);
 CHECK(!call("scePthreadCondDestroy",cond,0,0,0,0));CHECK(!call("scePthreadMutexDestroy",mutex,0,0,0,0));CHECK(!me1_sema_delete(sema));CHECK(!call("sceKernelDeleteEventFlag",ef,0,0,0,0));CHECK(!call("sceKernelDeleteEqueue",eq,0,0,0,0));
 me1_threads_complete_current(7);CHECK(me1_thread_join_ns(control,0)==7);CHECK(!me1_wait_concurrent());CHECK(!me1_thread_count());
 CHECK(!munmap(guest,LIFT_GUEST_SIZE));puts("NATIVE_TLS_SEMA_MUTEX_COND_EVF_EQ_JOIN_PASS");return 0;
}
