/* Directed synthetic callback, real PM4 queue + fibers + ARM ctx_switch.
 * HLE frame uses the existing observer; no claim about real renderer callbacks. */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "lift_guest_arena.h"
#include "lift_yield_probe.h"
#include "lift_hle_observer_impl.h"
#include "lift_pm4_queue.h"
extern void me1_threads_init(uint64_t);
extern int me1_thread_create(uint64_t,uint64_t);
extern int me1_current_slot(void), me1_has_runnable_other(void);
extern void me1_yield(void);
extern unsigned lift_thread_switches;
uint8_t *guest;
static unsigned mode, visits, calls, reentries, selections, switches, resumes, restored;
static uint64_t cpu_ns;
static struct { int slot; LiftYieldSnapshot snapshot; unsigned switches; } events[4096];
static unsigned event_count;
static uint64_t clock_ns(clockid_t clock) {
 struct timespec ts; assert(!clock_gettime(clock,&ts));
 return (uint64_t)ts.tv_sec*1000000000ull+ts.tv_nsec;
}
uint64_t lift_pm4_test_now_ns(void) { return clock_ns(CLOCK_MONOTONIC); }
void lift_yp_test_event(int slot) {
 assert(event_count<4096); LiftYieldSnapshot h; assert(lift_yp_read(slot,&h)==1);
 events[event_count].slot=slot; events[event_count].snapshot=h;
 events[event_count++].switches=lift_thread_switches;
 if(h.value.event==YP_REENTRY) reentries++;
 if(h.value.event==YP_DECISION && (int64_t)h.value.target!=-2) selections++;
 if(h.value.event==YP_SWITCH) switches++;
 if(h.value.event==YP_RESUME) resumes++;
}
static LiftYieldSnapshot current(void) {
 LiftYieldSnapshot s; assert(lift_yp_read(me1_current_slot(),&s)==1); return s;
}
static void dwell(void) {
 LiftYieldSnapshot p=current(),q; LiftHleSnapshot h,k;
 assert(p.value.kind==YP_CALLBACK && p.value.depth==3);
 assert(lift_hle_observer_read(-1,&h)==LIFT_HLE_VALID);
 assert(h.value.site==0x1cf4ce0 && h.value.depth==1);
 unsigned sw=lift_thread_switches, visit=visits; uint64_t start=clock_ns(CLOCK_THREAD_CPUTIME_ID),elapsed;
 do {
  for(volatile unsigned i=0;i<10000;i++) {}
  assert(me1_has_runnable_other());
  q=current(); assert(!memcmp(&q,&p,sizeof p));
  assert(lift_hle_observer_read(-1,&k)==LIFT_HLE_VALID && !memcmp(&h,&k,sizeof h));
  assert(lift_thread_switches==sw && visits==visit);
  elapsed=clock_ns(CLOCK_THREAD_CPUTIME_ID)-start;
 } while(elapsed<30000000);
 cpu_ns+=elapsed;
 printf("DWELL cpu_ns=%llu hle_generation=%llu token=%llu depth=%llu runnable=1 switches_delta=0 visits_delta=0\n",
 (unsigned long long)elapsed,(unsigned long long)h.generation,(unsigned long long)p.value.token,(unsigned long long)p.value.depth);
}
int lift_videoout_label_pending(uint64_t a) { return a==0x2000 && *(uint32_t *)(guest+a); }
void lift_pm4_execute_packet(uint64_t address,uint64_t words) {
 assert(address==0x101c && words==2); calls++;
 LiftYieldSnapshot parent=current(); assert(parent.value.kind==YP_CALLBACK && parent.value.depth==3);
 if(mode) dwell();
 if(mode==2) {
  unsigned before=visits; me1_yield(); assert(visits==before+1);
  LiftYieldSnapshot after=current();
  assert(after.value.token==parent.value.token && after.value.parent==parent.value.parent && after.value.depth==parent.value.depth && after.value.kind==parent.value.kind && after.value.phase==parent.value.phase);
  assert(after.value.event==YP_LEAVE && after.value.event_depth==4); restored++;
  dwell();
 }
}
static void worker(void) {
 do {
  LiftYieldSnapshot main; assert(lift_yp_read(-1,&main)==1);
  assert(main.value.kind==YP_YIELD && main.value.phase==YP_SWITCH && (int64_t)main.value.target==0);
  assert(lift_thread_switches>0); visits++;
  if(mode!=2 || visits==2) return;
  me1_yield();
 } while(1);
}
void *recomp_lookup_guest(uint64_t fn) { assert(fn==1); return (void *)worker; }
static void put(uint64_t a,uint32_t v) { memcpy(guest+a,&v,4); }
int main(int argc,char **argv) {
 assert(argc==2); mode=(unsigned)atoi(argv[1]); assert(mode<=2);
 guest=calloc(1,128*1024*1024); assert(guest);
 me1_threads_init(LIFT_TLS_OFF); lift_hle_observer_reset(-1);
 assert(me1_thread_create(1,0)==0 && me1_has_runnable_other());
 put(0x1000,0xc0053c00);put(0x1004,0x13);put(0x1008,0x2000);put(0x100c,0);
 put(0x1010,0);put(0x1014,0xffffffff);put(0x1018,10);put(0x101c,0xc0001000);put(0x1020,0);
 put(0x2000,1);assert(!lift_pm4_enqueue(0x1000,9));assert(!calls && !visits);
 LiftHleFrame hle; lift_hle_observer_enter(-1,0xabc,0x1cf4ce0,&hle);
 lift_hle_observer_resolve(-1,LIFT_HLE_GENERIC);
 put(0x2000,0);me1_yield();
 assert(calls==1 && visits==(mode==2?2u:1u));
 LiftYieldSnapshot s=current();assert(s.value.depth==0 && s.value.token==0 && s.value.event==YP_LEAVE);
 LiftHleSnapshot h;assert(lift_hle_observer_read(-1,&h)==LIFT_HLE_VALID && h.value.depth==1);
 lift_hle_observer_leave(&hle);
 unsigned before=switches;me1_yield();assert(switches==before);
 assert(current().value.depth==0);
 assert(selections>=2 && switches>=2 && resumes>=1);
 assert((mode!=2 && !reentries && !restored) || (mode==2 && reentries>=1 && restored==1));
 for(unsigned i=0;i<event_count;i++) {
  LiftYieldValue *v=&events[i].snapshot.value;
  printf("EVENT n=%u slot=%d generation=%llu token=%llu parent=%llu depth=%llu kind=%llu phase=%llu target=%lld event=%llu event_token=%llu event_depth=%llu switches=%u\n",
   i,events[i].slot,(unsigned long long)events[i].snapshot.generation,(unsigned long long)v->token,(unsigned long long)v->parent,(unsigned long long)v->depth,(unsigned long long)v->kind,(unsigned long long)v->phase,(long long)v->target,(unsigned long long)v->event,(unsigned long long)v->event_token,(unsigned long long)v->event_depth,events[i].switches);
 }
 printf("PM4_YIELD_PASS mode=%u callbacks=%u visits=%u selections=%u switches=%u resumes=%u reentries=%u restored=%u cpu_ns=%llu\n",mode,calls,visits,selections,switches,resumes,reentries,restored,(unsigned long long)cpu_ns);
 free(guest);return 0;
}
