#define _GNU_SOURCE
#include "lift_real_stop.h"
#if defined(LIFT_SAFE_DISPATCH) && LIFT_SAFE_DISPATCH
#include <stdatomic.h>
#include <errno.h>
#ifdef __SWITCH__
#include <switch.h>
#else
#include <pthread.h>
#endif
enum {EMPTY,RESERVED,LIVE,EXITED,CLOSED,ERROR};
static struct {uint64_t generation;unsigned phase,busy;int error;LiftRealOps ops;} slots[LRS_COUNT];
static atomic_flag guard=ATOMIC_FLAG_INIT;static int stopped;
static void lock(void){while(atomic_flag_test_and_set_explicit(&guard,memory_order_acquire)){} }
static void unlock(void){atomic_flag_clear_explicit(&guard,memory_order_release);}
int lift_real_reserve(unsigned i,uint64_t g){if(i>=LRS_COUNT||!g)return 0;lock();int ok=!stopped&&!slots[i].busy&&(slots[i].phase==EMPTY||slots[i].phase==CLOSED)&&g>slots[i].generation;if(ok){slots[i].generation=g;slots[i].phase=RESERVED;slots[i].error=0;}unlock();return ok;}
int lift_real_publish(unsigned i,uint64_t g,LiftRealOps ops){if(i>=LRS_COUNT||!ops.stop||!ops.wait||!ops.close)return 0;lock();int ok=slots[i].generation==g&&slots[i].phase==RESERVED;if(ok){slots[i].ops=ops;slots[i].phase=LIVE;slots[i].busy=1;}int stop=stopped;unlock();if(ok){if(stop)ops.stop(ops.cookie);lock();slots[i].busy=0;unlock();}return ok;}
int lift_real_cancel(unsigned i,uint64_t g){if(i>=LRS_COUNT)return 0;lock();int ok=slots[i].generation==g&&slots[i].phase==RESERVED;if(ok)slots[i].phase=CLOSED;unlock();return ok;}
void lift_real_fail(unsigned i,uint64_t g,int error){if(i>=LRS_COUNT)return;lock();if(slots[i].generation==g && !slots[i].busy && slots[i].phase!=EMPTY && slots[i].phase!=CLOSED){slots[i].phase=ERROR;slots[i].error=error<0?error:-EIO;}unlock();}
int lift_real_stopping(void){lock();int value=stopped;unlock();return value;}
void lift_real_stop_all(void){lock();stopped=1;unlock();for(unsigned i=0;i<LRS_COUNT;i++){lock();int call=slots[i].phase==LIVE&&!slots[i].busy;LiftRealOps ops=slots[i].ops;if(call)slots[i].busy=1;unlock();if(call){ops.stop(ops.cookie);lock();slots[i].busy=0;unlock();}}}
int lift_real_poll(unsigned i,uint64_t g,uint64_t ns){if(i>=LRS_COUNT)return -EINVAL;lock();if(slots[i].generation!=g){unlock();return -ESTALE;}unsigned phase=slots[i].phase;int error=slots[i].error;if(phase!=LIVE||slots[i].busy){unlock();return phase==ERROR?error:(phase==EXITED||phase==CLOSED?1:0);}slots[i].busy=1;LiftRealOps ops=slots[i].ops;unlock();/* Caller cannot request an unlimited wait. */int rc=ops.wait(ops.cookie,ns>1000000?1000000:ns);lock();slots[i].busy=0;if(rc>0)slots[i].phase=EXITED;else if(rc<0){slots[i].phase=ERROR;slots[i].error=rc;}unlock();return rc;}
int lift_real_close(unsigned i,uint64_t g){if(i>=LRS_COUNT)return -EINVAL;lock();if(slots[i].generation!=g){unlock();return -ESTALE;}if(slots[i].phase!=EXITED||slots[i].busy){unlock();return 0;}slots[i].busy=1;LiftRealOps ops=slots[i].ops;unlock();int rc=ops.close(ops.cookie);lock();slots[i].busy=0;if(rc>0)slots[i].phase=CLOSED;else{slots[i].phase=ERROR;slots[i].error=rc<0?rc:-EIO;}unlock();return rc;}
int lift_real_poll_all(void){int result=1;for(unsigned i=0;i<LRS_COUNT;i++){lock();uint64_t g=slots[i].generation;unsigned phase=slots[i].phase;unlock();if(phase==EMPTY||phase==CLOSED)continue;int rc=lift_real_poll(i,g,0);if(rc<0)return rc;if(!rc)result=0;}return result;}
int lift_real_all_exited(void){lock();int ok=stopped;for(unsigned i=0;i<LRS_COUNT;i++)if(slots[i].busy||(slots[i].phase!=EMPTY&&slots[i].phase!=EXITED&&slots[i].phase!=CLOSED))ok=0;unlock();return ok;}
int lift_real_os_wait(void *p,uint64_t ns){
#ifdef __SWITCH__
 Thread *t=p;s32 index;Result rc=svcWaitSynchronization(&index,&t->handle,1,(s64)ns);return !rc?1:rc==KERNELRESULT(TimedOut)?0:-(int)rc;
#else
 (void)ns;int rc=pthread_tryjoin_np(*(pthread_t *)p,0);return !rc?1:rc==EBUSY?0:-rc;
#endif
}
int lift_real_os_close(void *p){
#ifdef __SWITCH__
 Result rc=threadClose((Thread *)p);return rc?-(int)rc:1;
#else
 (void)p;return 1; /* tryjoin already reaped the host thread; resources stay separate. */
#endif
}
#endif
