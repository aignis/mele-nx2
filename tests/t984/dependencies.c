#include <assert.h>
#include <stdint.h>
#include <stdatomic.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include "hle_service_locks.h"
static _Thread_local int slot;
int me1_current_slot(void){return slot;}
int me1_wait_concurrent(void){return 1;}
void me1_yield(void){sched_yield();}
static uint64_t cnt_value(void){return lift_wait_clock_ns(0);}
static uint64_t cnt_freq(void){return 1000000000;}
static unsigned char guest[65536];
static int gok(uint64_t p,uint64_t n){return p<sizeof guest && n<=sizeof guest-p;}
static int str_eq(const char*a,const char*b){return !strcmp(a,b);}
static int str_pref(const char*a,const char*b){return !strncmp(a,b,strlen(b));}
static void me1_log(const char*a,uint64_t b){(void)a;(void)b;}
static uint64_t cond_waits,cond_wakes,cond_timeouts,cond_signals;
static void cond_log(const char*a,uint64_t b,int c,uint64_t d){(void)a;(void)b;(void)c;(void)d;}
static LiftMutex sync_lock=LIFT_NAMED_MUTEX_INITIALIZER(LIFT_LOCK_SERVICE,"fixture-sync");
#include "sync_helpers.inc"
typedef struct Wait {
 uint64_t cv,m,us,rc; int depth,invalid,mutex_only;
 _Atomic int parked,done;
 LiftCond *native_cond;
 pthread_t thread;
} Wait;
static _Thread_local Wait *active;
static int test_wait(HleServiceActivation*a,LiftCond*c,uint64_t ns){
 if(active){active->native_cond=c;atomic_fetch_add(&active->parked,1);}
 return hle_service_wait(a,c,ns);
}
#define hle_service_wait test_wait
static uint64_t body(const char*name,uint64_t rdi,uint64_t rsi,uint64_t rdx,HleServiceActivation*activation){
#include "sync_dispatch.inc"
 return 0xdead;
}
#undef hle_service_wait
static uint64_t call(const char*n,uint64_t a,uint64_t b,uint64_t c){
 lift_mutex_lock(&sync_lock);HleServiceActivation x={&sync_lock};
 uint64_t rc=body(n,a,b,c,&x);lift_mutex_unlock(&sync_lock);return rc;
}
#define MUT(n,m) call("scePthreadMutex" n,m,0,0)
#define CV(n,c,m,t) call("scePthreadCond" n,c,m,t)
static void pause_ms(int ms){struct timespec t={ms/1000,(ms%1000)*1000000};nanosleep(&t,0);}
static void until(_Atomic int*p,int n){uint64_t end=cnt_value()+2000000000ull;while(atomic_load(p)<n){assert(cnt_value()<end);pause_ms(1);}}
static _Atomic int next_slot=1;
static void*worker(void*v){
 Wait*w=v;active=w;slot=atomic_fetch_add(&next_slot,1);
 for(int i=0;i<w->depth;i++)assert(MUT("Lock",w->m)==0);
 if(w->mutex_only){w->rc=0;}else w->rc=CV("Timedwait",w->cv,w->m,w->us);
 if(w->invalid)assert(w->rc==0x80020016u);
 else {
  assert(w->rc==0 || w->rc==0x8002003cu);
  for(int i=0;i<w->depth;i++)assert(MUT("Unlock",w->m)==0);
  assert(MUT("Unlock",w->m)==0x80020001u);
 }
 atomic_store(&w->done,1);return 0;
}
static void spawn(Wait*w){assert(!pthread_create(&w->thread,0,worker,w));}
static void join(Wait*w){assert(!pthread_join(w->thread,0));assert(atomic_load(&w->done));}
static void init(uint64_t c,uint64_t m){assert(MUT("Init",m)==0);assert(CV("Init",c,0,0)==0);}
static void dispose(uint64_t c,uint64_t m){assert(CV("Destroy",c,0,0)==0);assert(MUT("Destroy",m)==0);}
int main(void){
 setbuf(stdout,0);slot=0;
 // Signal before entry is not a stored permit. Recursion must survive timeout.
 init(128,256);assert(CV("Signal",128,0,0)==0);
 Wait pre={.cv=128,.m=256,.us=10000,.depth=3};spawn(&pre);join(&pre);assert(pre.rc==0x8002003cu);
 puts("PASS signal-before-not-latched recursive-timeout-depth3");
 // All waiters registered before broadcast; mutex fully released and reacquired.
 Wait many[4]={0};
 for(int i=0;i<4;i++){many[i]=(Wait){.cv=128,.m=256,.us=500000,.depth=3};spawn(&many[i]);until(&many[i].parked,1);}
 assert(MUT("Lock",256)==0);assert(CV("Broadcast",128,0,0)==0);assert(MUT("Unlock",256)==0);
 for(int i=0;i<4;i++){join(&many[i]);assert(many[i].rc==0);}
 puts("PASS broadcast-four-waiters recursive-reacquisition");
 // Independent object signal and native spurious wakes must not satisfy another sequence.
 init(384,512);Wait a={.cv=128,.m=256,.us=500000,.depth=2},b={.cv=384,.m=512,.us=500000,.depth=2};
 spawn(&a);spawn(&b);until(&a.parked,1);until(&b.parked,1);
 lift_mutex_lock(&sync_lock);lift_cond_broadcast(a.native_cond);lift_mutex_unlock(&sync_lock);
 until(&a.parked,2);assert(!atomic_load(&a.done));assert(!atomic_load(&b.done));
 assert(CV("Signal",128,0,0)==0);join(&a);assert(a.rc==0);
 assert(!atomic_load(&b.done));assert(CV("Signal",384,0,0)==0);join(&b);assert(b.rc==0);
 puts("PASS independent-conditions spurious-predicate-recheck");
 // Blocked guest mutex cannot be granted by an unrelated object's notifications.
 assert(MUT("Lock",256)==0);
 Wait lock={.m=256,.depth=1,.mutex_only=1};spawn(&lock);until(&lock.parked,1);
 assert(CV("Signal",384,0,0)==0);pause_ms(2);assert(!atomic_load(&lock.done));
 assert(MUT("Unlock",256)==0);join(&lock);puts("PASS independent-mutex-contention");
 // Signals before, around and after timeout: success OR ETIMEDOUT are legal at the race.
 int success=0,timeout=0;
 for(int delay=0;delay<=30;delay+=10){
  Wait w={.cv=128,.m=256,.us=20000,.depth=3};spawn(&w);until(&w.parked,1);pause_ms(delay);
  assert(CV("Signal",128,0,0)==0);join(&w);
  success+=w.rc==0;timeout+=w.rc==0x8002003cu;
 }
 printf("PASS concurrent-timeout-signal success=%d timeout=%d recursion=3",success,timeout);puts("");
 // Destroy/reinitialize while parked must invalidate the old waiter, never confer new ownership.
 for(int which=0;which<2;which++){
  Wait w={.cv=128,.m=256,.us=500000,.depth=3,.invalid=1};spawn(&w);until(&w.parked,1);
  lift_mutex_lock(&sync_lock);
  HleServiceActivation activation={&sync_lock};
  uint64_t address=which?256:128;
  int old=(int)(*(uint64_t*)(guest+address)&0xffffu);
  assert(body(which?"scePthreadMutexDestroy":"scePthreadCondDestroy",address,0,0,&activation)==0);
  sync_next=old; /* test-only allocator steering: force actual same-slot generation reuse */
  assert(body(which?"scePthreadMutexInit":"scePthreadCondInit",address,0,0,&activation)==0);
  assert((*(uint64_t*)(guest+address)&0xffffu)==(unsigned)old);
  lift_mutex_unlock(&sync_lock);
  join(&w);
  assert(MUT("Trylock",256)==0);assert(MUT("Unlock",256)==0);
  Wait fresh={.cv=128,.m=256,.us=10000,.depth=2};spawn(&fresh);join(&fresh);assert(fresh.rc==0x8002003cu);
 }
 puts("PASS destroy-reuse-condition-and-associated-mutex EINVAL-old fresh-timeout");
 // Several conditions depend on one mutex; remove a middle node by signalling,
 // then destroy/reuse the mutex to release every remaining old-generation wait.
 init(640,768);assert(CV("Init",896,0,0)==0);assert(CV("Init",1152,0,0)==0);
 Wait deps[3]={0};
 for(int i=0;i<3;i++){deps[i]=(Wait){.cv=(uint64_t)(640+256*i),.m=768,.us=1000000,.depth=3,.invalid=i!=1};spawn(&deps[i]);until(&deps[i].parked,1);}
 assert(CV("Signal",896,0,0)==0);join(&deps[1]);assert(deps[1].rc==0);
 lift_mutex_lock(&sync_lock);HleServiceActivation ac={&sync_lock};
 int old=(int)(*(uint64_t*)(guest+768)&0xffffu);
 assert(body("scePthreadMutexDestroy",768,0,0,&ac)==0);sync_next=old;
 assert(body("scePthreadMutexInit",768,0,0,&ac)==0);lift_mutex_unlock(&sync_lock);
 join(&deps[0]);join(&deps[2]);
 puts("PASS shared-mutex-dependencies middle-unlink destroy-reuse-all-waiters");
 dispose(640,768);assert(CV("Destroy",896,0,0)==0);assert(CV("Destroy",1152,0,0)==0);
 dispose(128,256);dispose(384,512);puts("T981_CONDITIONS_PASS");
}
