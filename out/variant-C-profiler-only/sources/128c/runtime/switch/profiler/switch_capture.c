/* Separate OS tasks: no filesystem calls in guest hooks or the 100 Hz sampler. */
#include "capture.h"
#include "guest_context.h"
#include <switch.h>
#include <stdatomic.h>
#include <stdio.h>
#include "driver_profile.h"
extern void lift_session_boot_trace(const char*,int64_t,int,const char*);
extern _Thread_local LiftGuestContext *lift_host_active_context_v2;
#ifndef PF_BUILD_ENABLE
#define PF_BUILD_ENABLE 0
#endif
#ifndef PF_DELAY_SECONDS
#define PF_DELAY_SECONDS 30
#endif
#ifndef PF_DURATION_SECONDS
#define PF_DURATION_SECONDS 30
#endif
extern int lift_pf_open(void);
extern int lift_pf_write(const void*,size_t,void*);
extern void lift_pf_close(int);
static PfCapture capture;
static PdCapture driver_capture;
static PcMeta initial;
static Thread sample_thread,write_thread;
static atomic_uint ready,reason,sample_done;
static int sample_created,write_created;
static atomic_uint mark_state,visible,rejected;
static uint64_t mark_ns;
static unsigned mark_id;
static uintptr_t first_fatal_caller,first_fatal_owner;
static uint64_t first_fatal_ns;
static atomic_uint fatal_published;
static atomic_uint mark_attempted,visible_reason;
const char *pf_switch_reason(void){
 switch(atomic_load(&visible_reason)?atomic_load(&visible_reason):atomic_load(&reason)){case PC_FATAL:return "FATAL";case PC_START:return "START";case PC_STOP:return "STOP";case PC_IO:return "IO";case PC_LIMIT:return "LIMIT";default:return "NONE";}
}
const char *pf_switch_mark_result(void){unsigned s=atomic_load(&mark_state);return s==3?"ACCEPT":s==2?"PENDING":atomic_load(&mark_attempted)?"REJECT":"WAIT";}
int pf_switch_mark(unsigned id,uint64_t ns){
 unsigned zero=0;
 if(atomic_exchange(&mark_attempted,1)){atomic_fetch_add(&rejected,1);return -1;}
 if(!PF_BUILD_ENABLE || !atomic_load_explicit(&ready,memory_order_acquire) || !ns || !atomic_compare_exchange_strong(&mark_state,&zero,1)){atomic_fetch_add(&rejected,1);return -1;}
 mark_ns=ns;mark_id=id;atomic_store_explicit(&mark_state,2,memory_order_release);return 0;
}
const char *pf_switch_status(void){
 switch(atomic_load(&visible)){case PC_ARMED:return "ARMED";case PC_RUNNING:return "RUN";case PC_COMPLETE:return "DONE";case PC_PARTIAL:return "PART";case PC_FAILED:return "FAIL";default:return "OFF";}
}
static uint64_t now(void){return armTicksToNs(armGetSystemTick());}
static void sample(void*unused){
 (void)unused;
 while(!atomic_load_explicit(&ready,memory_order_acquire) && !atomic_load(&reason))svcSleepThread(PF_NS);
 while(!atomic_load(&reason)&&!capture.finished){
  if(atomic_load_explicit(&mark_state,memory_order_acquire)==2){
   if(!pc_mark(&capture,mark_ns)){capture.meta.marker=mark_id;atomic_store(&mark_state,3);}
   else {atomic_fetch_add(&rejected,1);atomic_store(&mark_state,4);}
  }
  pd_tick(&driver_capture,&capture,now);
  atomic_store(&visible_reason,capture.meta.reason);atomic_store(&visible,capture.meta.state);svcSleepThread(PF_NS);
 }
 if(!capture.finished)pc_finish(&capture,now(),atomic_load(&reason));
 pd_close(&driver_capture,now);
 capture.meta.mark_rejected=atomic_load(&rejected);
 atomic_store(&visible_reason,capture.meta.reason);atomic_store(&visible,capture.meta.state);
 atomic_store_explicit(&sample_done,1,memory_order_release);
}
static void writer(void*unused){
 (void)unused;
 while(!atomic_load_explicit(&ready,memory_order_acquire)&&!atomic_load(&sample_done))svcSleepThread(PF_NS);
 /* Configuration and owner have been published by the principal. */
 if(!lift_pf_write(&initial,sizeof initial,0)){atomic_store(&reason,PC_IO);}
 while(!atomic_load_explicit(&sample_done,memory_order_acquire)){
  if(atomic_load(&reason)!=PC_IO&&!pc_drain(&capture,lift_pf_write,0))atomic_store(&reason,PC_IO);
  svcSleepThread(100000000ll);
 }
 pd_dump(&driver_capture,capture.meta.actual_start_ns,capture.meta.end_ns,(unsigned)capture.meta.state);
 static PfBindTrace traces[512];size_t trace_n=pf_bind_trace(traces,512);
 for(size_t i=0;i<trace_n;i++){char detail[240];PfBindTrace *t=&traces[i];
 snprintf(detail,sizeof detail,"seq=%llu kind=%u key=%llx requested=%llx existing=%llx thread=%llx generation=%llu",(unsigned long long)t->sequence,t->kind,(unsigned long long)t->key,(unsigned long long)t->requested,(unsigned long long)t->existing,(unsigned long long)t->thread,(unsigned long long)t->generation);
 lift_session_boot_trace("profiler.bind.trace",0,0,detail);}
 int ok=0;
 if(atomic_load(&reason)!=PC_IO)ok=pc_seal(&capture,lift_pf_write,0);
 atomic_store(&visible_reason,capture.meta.reason);atomic_store(&visible,capture.meta.state);
 lift_pf_close(ok&&capture.meta.state==PC_COMPLETE);
}
void pf_switch_init(void){
 if(pc_configure(&capture,PF_BUILD_ENABLE,(uint64_t)PF_DELAY_SECONDS*PF_SECOND,(uint64_t)PF_DURATION_SECONDS*PF_SECOND))__builtin_trap();
 initial=capture.meta;atomic_store(&visible_reason,capture.meta.reason);atomic_store(&visible,capture.meta.state);
 if(!PF_BUILD_ENABLE)return;
 if(!lift_pf_open()){capture.meta.state=PC_FAILED;atomic_store(&reason,PC_IO);atomic_store(&visible,PC_FAILED);return;}
 Result rc=threadCreate(&sample_thread,sample,0,0,0x10000,0x2c,-2);
 if(R_FAILED(rc))goto fail;
 sample_created=1;
 if(R_FAILED(threadStart(&sample_thread))){threadClose(&sample_thread);sample_created=0;goto fail;}
 rc=threadCreate(&write_thread,writer,0,0,0x10000,0x2c,-2);
 if(R_FAILED(rc))goto fail;
 write_created=1;
 if(R_FAILED(threadStart(&write_thread))){threadClose(&write_thread);write_created=0;goto fail;}
 return;
fail:
 atomic_store(&visible,PC_FAILED);atomic_store(&reason,PC_START);
 if(sample_created){threadWaitForExit(&sample_thread);threadClose(&sample_thread);sample_created=0;}
 lift_pf_close(0);
}
void pf_switch_principal(void){
 if(!PF_BUILD_ENABLE || capture.meta.state==PC_FAILED)return;
 /* This TLS address is the same opaque native-owner token as activation.
  * No Linux TID, /proc, CPU clock or benchmark-only callback is imported. */
 int rc=pf_activate(lift_guest_context_current(),(uintptr_t)&lift_host_active_context_v2);
 if(rc){
  PfRejections r;pf_rejections(&r);char detail[192];
  snprintf(detail,sizeof detail,"key=%llx requested_owner=%llx existing_owner=%llx capacity=%llu conflict=%llu",
   (unsigned long long)r.key,(unsigned long long)r.requested_owner,(unsigned long long)r.existing_owner,
   (unsigned long long)r.capacity,(unsigned long long)r.conflict);
  lift_session_boot_trace(rc==PF_BIND_CONFLICT?"profiler.bind.conflict":"profiler.bind.capacity",rc,0,detail);
  atomic_store(&reason,PC_START);return;
 }
 if(pc_bind(&capture,(uintptr_t)&lift_host_active_context_v2,now())){
  pf_activate(0,0);atomic_store(&reason,PC_START);return;
 }
 initial=capture.meta;
 atomic_store_explicit(&ready,1,memory_order_release);
}
void pf_switch_failure(void){
 unsigned zero=0;
 if(PF_BUILD_ENABLE && atomic_compare_exchange_strong(&reason,&zero,PC_FATAL)){
  first_fatal_caller=(uintptr_t)__builtin_return_address(0);first_fatal_ns=now();first_fatal_owner=(uintptr_t)&lift_host_active_context_v2;
  atomic_store_explicit(&fatal_published,1,memory_order_release);
  char detail[128];snprintf(detail,sizeof detail,"caller=%llx ns=%llu owner=%llx",(unsigned long long)first_fatal_caller,(unsigned long long)first_fatal_ns,(unsigned long long)first_fatal_owner);
  lift_session_boot_trace("profiler.first_fatal",PC_FATAL,0,detail);
 }
}
void pf_switch_stop(void){
 if(!PF_BUILD_ENABLE)return;
 unsigned zero=0;atomic_compare_exchange_strong(&reason,&zero,PC_STOP);
 if(sample_created){threadWaitForExit(&sample_thread);threadClose(&sample_thread);sample_created=0;}
 if(write_created){threadWaitForExit(&write_thread);threadClose(&write_thread);write_created=0;}
}
