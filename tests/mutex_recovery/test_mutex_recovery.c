/* Host test for the T4051 svcArbitrateLock recovery:
 * a stale owner tag (closed KThread handle) must be replaced in user space by the
 * requester tag and reported, and the terminal event must name the slot/handle
 * that left the lock held. The kernel model does NOT acquire on wait_tag 0, so a
 * retry through the SVC is not a valid recovery. */
#include <stdio.h>
#include <string.h>
#include "switch_stub.h"

#define INVALID_HANDLE 0xE401u
#define CONTENTION 0x40000000u
#define SELF_TAG 0x00C0FFEEu
#define STALE_TAG 0x004A81C2u

extern Result __wrap_svcArbitrateLock(Handle,u32*,Handle);
extern void lift_mutex_watch_acquire(const void*,int,uint32_t);
extern void lift_mutex_watch_release(const void*,uint32_t);

static Handle live_tag;
static Result forced_error;
static int real_calls,recovered_events,failure_events;
static char last_event[64];
static uint64_t last_a,last_b,last_c,last_d;

/* Kernel model: wait_tag must be the live owner. Tag 0 never acquires, even on an
 * unlocked word (that is why the old clear-then-retry-SVC recovery could not work). */
Result __real_svcArbitrateLock(Handle wait_tag,u32 *word,Handle self){
 real_calls++;
 if(forced_error)return forced_error;
 if(wait_tag==0 || wait_tag!=live_tag)return INVALID_HANDLE;
 if(*word==wait_tag){*word=self;return 0;}
 return INVALID_HANDLE;
}
void lift_terminal_values(const char *event,uint64_t a,uint64_t b,uint64_t c,uint64_t d){
 snprintf(last_event,sizeof(last_event),"%s",event);
 last_a=a;last_b=b;last_c=c;last_d=d;
 if(!strcmp(event,"mutex_recovered"))recovered_events++;
 if(!strcmp(event,"mutex_failure"))failure_events++;
}
static int fails;
#define CHECK(cond) do{if(!(cond)){printf("FAIL %s:%d %s\n",__FILE__,__LINE__,#cond);fails++;}}while(0)

int main(void){
 live_tag=0x11;
 /* 0: the kernel does not take a mutex for wait_tag 0; the old recovery path failed here. */
 u32 zero=0;real_calls=0;
 Result rc=__real_svcArbitrateLock(0,&zero,SELF_TAG);
 CHECK(rc==INVALID_HANDLE);
 CHECK(zero==0);
 CHECK(real_calls==1);

 /* 1: stale owner is replaced in user space by requester|contention and reported. */
 u32 word=STALE_TAG;real_calls=0;recovered_events=0;
 lift_mutex_watch_acquire(&word,7,STALE_TAG);
 rc=__wrap_svcArbitrateLock(STALE_TAG,&word,SELF_TAG);
 CHECK(rc==0);
 CHECK(word==SELF_TAG);
 CHECK(real_calls==1);
 CHECK(recovered_events==1);
 CHECK(!strcmp(last_event,"mutex_recovered"));
 CHECK(last_a==7 && last_b==STALE_TAG && last_c==SELF_TAG && last_d==(uintptr_t)&word);

 /* 2: libnx contention flag survives, so unlock can still hand off to waiters. */
 word=STALE_TAG|CONTENTION;real_calls=0;
 rc=__wrap_svcArbitrateLock(STALE_TAG,&word,SELF_TAG);
 CHECK(rc==0);
 CHECK(word==(SELF_TAG|CONTENTION));
 CHECK(real_calls==1);

 /* 3: two contenders on the same dead tag: the CAS winner recovers, the loser
  * re-reads the published tag and acquires through the SVC without a failure. */
 live_tag=0x22;
 word=STALE_TAG;real_calls=0;recovered_events=0;
 rc=__wrap_svcArbitrateLock(STALE_TAG,&word,0x22);
 CHECK(rc==0);
 CHECK(word==0x22);
 CHECK(recovered_events==1);
 CHECK(real_calls==1);
 real_calls=0;
 rc=__wrap_svcArbitrateLock(STALE_TAG,&word,0x33);
 CHECK(rc==0);
 CHECK(word==0x33);
 CHECK(recovered_events==1);
 CHECK(real_calls==2);

 /* 4: a live owner is untouched (normal fast-fail path of the model). */
 live_tag=0x11;
 word=live_tag;real_calls=0;recovered_events=0;
 rc=__wrap_svcArbitrateLock(live_tag,&word,SELF_TAG);
 CHECK(rc==0);
 CHECK(word==SELF_TAG);
 CHECK(real_calls==1);
 CHECK(recovered_events==0);

 /* 5: other errors are not swallowed; the original retention path still runs. */
 word=STALE_TAG;real_calls=0;failure_events=0;forced_error=0x1234;
 rc=__wrap_svcArbitrateLock(STALE_TAG,&word,SELF_TAG);
 CHECK(rc==0x1234);
 CHECK(word==STALE_TAG);
 CHECK(failure_events==1);
 forced_error=0;

 /* 6: a released holder is not blamed for a later recovery. */
 word=STALE_TAG;recovered_events=0;
 lift_mutex_watch_acquire(&word,3,STALE_TAG);
 lift_mutex_watch_release(&word,STALE_TAG);
 rc=__wrap_svcArbitrateLock(STALE_TAG,&word,SELF_TAG);
 CHECK(rc==0 && word==SELF_TAG);
 CHECK(recovered_events==1);
 CHECK(last_a==UINT32_MAX);

 printf(fails?"MUTEX_RECOVERY FAIL\n":"MUTEX_RECOVERY PASS\n");
 return fails!=0;
}
