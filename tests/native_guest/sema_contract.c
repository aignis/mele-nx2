/* C1/C2 host contracts: native waiters on the real sceKernel*Sema HLE paths.
 * Expected values follow shadPS4 f952 core/libraries/kernel/threads/semaphore.cpp
 * (OrbisSem::Wait/Signal/Cancel), pending Investigador confirmation.
 * Waiter entry is synchronized explicitly: real pthread_cond_wait calls on
 * sema_changed are counted (--wrap) while sema_lock is still held, then the
 * checker takes sema_lock once, so every counted waiter is atomically parked.
 * Timeouts are safety bounds only, never performance requirements. */
#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <stdatomic.h>
#include <pthread.h>
#include <sched.h>
#include <time.h>
#include <sys/mman.h>
#include "lift_sync.h"
#include "hle_call.h"
uint8_t *guest;
#include "lift_threads.c"
unsigned me1_trace_budget;
const uint8_t toc_blob_start[1]={0},toc_blob_end[1]={0};
const char filelist_start[1]={0},filelist_end[1]={0};
void *recomp_lookup_guest(uint64_t x){(void)x;return NULL;}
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

#define SCE_OK 0u
#define SCE_ETIMEDOUT 0x8002003cu
#define SCE_ECANCELED 0x80020055u
#define SAFETY_NS 3000000000ull

static uint64_t call(const char*n,uint64_t d,uint64_t s,uint64_t x,uint64_t c,uint64_t r8){
 uint64_t a[38]={0},out;a[5]=d;a[4]=s;a[3]=x;a[2]=c;a[10]=r8;
 if(lift_equeue_dispatch(n,a,&out))return out;
 return hle_dispatch(n,a);
}
static void p32(uint64_t p,uint32_t v){memcpy(guest+p,&v,4);}
static uint32_t g32(uint64_t p){uint32_t v;memcpy(&v,guest+p,4);return v;}

int __real_pthread_cond_wait(pthread_cond_t*,pthread_mutex_t*);
static atomic_uint parked;
int __wrap_pthread_cond_wait(pthread_cond_t *c,pthread_mutex_t *m){
 if(c==&sema_changed.native)atomic_fetch_add(&parked,1); /* still under sema_lock */
 return __real_pthread_cond_wait(c,m);
}

static int fails;
static void expect(const char *what,uint64_t got,uint64_t want){
 int ok=got==want;if(!ok)fails++;
 printf("CHECK %s got=0x%llx upstream=0x%llx %s\n",what,(unsigned long long)got,(unsigned long long)want,ok?"PASS":"FAIL");
}
typedef struct { uint32_t id,need; uint64_t rc; atomic_int done; pthread_t th; } Waiter;
static void *waiter_main(void *p){
 Waiter *w=p;lift_preemptive_mode=1;                    /* native waiter, as a bound guest owner */
 w->rc=call("sceKernelWaitSema",w->id,w->need,0,0,0);   /* NULL timeout: infinite */
 atomic_store(&w->done,1);return NULL;
}
static void start(Waiter *w,uint32_t id,uint32_t need){
 w->id=id;w->need=need;w->rc=~0ull;atomic_store(&w->done,0);
 if(pthread_create(&w->th,NULL,waiter_main,w))abort();
}
static void await_parked(unsigned n){
 uint64_t until=lift_wait_clock_ns(0)+SAFETY_NS;
 while(atomic_load(&parked)<n){
  if(lift_wait_clock_ns(0)>until){printf("SETUP_FAIL waiters_not_parked=%u/%u\n",atomic_load(&parked),n);fflush(stdout);_exit(3);}
  sched_yield();
 }
 lift_mutex_lock(&sema_lock);lift_mutex_unlock(&sema_lock);
}
/* 1 if the waiter returned within the safety bound; a blocked waiter is left behind. */
static int finished(Waiter *w){
 uint64_t until=lift_wait_clock_ns(0)+SAFETY_NS;
 while(!atomic_load(&w->done)){if(lift_wait_clock_ns(0)>until)return 0;struct timespec t={0,1000000};nanosleep(&t,NULL);}
 pthread_join(w->th,NULL);return 1;
}
static uint32_t make_sema(int init,int max){
 uint64_t rc=call("sceKernelCreateSema",0x3000,0x3100,0,(uint64_t)init,(uint64_t)max);
 if(rc){printf("SETUP_FAIL create rc=0x%llx\n",(unsigned long long)rc);fflush(stdout);_exit(3);}
 return g32(0x3000);
}
/* Zero timeout: take tokens only if immediately available (upstream Wait with *timeout==0). */
static uint64_t try_take(uint32_t id,uint32_t need){p32(0x3200,0);return call("sceKernelWaitSema",id,need,0x3200,0,0);}

/* C1: CancelSema(S,setCount=3,&n) releases the parked waiter with ECANCELED, n=1, count=3. */
static void case_cancel(void){
 uint32_t id=make_sema(0,8);Waiter w;start(&w,id,1);await_parked(1);
 p32(0x3300,0xffffffffu);
 expect("cancel.rc",call("sceKernelCancelSema",id,3,0x3300,0,0),SCE_OK);
 int fin=finished(&w);expect("cancel.waiter_released",(uint64_t)fin,1);
 if(fin)expect("cancel.waiter_rc",w.rc,SCE_ECANCELED);
 expect("cancel.num_waiters",g32(0x3300),1);
 if(fin){
  for(int i=0;i<3;i++)expect("cancel.token_from_setcount",try_take(id,1),SCE_OK);
  expect("cancel.no_fourth_token",try_take(id,1),SCE_ETIMEDOUT);
 }
}
/* C2: SignalSema(S,2) releases two parked need-1 waiters. */
static void case_signal2(void){
 uint32_t id=make_sema(0,8);Waiter a,b;start(&a,id,1);start(&b,id,1);await_parked(2);
 expect("signal2.rc",call("sceKernelSignalSema",id,2,0,0,0),SCE_OK);
 int fa=finished(&a),fb=finished(&b);
 expect("signal2.waiters_released",(uint64_t)(fa+fb),2);
 if(fa)expect("signal2.waiter_a_rc",a.rc,SCE_OK);
 if(fb)expect("signal2.waiter_b_rc",b.rc,SCE_OK);
}
/* C2b: a need-2 waiter is not released by one token, and is released by the second. */
static void case_need2(void){
 uint32_t id=make_sema(0,8);Waiter w;start(&w,id,2);await_parked(1);
 unsigned before=atomic_load(&parked);
 expect("need2.signal1_rc",call("sceKernelSignalSema",id,1,0,0,0),SCE_OK);
 /* Synchronize on the waiter, not on time: it either re-parks (rechecked predicate) or returns. */
 uint64_t until=lift_wait_clock_ns(0)+SAFETY_NS;
 while(!atomic_load(&w.done) && atomic_load(&parked)==before){if(lift_wait_clock_ns(0)>until)break;sched_yield();}
 lift_mutex_lock(&sema_lock);lift_mutex_unlock(&sema_lock);
 expect("need2.not_released_by_one_token",(uint64_t)atomic_load(&w.done),0);
 if(!atomic_load(&w.done))expect("need2.signal2_rc",call("sceKernelSignalSema",id,1,0,0,0),SCE_OK);
 int fin=finished(&w);expect("need2.released_after_two_tokens",(uint64_t)fin,1);
 if(fin)expect("need2.waiter_rc",w.rc,SCE_OK);
 expect("need2.no_leftover_token",try_take(id,1),SCE_ETIMEDOUT);
}
int main(int argc,char **argv){
 setvbuf(stdout,NULL,_IOLBF,0);
 guest=mmap(NULL,LIFT_GUEST_SIZE,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);if(guest==MAP_FAILED)abort();
 memcpy(guest+0x3100,"c1c2",5);
 me1_threads_init(0x5000000);if(!native_enabled || me1_native_main_start())abort();
 const char *c=argc>1?argv[1]:"";
 if(!strcmp(c,"cancel"))case_cancel();
 else if(!strcmp(c,"signal2"))case_signal2();
 else if(!strcmp(c,"need2"))case_need2();
 else{puts("usage: cancel|signal2|need2");return 2;}
 printf("CASE %s %s fails=%d\n",c,fails?"FAIL":"PASS",fails);fflush(stdout);
 _exit(fails?1:0); /* blocked waiters may remain; never join them */
}
