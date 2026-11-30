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
static _Atomic unsigned closed,probe_pause,probe_paused,work_done;
static unsigned created,mode,writes;static pthread_t guest;
static LiftGuestContext shared;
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

#include <time.h>
static uint64_t real_ns(void){struct timespec t;clock_gettime(CLOCK_PROCESS_CPUTIME_ID,&t);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static void*bench_guest(void*p){(void)p;guest=pthread_self();lift_guest_context_activate(&shared);pf_switch_principal();
 LiftOverlay ui;lift_overlay_init(&ui);ui.open=1;ui.selected=3;lift_overlay_input(&ui,OVERLAY_A,atomic_load(&clock_ns));
 pf_event(PF_ROOT,0,0);pf_event(PF_ENTER,1,4096);
 for(unsigned i=0;i<200000;i++){LiftHleFrame f;lift_hle_observer_enter(-1,1,0x100000001ULL,&f);pf_event(PF_HLE_IN,0,0);pf_wait_publish(4,1);pf_wait_publish(4,0);pf_event(PF_HLE_OUT,0,0);lift_hle_observer_leave(&f);}
 pf_event(PF_RETURN,1,4096);pf_event(PF_END,0,0);atomic_store(&work_done,1);return 0;}
int main(void){mode=6;guest=pthread_self();wire=tmpfile();assert(wire);uint64_t start=real_ns();pf_switch_init();pthread_t worker;assert(!pthread_create(&worker,0,bench_guest,0));pthread_join(worker,0);pf_switch_stop();assert(atomic_load(&work_done));printf("%llu %u %u\n",(unsigned long long)(real_ns()-start),writes,created);return 0;}
