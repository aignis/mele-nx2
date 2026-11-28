#include "capability.h"
#include <string.h>
static bool progress(const TcOps *o, uint64_t from, unsigned ticks, uint64_t *out) {
 for (unsigned i=0; i<ticks; ++i) {
  o->wait_tick(o->user);
  *out=o->heartbeat(o->user);
  if (*out!=from) return true;
 }
 return false;
}
void tc_protocol(const TcOps *o, TcReport *r, unsigned ticks) {
 r->profiler_eligible=false;
 r->before=o->heartbeat(o->user);
 if (!progress(o,r->before,ticks,&r->after)) { r->status=TC_NO_HEARTBEAT; return; }
 r->pause_attempted=true;
 r->pause_rc=o->pause(o->user);
 if (r->pause_rc) { r->status=TC_PAUSE_FAILED; return; }
 r->read_attempted=true;
 r->read_rc=o->read_context(o->user);
 /* Unconditional after successful pause, including read failure. */
 r->before=o->heartbeat(o->user);
 r->resume_attempted=true;
 r->resume_rc=o->resume(o->user);
 if (r->resume_rc) { r->status=TC_RESUME_FAILED; return; }
 /* Check liveness even when the context read failed. */
 if (!progress(o,r->before,ticks,&r->after)) { r->status=TC_HEARTBEAT_STOPPED; return; }
 if (r->read_rc) { r->status=TC_READ_FAILED; return; }
 r->status=TC_PASS;
 r->profiler_eligible=true;
}
#ifdef __SWITCH__
#include <switch.h>
#include <stdatomic.h>
_Static_assert(ATOMIC_LLONG_LOCK_FREE == 2, "heartbeat must not take locks");
_Static_assert(ATOMIC_BOOL_LOCK_FREE == 2, "stop must not take locks");
typedef struct {
 Thread thread;
 ThreadContext context;
 atomic_ullong heartbeat;
 atomic_bool stop;
 bool retained;
} Helper;
static Helper helper; /* static lifetime if a paused helper cannot be recovered */
static void entry(void *arg) {
 Helper *h=arg;
 while (!atomic_load_explicit(&h->stop,memory_order_relaxed)) {
  atomic_fetch_add_explicit(&h->heartbeat,1,memory_order_relaxed);
  svcSleepThread(1000000);
 }
}
static uint64_t heartbeat(void *u) {
 return atomic_load_explicit(&((Helper *)u)->heartbeat,memory_order_relaxed);
}
static void tick(void *u) { (void)u; svcSleepThread(1000000); }
static uint32_t pause_helper(void *u) {
 return svcSetThreadActivity(((Helper *)u)->thread.handle,ThreadActivity_Paused);
}
static uint32_t read_helper(void *u) {
 Helper *h=u;
 return svcGetThreadContext3(&h->context,h->thread.handle);
}
static uint32_t resume_helper(void *u) {
 return svcSetThreadActivity(((Helper *)u)->thread.handle,ThreadActivity_Runnable);
}
TcReport tc_switch_probe(void) {
 TcReport r={0};
 r.hint_pause=envIsSyscallHinted(0x32);
 r.hint_context=envIsSyscallHinted(0x33);
 if (helper.retained) { r.status=TC_BUSY; return r; }
 memset(&helper,0,sizeof(helper));
 atomic_init(&helper.heartbeat,0);
 atomic_init(&helper.stop,false);
 r.create_rc=threadCreate(&helper.thread,entry,&helper,NULL,0x4000,0x2c,-2);
 if (R_FAILED(r.create_rc)) { r.status=TC_CREATE_FAILED; return r; }
 helper.retained=true;
 r.start_rc=threadStart(&helper.thread);
 if (R_FAILED(r.start_rc)) {
  r.status=TC_START_FAILED;
  r.cleanup_attempted=true;
  r.cleanup_rc=threadClose(&helper.thread);
  if (R_SUCCEEDED(r.cleanup_rc)) helper.retained=false;
  return r;
 }
 TcOps ops={&helper,heartbeat,tick,pause_helper,read_helper,resume_helper};
 tc_protocol(&ops,&r,250);
 /* No join/free on failed resume: target may still be paused. */
 if (r.status==TC_RESUME_FAILED) return r;
 atomic_store_explicit(&helper.stop,true,memory_order_relaxed);
 r.cleanup_attempted=true;
 s32 index=0;
 r.cleanup_rc=svcWaitSynchronization(&index,&helper.thread.handle,1,250000000);
 if (R_SUCCEEDED(r.cleanup_rc)) r.cleanup_rc=threadClose(&helper.thread);
 if (R_FAILED(r.cleanup_rc)) {
  r.profiler_eligible=false;
  r.status=TC_CLEANUP_FAILED;
 } else helper.retained=false;
 return r;
}
#endif
