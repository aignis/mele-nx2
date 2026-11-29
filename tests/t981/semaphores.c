#include <assert.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include "lift_sync.h"
static _Thread_local int current;
int me1_current_slot(void){return current;}
int me1_wait_concurrent(void){return 1;}
void me1_yield(void){sched_yield();}
static LiftMutex thread_lock=LIFT_MUTEX_INITIALIZER(LIFT_LOCK_THREAD);
static LiftMutex sema_lock=LIFT_MUTEX_INITIALIZER(LIFT_LOCK_SERVICE);
static LiftCond sema_changed;
static int sema_cond_ready,lift_preemptive_mode=1;
#define THREAD_MAX 48
static struct {int ps4_priority;} g_threads[THREAD_MAX];
static _Thread_local int g_current_idx=-1;
static uint64_t audio_observed_wait_ns;
static uint64_t wait_now_ns(void){return lift_wait_clock_ns(0);}
static uint64_t wait_deadline(uint64_t ns){uint64_t n=wait_now_ns();return ns>UINT64_MAX-n?UINT64_MAX:n+ns;}
static uint64_t wait_left(uint64_t until){uint64_t n=wait_now_ns();return until==UINT64_MAX?until:until>n?until-n:0;}
static void thread_event(const char*a,int b,int c){(void)a;(void)b;(void)c;}
int me1_sema_wait_ns(int,uint64_t);
typedef struct {int id,rc;_Atomic int parked,done;pthread_t thread;} Wait;
static _Thread_local Wait*active;
static int test_wait(LiftCond*c,LiftMutex*m,uint64_t ns){
 if(active)atomic_fetch_add(&active->parked,1);
 return lift_cond_wait_ns(c,m,ns);
}
#define lift_cond_wait_ns test_wait
#include "sema_core.inc"
#undef lift_cond_wait_ns
static unsigned char guest[4096];
static int gok(uint64_t p,uint64_t n){return p<sizeof guest && n<=sizeof guest-p;}
static int str_eq(const char*a,const char*b){return !strcmp(a,b);}
static uint64_t hle(const char*name,uint64_t rdi,uint64_t rsi,uint64_t rdx){
#include "sema_hle.inc"
 return 0xdead;
}
static void pause_ms(int ms){struct timespec t={ms/1000,(ms%1000)*1000000};nanosleep(&t,0);}
static void until(_Atomic int*p,int n){uint64_t end=wait_now_ns()+2000000000;while(atomic_load(p)<n){assert(wait_now_ns()<end);pause_ms(1);}}
static void*worker(void*v){Wait*w=v;active=w;current=1;uint32_t us=500000;w->rc=me1_sema_wait_full(w->id,1,&us,0);atomic_store(&w->done,1);return 0;}
static void spawn(Wait*w){assert(!pthread_create(&w->thread,0,worker,w));until(&w->parked,1);}
static void join(Wait*w,int expected){assert(!pthread_join(w->thread,0));assert(atomic_load(&w->done));assert(w->rc==expected);}
int main(void){
 setbuf(stdout,0);
 for(int del=0;del<2;del++){
  int id=me1_sema_create_ex(0,8,1),other=me1_sema_create_ex(0,8,1);assert(id>0&&other>0&&id!=other);
  Wait w[3]={{.id=id},{.id=id},{.id=id}},independent={.id=other};
  for(int i=0;i<3;i++)spawn(&w[i]);
  spawn(&independent);
  if(del){
   assert(hle("sceKernelDeleteSema",id,0,0)==0);
   int reused=me1_sema_create_ex(2,8,1);assert(reused==id);
   for(int i=0;i<3;i++)join(&w[i],SCE_SEMA_EACCES);
   assert(me1_sema_poll(reused,2)==SCE_SEMA_OK);
   assert(hle("sceKernelDeleteSema",id,0,0)==0);
   assert(hle("sceKernelDeleteSema",id,0,0)==0x80020003u);
   puts("PASS DeleteSema old-waiters=3 result=0x8002000d reused-tokens=2 stale-delete=0x80020003");
  }else{
   memset(guest+128,0xff,4);assert(hle("sceKernelCancelSema",id,2,128)==0);
   int n;memcpy(&n,guest+128,4);assert(n==3);
   for(int i=0;i<3;i++)join(&w[i],SCE_SEMA_ECANCELED);
   assert(me1_sema_poll(id,2)==SCE_SEMA_OK);
   assert(me1_sema_delete(id)==0);
   puts("PASS CancelSema old-waiters=3 result=0x80020055 writeback=3 reset-tokens=2");
  }
  assert(!atomic_load(&independent.done));
  assert(me1_sema_signal_n(other,1)==0);join(&independent,SCE_SEMA_OK);assert(me1_sema_delete(other)==0);
 }
 int id=me1_sema_create_ex(0,1,1);uint32_t us=10000;
 assert(me1_sema_wait_full(id,1,&us,0)==SCE_SEMA_ETIMEDOUT&&us==0);
 assert(me1_sema_signal_n(id,1)==0);assert(me1_sema_poll(id,1)==0);assert(me1_sema_delete(id)==0);
 assert(hle("sceKernelCancelSema",id,0,128)==0x80020003u);
 puts("PASS semaphore-timeout-writeback0 signal-permit-preserved independent-object");
 puts("T981_SEMAPHORES_PASS pthreadCancel=NOT_IMPLEMENTED_NOT_TESTED");
}
