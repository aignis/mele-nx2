/* Host test for T4065: the sema-domain lock must only be released by the
 * thread the kernel says owns it.
 *
 * The model is deliberately faithful to Horizon/libnx:
 *  - a Mutex is a single owner-tag word (bits 0..29, bit 30 = contention);
 *  - svcArbitrateLock(wait_tag, word, self) returns 0xE401 when wait_tag is a
 *    closed KThread handle, and never acquires for tag 0;
 *  - condvarWaitTimeout releases the mutex, wakes, and re-locks it;
 *  - mutexUnlock refuses (and this test flags) an unlock by a non-owner.
 *
 * Scenario: the thread that held sema_lock died while the waiter slept, so the
 * waiter's re-lock meets the dead tag (E401). Before T4065 the wait was still
 * recorded as "acquired" and sema_lock_release() unlocked the dead thread's
 * lock. The test requires that (a) the re-lock is completed so the caller
 * really owns the lock, (b) lift_mutex_unlock_if_owned refuses a foreign lock,
 * and (c) the failure event names the dead owner (wait-graph tid when the host
 * wait graph is built, watch slot + KThread handle on Switch). */
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include "lift_sync.h"
#include "lift_sema_lock_release.h"

/* Provided by runtime/switch/source/lift_mutex_failure.c. */
extern Result __wrap_svcArbitrateLock(Handle,u32*,Handle);
extern void lift_mutex_watch_acquire(const void*,int,uint32_t);
extern void lift_mutex_watch_release(const void*,uint32_t);

/* LIFT_SYNC_CHECKS externs. */
_Thread_local unsigned lift_sync_depth;
_Thread_local const LiftMutex *lift_sync_stack[16];
uint64_t lift_service_tid(void){return 1;}
void lift_service_owner_enter(LiftServiceOwner *o,const char *n){(void)o;(void)n;}
void lift_service_owner_leave(LiftServiceOwner *o,const char *n){(void)o;(void)n;}
unsigned lift_service_owner_pause(LiftServiceOwner *o){(void)o;return 0;}
void lift_service_owner_restore(LiftServiceOwner *o,unsigned d){(void)o;(void)d;}

#define TAG_MASK 0x3FFFFFFFu
#define CONTENTION 0x40000000u
#define INVALID_HANDLE_RES 0xE401u
#define DEAD_TAG 0x004A81C2u

static u32 self_tag=0x00C0FFEEu;
static u32 live_owner;   /* KThread handles the kernel still accepts; 0 = none */
static Result forced_error;
static int foreign_unlock,lock_aborts,cond_releases;
static int cond_relock_skipped; /* model: the internal re-lock failed and returned */

/* ---- faithful kernel model ---- */
Result __real_svcArbitrateLock(Handle wait_tag,u32 *word,Handle self){
 if(forced_error)return forced_error;
 if(wait_tag==0 || wait_tag!=live_owner)return INVALID_HANDLE_RES;
 if((__atomic_load_n(word,__ATOMIC_ACQUIRE)&TAG_MASK)==wait_tag){
  __atomic_store_n(word,self|(__atomic_load_n(word,__ATOMIC_RELAXED)&CONTENTION),__ATOMIC_RELEASE);
  return 0;
 }
 return INVALID_HANDLE_RES;
}
void mutexInit(Mutex *m){m->word=0;}
bool mutexIsLockedByCurrentThread(const Mutex *m){
 return (__atomic_load_n(&m->word,__ATOMIC_ACQUIRE)&TAG_MASK)==self_tag;
}
void mutexUnlock(Mutex *m){
 u32 w=__atomic_load_n(&m->word,__ATOMIC_ACQUIRE);
 if((w&TAG_MASK)!=self_tag){foreign_unlock++;return;} /* kernel rejects; never corrupt */
 __atomic_store_n(&m->word,0u,__ATOMIC_RELEASE);
}
void mutexLock(Mutex *m){
 for(int round=0;round<8;round++){
  u32 w=__atomic_load_n(&m->word,__ATOMIC_ACQUIRE);
  u32 tag=w&TAG_MASK;
  if(tag==self_tag)return;
  if(tag==0){
   u32 expected=0;
   if(__atomic_compare_exchange_n(&m->word,&expected,self_tag,0,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE))return;
   continue;
  }
  Result rc=__wrap_svcArbitrateLock(tag,&m->word,self_tag);
  if(rc==0)return; /* recovered (dead tag) or acquired through the SVC */
  lock_aborts++;
  return;
 }
 lock_aborts++;
}
bool mutexTryLock(Mutex *m){
 u32 expected=0;
 if((__atomic_load_n(&m->word,__ATOMIC_ACQUIRE)&TAG_MASK)==self_tag)return true;
 return __atomic_compare_exchange_n(&m->word,&expected,self_tag,0,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE);
}
void condvarInit(CondVar *c){c->cond=1;}
Result condvarWaitTimeout(CondVar *c,Mutex *m,uint64_t timeout){
 (void)c;(void)timeout;
 u32 w=__atomic_load_n(&m->word,__ATOMIC_ACQUIRE);
 if((w&TAG_MASK)!=self_tag){foreign_unlock++;return 0;} /* wait requires ownership */
 cond_releases++;
 __atomic_store_n(&m->word,0u,__ATOMIC_RELEASE);
 /* Wake with the dead owner's tag still in the word (the holder exited). */
 __atomic_store_n(&m->word,DEAD_TAG,__ATOMIC_RELEASE);
 if(!cond_relock_skipped)mutexLock(m); /* libnx re-locks inside the wait */
 return 0;
}
void condvarWakeOne(CondVar *c){(void)c;}
void condvarWakeAll(CondVar *c){(void)c;}

/* ---- terminal sink and wait-graph owner ---- */
static uint64_t wg_owner_tid=0x5151;
uint64_t lift_wg_owner(const void *m){(void)m;return wg_owner_tid;}
static char last_event[64];
static uint64_t ev_a,ev_b,ev_c,ev_d;
static uint64_t wg_a,wg_b,wg_c,wg_d;
static uint64_t fr_a,fr_b,fr_c,fr_d;
static int wg_owner_events,failure_events,foreign_events;
void lift_terminal_values(const char *event,uint64_t a,uint64_t b,uint64_t c,uint64_t d){
 snprintf(last_event,sizeof(last_event),"%s",event);
 ev_a=a;ev_b=b;ev_c=c;ev_d=d;
 if(!strcmp(event,"mutex_wg_owner")){wg_owner_events++;wg_a=a;wg_b=b;wg_c=c;wg_d=d;}
 if(!strcmp(event,"mutex_failure"))failure_events++;
 if(!strcmp(event,"sema_lock_foreign_release")){foreign_events++;fr_a=a;fr_b=b;fr_c=c;fr_d=d;}
}

static int fails;
#define CHECK(cond) do{if(!(cond)){printf("FAIL %s:%d %s\n",__FILE__,__LINE__,#cond);fails++;}}while(0)

static void reset(void){foreign_unlock=lock_aborts=cond_releases=0;wg_owner_events=failure_events=foreign_events=0;forced_error=0;}

int main(void){
 LiftCond cond;condvarInit(&cond.native);

 /* 1: the wait's own re-lock recovers the dead tag; the production release
  * (lift_sema_lock_release, exactly what sema_lock_release calls) unlocks. */
 {LiftMutex m=LIFT_MUTEX_INITIALIZER(LIFT_LOCK_SERVICE);reset();cond_relock_skipped=0;
  lift_mutex_lock(&m);
  CHECK(lift_sync_depth==1);
  int rc=lift_cond_wait_ns(&cond,&m,0);
  CHECK(rc==0);
  CHECK(mutexIsLockedByCurrentThread(&m.native));
  CHECK(lift_sync_depth==1);
  lift_sema_lock_release(&m,self_tag,1);
  CHECK(lift_sync_depth==0);
  CHECK(m.native.word==0);
  CHECK(foreign_events==0);
  CHECK(foreign_unlock==0 && lock_aborts==0 && cond_releases==1);}

 /* 2: the internal re-lock returns without the lock (E401 path). The caller
  * must finish the acquisition before bookkeeping and must not unlock early. */
 {LiftMutex m=LIFT_MUTEX_INITIALIZER(LIFT_LOCK_SERVICE);reset();cond_relock_skipped=1;
  lift_mutex_lock(&m);
  int rc=lift_cond_wait_ns(&cond,&m,0);
  CHECK(rc==0);
  CHECK(mutexIsLockedByCurrentThread(&m.native)); /* T4065 completion path */
  CHECK(lift_sync_depth==1);
  lift_sema_lock_release(&m,self_tag,2);
  CHECK(lift_sync_depth==0);
  CHECK(m.native.word==0);
  CHECK(foreign_events==0);
  CHECK(foreign_unlock==0 && lock_aborts==0);}

 /* 3: production release while the word names another (dead) thread: refused,
  * reported to the terminal sink, lock untouched, and the dead tag stays
  * recoverable by the normal svcArbitrateLock path. */
 {LiftMutex m=LIFT_MUTEX_INITIALIZER(LIFT_LOCK_SERVICE);reset();
  __atomic_store_n(&m.native.word,DEAD_TAG,__ATOMIC_RELEASE);
  lift_sema_lock_release(&m,self_tag,3);
  CHECK(lift_sync_depth==0);
  CHECK(m.native.word==DEAD_TAG);        /* no unlock of a foreign lock */
  CHECK(foreign_unlock==0);
  CHECK(foreign_events==1);
  CHECK(!strcmp(last_event,"sema_lock_foreign_release"));
  CHECK(fr_a==1);                        /* refusal count */
  CHECK(fr_b==(uint64_t)(uintptr_t)&m);  /* mutex address */
  CHECK(fr_c==self_tag);                 /* current KThread tag */
  CHECK(fr_d==3);                        /* guest slot */
  Result rc=__wrap_svcArbitrateLock(DEAD_TAG,&m.native.word,self_tag);
  CHECK(rc==0);
  CHECK((m.native.word&TAG_MASK)==self_tag); /* dead tag recovered */
  mutexUnlock(&m.native);}

 /* 4: a hard failure is retained and names the owner: wait-graph tid plus the
  * watch slot/KThread handle that last held the mutex. */
 {u32 word=DEAD_TAG;reset();
  lift_mutex_watch_acquire(&word,4,DEAD_TAG);
  forced_error=0x1234; /* not E401: no user-space recovery, failure retained */
  Result rc=__wrap_svcArbitrateLock(DEAD_TAG,&word,self_tag);
  CHECK(rc==0x1234);
  CHECK(failure_events==1);
  CHECK(wg_owner_events==1);
  CHECK(wg_a==wg_owner_tid);      /* native tid from lift_wg_owner */
  CHECK(wg_b==4);                 /* watch slot */
  CHECK(wg_c==DEAD_TAG);          /* last KThread tag seen holding it */
  CHECK(wg_d==(uintptr_t)&word);
  lift_mutex_watch_release(&word,DEAD_TAG);}

 printf(fails?"SEMA_WAIT_GUARD FAIL\n":"SEMA_WAIT_GUARD PASS\n");
 return fails!=0;
}
