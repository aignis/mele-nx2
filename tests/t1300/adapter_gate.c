#include "capture.h"
#include "lift_overlay.h"
#define LIFT_HLE_OBSERVER 1
#include "lift_hle_observer_impl.h"
#include "guest_context.h"
#include <switch.h>
#include <stdatomic.h>
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
extern _Thread_local LiftGuestContext *lift_host_active_context_v2;
static _Atomic uint64_t clock_ns=100;
static _Atomic unsigned closed,probe_pause,probe_paused;
static unsigned created,mode,writes;static pthread_t guest;
static uint64_t ui_owner,guest_owner;static LiftGuestContext shared;
static FILE *wire;
static PcMeta first,last;static Thread*sample_task;
uint64_t armGetSystemTick(void){return atomic_load(&clock_ns);}
void svcSleepThread(int64_t ns){
 if(sample_task && pthread_equal(pthread_self(),sample_task->id) && atomic_load(&probe_pause)){
  atomic_store(&probe_paused,1);while(atomic_load(&probe_pause))usleep(100);atomic_store(&probe_paused,0);
 }
 atomic_fetch_add(&clock_ns,(uint64_t)ns);usleep(100);}
static void*entry(void*p){Thread*t=p;t->fn(t->arg);return 0;}
Result threadCreate(Thread*t,void(*fn)(void*),void*arg,void*stack,unsigned size,int prio,int core){(void)stack;(void)size;(void)prio;(void)core;created++;if(created==1)sample_task=t;t->fn=fn;t->arg=arg;return mode==4?1:0;}
Result threadStart(Thread*t){return pthread_create(&t->id,0,entry,t);}
void threadWaitForExit(Thread*t){pthread_join(t->id,0);}
void threadClose(Thread*t){(void)t;}
void lift_session_boot_trace(const char*a,int64_t b,int c,const char*d){assert(mode==5);assert(strstr(a,"conflict"));assert(b==PF_BIND_CONFLICT);assert(c==0);assert(strstr(d,"requested_owner="));}
int lift_pf_open(void){return 1;}
int lift_pf_write(const void*p,size_t n,void*ctx){
 (void)ctx;assert(!pthread_equal(pthread_self(),guest));assert(!pthread_equal(pthread_self(),sample_task->id));
 if(n==sizeof(PcMeta)){if(!writes)memcpy(&first,p,n);else memcpy(&last,p,n);}
 if(mode!=3){assert(fwrite(p,1,n,wire)==n);fflush(wire);}
 writes++;return mode!=3;
}
void lift_pf_close(int complete){if(mode==1)assert(complete);else assert(!complete);atomic_store(&closed,1);}
extern void known_guest(void), callback_guest(void);
void fixture_hold(void){
 atomic_store(&probe_pause,1);while(!atomic_load(&probe_paused))usleep(100);

 /* Scheduler reentry on the same owner preserves its known stack. */
 lift_guest_context_activate(NULL);lift_guest_context_activate(&shared);
 LiftHleFrame outer;lift_hle_observer_enter(-1,0x111,0x100000001ULL,&outer);
 pf_event(PF_HLE_IN,0,0);pf_wait_publish(3,1);pf_wait_publish(4,1);
 const PfSample*s;pf_sample_thread(atomic_load(&clock_ns),guest_owner);size_t n=pf_records(&s);assert(s[n-1].hle_known && s[n-1].site==0x100000001ULL && s[n-1].wait_known && s[n-1].wait_kind==3);
 pf_wait_publish(4,0);pf_wait_publish(3,0);
 pf_event(PF_CALLBACK,0,0);callback_guest();
 pf_sample_thread(atomic_load(&clock_ns),guest_owner);n=pf_records(&s);assert(s[n-1].hle_known && s[n-1].shim==0x111 && !s[n-1].wait_known);
 pf_event(PF_HLE_OUT,0,0);lift_hle_observer_leave(&outer);
 atomic_store(&probe_pause,0);
 for(unsigned i=0;i<40000&&!atomic_load(&closed);i++)usleep(100);
}
void callback_hold(void){
 const PfSample*s;pf_sample_thread(atomic_load(&clock_ns),guest_owner);size_t n=pf_records(&s);
 assert(n && s[n-1].coverage==PF_VALID && !s[n-1].hle_known);
 LiftHleFrame nested;lift_hle_observer_enter(-1,0x222,0x100000002ULL,&nested);pf_event(PF_HLE_IN,0,0);
 pf_sample_thread(atomic_load(&clock_ns),guest_owner);n=pf_records(&s);assert(s[n-1].hle_known && s[n-1].shim==0x222);
 pf_event(PF_HLE_OUT,0,0);lift_hle_observer_leave(&nested);
}
static void*guest_entry(void*unused){
 (void)unused;guest=pthread_self();guest_owner=(uintptr_t)&lift_host_active_context_v2;
 assert(guest_owner!=ui_owner);lift_guest_context_activate(&shared);
 pf_switch_principal();
 if(mode!=5){
  assert(!strcmp(pf_switch_status(),"ARMED"));
  const PfSample*s;assert(!pf_records(&s));
  LiftOverlay ui;lift_overlay_init(&ui);ui.open=1;ui.selected=3;
  lift_overlay_input(&ui,OVERLAY_A,atomic_load(&clock_ns));
  assert(ui.marker==1);lift_overlay_input(&ui,OVERLAY_A,atomic_load(&clock_ns));assert(ui.marker==1);
  lift_overlay_input(&ui,0,atomic_load(&clock_ns));lift_overlay_input(&ui,OVERLAY_A,atomic_load(&clock_ns));assert(ui.marker==2);
 }
 if(mode!=5){pf_event(PF_ROOT,0,0);known_guest();pf_event(PF_END,0,0);}
 pf_activate(0,0);return 0;
}
int main(int argc,char**argv){
 mode=argc>1?atoi(argv[1]):0;wire=fopen("wire.bin","wb");assert(wire);guest=pthread_self();pf_switch_init();
#ifdef TEST_OFF
 assert(created==0);pf_switch_principal();pf_switch_stop();assert(!writes);puts("PASS adapter default OFF no tasks or output");return 0;
#endif
 if(mode==4){assert(!strcmp(pf_switch_status(),"FAIL"));assert(atomic_load(&closed));pf_switch_stop();puts("PASS adapter task creation failure");return 0;}
 assert(pf_switch_mark(99,1)==-1);
 ui_owner=(uintptr_t)&lift_host_active_context_v2;
 lift_guest_context_activate(&shared);
 if(mode!=5)assert(pf_activate(NULL,0)==PF_BIND_OK);
 pthread_t worker;assert(!pthread_create(&worker,0,guest_entry,0));
 for(unsigned i=0;i<40000&&!atomic_load(&closed);i++)usleep(100);
 assert(atomic_load(&closed));pf_switch_stop();
 pthread_join(worker,0);
 PfRejections r;pf_rejections(&r);const PfSample*records;size_t n=pf_records(&records);
 if(mode==5){assert(r.conflict==2 && r.capacity==0 && r.key==(uintptr_t)&shared && r.requested_owner==guest_owner && r.existing_owner==ui_owner);assert(first.owner==0 && last.owner==0 && last.ticks==0);assert(last.reason==PC_START);assert(n==0);puts("PASS conflict fails closed without ready or owner publication");return 0;}
 assert(!r.conflict&&!r.capacity&&!pf_lost());assert(first.owner==guest_owner);
 unsigned valid=0,callback=0;for(size_t i=0;i<n;i++){assert(records[i].thread==guest_owner);if(records[i].coverage==PF_VALID){if(records[i].function==0x123)valid++;if(records[i].function==0x456)callback++;}}
 assert(valid && callback);
 if(mode!=3){assert(first.hz==100&&first.depth==512&&first.capacity==8192&&first.owner);
 assert(first.start_ns==0 && last.start_ns>=first.guest_ns && last.marker==1 && last.mark_rejected>=2 && first.duration_ns==45*PF_SECOND);
 if(mode==1)assert(last.state==PC_COMPLETE&&last.ticks>0);else assert(last.state==PC_PARTIAL&&last.reason==PC_FATAL);}
 printf("owners UI=%llx guest=%llx valid=%u callback=%u\n",(unsigned long long)ui_owner,(unsigned long long)guest_owner,valid,callback);
 puts("PASS integrated adapter separate writer/sampler, principal, delayed window and failure lifecycle");
}
