/* SPDX-License-Identifier: MIT */
#include "lift_generation_pause.h"
#include "lift_sync.h"
#include <string.h>
#include <time.h>
/* Separate from every service lock. The hot safe-point path only reads request. */
static LiftMutex guard=LIFT_NAMED_MUTEX_INITIALIZER(LIFT_LOCK_SERVICE,"generation_pause");
static LiftCond changed;static int ready;
typedef struct {uint64_t handle,owner,ack;unsigned active;const char *label;} Writer;
static Writer writers[LIFT_PAUSE_WRITERS];
static uint64_t serial,generation,requested,ack_time,request_time;
static uint64_t entries,acks,blocked,copies,holds;
static _Thread_local uint64_t copy_generation;
static uint64_t now_ns(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return (uint64_t)t.tv_sec*1000000000ULL+t.tv_nsec;}
static void lock(void){lift_sync_assert_unlocked();lift_mutex_lock(&guard);lift_cond_ensure(&changed,&ready);}
static void wake(void){lift_cond_broadcast(&changed);}
static Writer*get(uint64_t handle){unsigned i=(unsigned)(handle&255u);if(!handle||!i||i>LIFT_PAUSE_WRITERS||writers[i-1].handle!=handle)abort();return &writers[i-1];}
static int complete(void){for(unsigned i=0;i<LIFT_PAUSE_WRITERS;i++)if(writers[i].handle&&(writers[i].active||writers[i].ack!=requested))return 0;return 1;}
static void acknowledge(Writer*w){if(requested&&!w->active&&w->ack!=requested){w->ack=requested;++acks;wake();}}
static void report(LiftPauseReport*out){
 if(!out){return;}
 memset(out,0,sizeof *out);out->generation=requested;out->request_ns=request_time;out->ack_ns=ack_time;
 out->entered=entries;out->acknowledgements=acks;out->blocked_entries=blocked;
 for(unsigned i=0;i<LIFT_PAUSE_WRITERS;i++){Writer*w=&writers[i];if(!w->handle)continue;++out->registered;if(w->active)++out->active;
  if(requested&&(w->active||w->ack!=requested)&&!out->first_handle){out->first_handle=w->handle;out->first_owner=w->owner;const char*n=__atomic_load_n(&w->label,__ATOMIC_ACQUIRE);if(n){size_t k=0;while(k+1<sizeof out->first_label&&n[k]){out->first_label[k]=n[k];k++;}}}}
 out->all_acked=requested&&complete();uint64_t now=now_ns();out->wait_ns=requested?(ack_time?ack_time:now)-request_time:0;out->pause_ns=requested?now-request_time:0;
}
uint64_t lift_pause_writer_register(uint64_t owner,const char*label){
 lock();for(unsigned i=0;i<LIFT_PAUSE_WRITERS;i++)if(!writers[i].handle){Writer*w=&writers[i];memset(w,0,sizeof*w);if(serial>=(UINT64_MAX>>8))abort();w->handle=(++serial<<8)|(i+1);w->owner=owner;__atomic_store_n(&w->label,label,__ATOMIC_RELEASE);acknowledge(w);uint64_t h=w->handle;wake();lift_mutex_unlock(&guard);return h;}
 lift_mutex_unlock(&guard);abort();
}
void lift_pause_writer_unregister(uint64_t h){lock();Writer*w=get(h);if(w->active)abort();memset(w,0,sizeof*w);wake();lift_mutex_unlock(&guard);}
int lift_pause_writer_try_enter(uint64_t h){
 lock();Writer*w=get(h);if(w->active)abort();
 if(requested){acknowledge(w);++blocked;lift_mutex_unlock(&guard);return 0;}
 w->active=1;++entries;lift_mutex_unlock(&guard);return 1;
}
void lift_pause_writer_enter(uint64_t h){lock();Writer*w=get(h);if(w->active)abort();int counted=0;
 while(requested){acknowledge(w);if(!counted){++blocked;counted=1;}if(lift_cond_wait_ns(&changed,&guard,UINT64_MAX))abort();}
 w->active=1;++entries;lift_mutex_unlock(&guard);
}
void lift_pause_writer_leave(uint64_t h){lock();Writer*w=get(h);if(!w->active)abort();w->active=0;acknowledge(w);wake();lift_mutex_unlock(&guard);}
void lift_pause_writer_poll(uint64_t h){
 if(!__atomic_load_n(&requested,__ATOMIC_ACQUIRE))return;
 lock();Writer*w=get(h);if(!w->active)abort();if(requested){w->active=0;acknowledge(w);while(requested)if(lift_cond_wait_ns(&changed,&guard,UINT64_MAX))abort();w->active=1;++entries;}lift_mutex_unlock(&guard);
}
void lift_pause_writer_label(uint64_t h,const char*label){unsigned i=(unsigned)(h&255u);if(!i||i>LIFT_PAUSE_WRITERS)abort();Writer*w=&writers[i-1];if(__atomic_load_n(&w->handle,__ATOMIC_ACQUIRE)!=h)abort();__atomic_store_n(&w->label,label,__ATOMIC_RELEASE);}
uint64_t lift_pause_request(void){lock();if(requested){lift_mutex_unlock(&guard);return 0;}uint64_t g=++generation;if(!g)abort();request_time=now_ns();ack_time=0;__atomic_store_n(&requested,g,__ATOMIC_RELEASE);for(unsigned i=0;i<LIFT_PAUSE_WRITERS;i++)if(writers[i].handle)acknowledge(&writers[i]);wake();lift_mutex_unlock(&guard);return g;}
int lift_pause_wait(uint64_t g,uint64_t timeout,LiftPauseReport*out){lock();if(!g||requested!=g){lift_mutex_unlock(&guard);return EINVAL;}uint64_t start=now_ns(),until=timeout>UINT64_MAX-start?UINT64_MAX:start+timeout;
 while(!complete()){uint64_t now=now_ns();if(now>=until){report(out);lift_mutex_unlock(&guard);return ETIMEDOUT;}int rc=lift_cond_wait_ns(&changed,&guard,until==UINT64_MAX?UINT64_MAX:until-now);if(requested!=g){lift_mutex_unlock(&guard);return ECANCELED;}if(rc&&rc!=ETIMEDOUT)abort();}
 if(!ack_time){ack_time=now_ns();}
 report(out);lift_mutex_unlock(&guard);return 0;
}
/* All callbacks must acquire a hold while recording, before the job returns.
 * No new GPU work for this context may be recorded until this wait completes. */
int lift_pause_wait_retired(uint64_t g,uint64_t timeout,LiftPauseReport*out){
 lock();if(!g||requested!=g){lift_mutex_unlock(&guard);return EINVAL;}
 if(!complete()){report(out);lift_mutex_unlock(&guard);return EBUSY;}
 uint64_t start=now_ns(),until=timeout>UINT64_MAX-start?UINT64_MAX:start+timeout;
 while(copies||holds){uint64_t now=now_ns();if(now>=until){report(out);lift_mutex_unlock(&guard);return ETIMEDOUT;}
  int rc=lift_cond_wait_ns(&changed,&guard,until==UINT64_MAX?UINT64_MAX:until-now);
  if(requested!=g){lift_mutex_unlock(&guard);return ECANCELED;}if(rc&&rc!=ETIMEDOUT)abort();}
 report(out);lift_mutex_unlock(&guard);return 0;
}
static int finish(uint64_t g,int cancel,LiftPauseReport*out){lock();if(!g||requested!=g){lift_mutex_unlock(&guard);return EINVAL;}if(copies||holds||(!cancel&&!complete())){report(out);lift_mutex_unlock(&guard);return EBUSY;}if(!ack_time&&!cancel)ack_time=now_ns();report(out);if(out){out->resume_ns=now_ns();out->pause_ns=out->resume_ns-request_time;out->cancelled=cancel;}__atomic_store_n(&requested,0,__ATOMIC_RELEASE);wake();lift_mutex_unlock(&guard);return 0;}
int lift_pause_resume(uint64_t g,LiftPauseReport*out){return finish(g,0,out);}
int lift_pause_cancel(uint64_t g,LiftPauseReport*out){return finish(g,1,out);}
void lift_pause_snapshot(LiftPauseReport*out){lock();report(out);lift_mutex_unlock(&guard);}
int lift_pause_copy_hold(uint64_t g){lock();int ok=g&&requested==g&&complete();if(ok)++holds;lift_mutex_unlock(&guard);return ok;}
void lift_pause_copy_drop(uint64_t g){lock();if(!g||requested!=g||!holds)abort();--holds;wake();lift_mutex_unlock(&guard);}
int lift_pause_copy_begin(uint64_t g){lock();int ok=g&&requested==g&&complete()&&!copy_generation;if(ok){copy_generation=g;++copies;}lift_mutex_unlock(&guard);return ok;}
void lift_pause_copy_end(uint64_t g){lock();if(!g||copy_generation!=g||requested!=g||!copies)abort();copy_generation=0;--copies;wake();lift_mutex_unlock(&guard);}
int lift_pause_copy_allowed(void){lock();int ok=copy_generation&&requested==copy_generation&&complete();lift_mutex_unlock(&guard);return ok;}
#ifdef LIFT_GENERATION_PAUSE
/* Owner is an OS execution context. Cooperative fibres share the same owner;
 * only caller-certified safe points can park it while HLE frames are suspended. */
static _Thread_local uint64_t owner_handle;
static _Thread_local unsigned depth,root,idle;
static _Thread_local const char*current_label;
static void attach(uint64_t id,const char*n){if(!owner_handle)owner_handle=lift_pause_writer_register(id,n);}
void lift_pause_guest_begin(uint64_t id){lift_sync_assert_unlocked();if(root||depth)abort();attach(id,"guest");lift_pause_writer_enter(owner_handle);depth=root=1;current_label="guest";}
void lift_pause_guest_end(void){lift_sync_assert_unlocked();if(!owner_handle)return;if(idle)abort();lift_pause_writer_leave(owner_handle);lift_pause_writer_unregister(owner_handle);owner_handle=0;depth=root=0;current_label=0;}
LiftPauseFrame lift_pause_hle_begin(const char*n){LiftPauseFrame f={current_label};if(idle)abort();
 if(!depth){attach(UINT64_MAX,n);lift_pause_writer_enter(owner_handle);}else if(root&&depth==1)lift_pause_writer_poll(owner_handle);
 ++depth;current_label=n;lift_pause_writer_label(owner_handle,n);return f;
}
void lift_pause_hle_end(LiftPauseFrame f){if(!depth||idle)abort();current_label=f.previous;lift_pause_writer_label(owner_handle,current_label?current_label:"hle-exit");if(!--depth){lift_pause_writer_leave(owner_handle);if(!root){lift_pause_writer_unregister(owner_handle);owner_handle=0;}}else if(root&&depth==1)lift_pause_writer_poll(owner_handle);}
void lift_pause_runtime_poll(void){
 /* A nested HLE (including a guest callback or cooperative fibre suspended in
  * one) may still publish bytes when it returns. Only the outer guest interval
  * is certified by generic dispatch/yield points. HLE waits need explicit idle. */
 if(owner_handle&&!idle&&root&&depth==1)lift_pause_writer_poll(owner_handle);
}
unsigned lift_pause_idle_begin(const char*why){lift_sync_assert_unlocked();if(!owner_handle)return 0;if(idle)abort();lift_pause_writer_label(owner_handle,why);lift_pause_writer_leave(owner_handle);idle=1;return 1;}
void lift_pause_idle_end(unsigned active){lift_sync_assert_unlocked();if(!active)return;if(!idle)abort();lift_pause_writer_enter(owner_handle);idle=0;lift_pause_writer_label(owner_handle,current_label);}
#endif
