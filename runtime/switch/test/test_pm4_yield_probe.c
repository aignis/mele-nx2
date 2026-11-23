/* Local synthetic services; actual dispatch, scheduler, PM4 and ARM ctx_switch.
 * trace TU is extracted byte-for-byte from lift_nro_io.c by the runner. */
#include <assert.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "lift_yield_probe.h"
#include "../source/lift_dispatch.c"
/* Undo probe stdio macros only in the test's reporting code. */
#undef printf
#undef fprintf
#undef fflush
#include "lift_pm4_queue.h"
extern void me1_threads_init(uint64_t);
extern int me1_thread_create(uint64_t,uint64_t);
extern void me1_yield(void),me1_switch_to(int);
extern int me1_has_runnable_other(void);
extern unsigned lift_thread_switches;
uint8_t *guest;
uint64_t shim_args[38],shim_ret;
const import_slot import_slots[]={{0}}; const unsigned import_slots_len=0;
const shim_entry shim_table[]={{0}}; const unsigned shim_table_len=0;
static unsigned mode,visits,calls,restored,dwells,busy_reads,reentries;
static int moving_read, publish_read;
static struct { int slot; LiftYieldSnapshot snap; } events[8192];
static unsigned event_count;
static uint64_t cpu_ns;
const Me1Import *me1_import_by_entry(uint64_t s) { (void)s;return NULL; }
static uint64_t now(clockid_t c) { struct timespec t;assert(!clock_gettime(c,&t));return (uint64_t)t.tv_sec*1000000000ull+t.tv_nsec; }
uint64_t lift_pm4_test_now_ns(void) { return now(CLOCK_MONOTONIC); }
void lift_yp_test_midread(void) { if(moving_read) { moving_read=0;lift_yp_mark(YP_BODY,-2); } }
void lift_yp_test_midpublish(void) {
 if(!publish_read)return;
 LiftYieldSnapshot s,zero={0};int r=lift_yp_read(-2,&s);
 if(r==2){assert(!memcmp(&s,&zero,sizeof s));busy_reads++;}
}
void lift_yp_test_event(int slot) {
 assert(event_count<8192);LiftYieldSnapshot h;assert(lift_yp_read(slot,&h)==1);
 assert(h.value.event!=YP_ENTER || h.value.token==h.value.event_token);
 events[event_count++]=(typeof(events[0])){.slot=slot,.snap=h};
 if(h.value.event==YP_RESET || h.value.event==YP_SWITCH || h.value.event==YP_REJECT) {
  LiftYieldSnapshot a,b,z={0};LiftHleSnapshot c,zc={0};assert(lift_yp_capture(&a,&b,&c)==2);
  assert(!memcmp(&a,&z,sizeof z)&&!memcmp(&b,&z,sizeof z)&&!memcmp(&c,&zc,sizeof zc));
 }
 if(h.value.event==YP_REENTRY)reentries++;
}
static LiftYieldSnapshot current(void) { LiftYieldSnapshot s;assert(lift_yp_read(me1_current_slot(),&s)==1);return s; }
static void coherent(void) {
 LiftYieldSnapshot a,b;LiftHleSnapshot h;
 assert(lift_yp_capture(&a,&b,&h)==1);
 assert((int64_t)a.value.slot==me1_current_slot() && a.value.serial==b.value.serial);
 assert(a.value.hle_token && a.value.hle_token==h.value.probe_token && a.value.hle_epoch==h.value.probe_epoch);
 assert(a.value.hle_site==h.value.site && a.value.hle_identity==h.value.identity);
}
static void dwell(unsigned kind,unsigned phase) {
 LiftYieldSnapshot p=current(),q;LiftHleSnapshot h,k;
 assert(p.value.kind==kind && p.value.shim_phase==phase && p.value.hle_token);
 if(kind==YP_IO)assert(p.value.io_origin==YP_CRUMB);
 if(kind==YP_CALLBACK)assert(p.value.yield_token && p.value.yield_epoch==p.value.lifetime);
 coherent();assert(lift_hle_observer_read(-1,&h)==LIFT_HLE_VALID);
 unsigned sw=lift_thread_switches,visit=visits;uint64_t start=now(CLOCK_THREAD_CPUTIME_ID),elapsed;
 do {
  for(volatile unsigned i=0;i<10000;i++){}
  assert(me1_has_runnable_other());q=current();assert(!memcmp(&p,&q,sizeof p));
  assert(lift_hle_observer_read(-1,&k)==LIFT_HLE_VALID && !memcmp(&h,&k,sizeof h));
  coherent();assert(sw==lift_thread_switches && visit==visits);
  elapsed=now(CLOCK_THREAD_CPUTIME_ID)-start;
 }while(elapsed<10000000);
 cpu_ns+=elapsed;dwells++;
 printf("DWELL kind=%u shim_phase=%u cpu_ns=%llu token=%llu hle_token=%llu epoch=%llu runnable=1 switches_delta=0\n",kind,phase,(unsigned long long)elapsed,(unsigned long long)p.value.token,(unsigned long long)p.value.hle_token,(unsigned long long)p.value.hle_epoch);
}
const char *me1_name_for(uint64_t site) {
 if(mode==4 && site==0x1cf4ce0)dwell(YP_SHIM,YP_PREFIX);
 return site==0x222?"nested":"local_probe";
}
int lift_videoout_dispatch(const char *n,const uint64_t *a,uint64_t *r){(void)n;(void)a;(void)r;return 0;}
int lift_equeue_dispatch(const char *n,const uint64_t *a,uint64_t *r){(void)n;(void)a;(void)r;return 0;}
int lift_heap_stats_on=1;
void lift_heap_observe(const char *n,const uint64_t *a,uint64_t r){(void)n;(void)a;(void)r;if(mode==5)dwell(YP_SHIM,YP_EPILOGUE);}
void lift_log_flush(void) { if(mode==6)dwell(YP_IO,YP_PREFIX); }
static void *reader(void *p);
static unsigned stress_done,stress_valid,stress_busy;
uint64_t hle_dispatch(const char *name,const uint64_t *a) {
 (void)a; coherent();
 if(!strcmp(name,"nested")) { assert(current().value.depth==2);me1_yield();return 17; }
 if(mode==3)dwell(YP_SHIM,YP_BODY);
 if(mode==9){LiftYieldSnapshot p=current();host_shim_hit((void *)0xdef,0x222);LiftYieldSnapshot q=current();assert(p.value.hle_token==q.value.hle_token && p.value.hle_epoch==q.value.hle_epoch && p.value.token==q.value.token);restored++;coherent();}
 if(mode==10){
  pthread_t t;assert(!pthread_create(&t,NULL,reader,NULL));
  for(unsigned i=0;i<1000;i++)lift_yp_mark(YP_BODY,-2);
  __atomic_store_n(&stress_done,1,__ATOMIC_RELEASE);assert(!pthread_join(t,NULL));
  assert(stress_valid+stress_busy>0);
 }
 if(mode==8)me1_switch_to(0);else if(mode!=5)me1_yield();
 return 17;
}
static void *reader(void *p) {
 (void)p;do {
  LiftYieldSnapshot a,b,z={0};LiftHleSnapshot h,zh={0};int r=lift_yp_capture(&a,&b,&h);
  if(r==1){assert(a.value.hle_token==h.value.probe_token && a.value.hle_epoch==h.value.probe_epoch);stress_valid++;}
  else{assert(!memcmp(&a,&z,sizeof z)&&!memcmp(&b,&z,sizeof z)&&!memcmp(&h,&zh,sizeof zh));stress_busy++;}
 }while(!__atomic_load_n(&stress_done,__ATOMIC_ACQUIRE));return NULL;
}
int lift_videoout_label_pending(uint64_t a){return a==0x2000 && *(uint32_t *)(guest+a);}
void lift_pm4_execute_packet(uint64_t a,uint64_t n) {
 assert(a==0x101c&&n==2);calls++;LiftYieldSnapshot p=current();assert(p.value.kind==YP_CALLBACK);
 if(mode==1||mode==2)dwell(YP_CALLBACK,YP_BODY);
 if(mode==2){unsigned v=visits;me1_yield();assert(visits==v+1);LiftYieldSnapshot q=current();assert(q.value.token==p.value.token&&q.value.depth==p.value.depth&&q.value.hle_token==p.value.hle_token);restored++;dwell(YP_CALLBACK,YP_BODY);}
}
static void worker(void) {
 do{
  LiftYieldSnapshot s;assert(lift_yp_read(-1,&s)==1);
  assert((s.value.kind==YP_YIELD||s.value.kind==YP_DIRECT)&&s.value.phase==YP_SWITCH && (int64_t)s.value.target==0);
  visits++;
  if(mode==7){lift_yp_reset(-1);lift_hle_observer_reset(-1);}
  if(mode!=2||visits==2)return;
  me1_yield();
 }while(1);
}
void *recomp_lookup_guest(uint64_t fn){assert(fn==1);return(void *)worker;}
static void put(uint64_t a,uint32_t v){memcpy(guest+a,&v,4);}
static void reader_controls(void) {
 LiftYieldSnapshot a,b,z={0};LiftHleSnapshot h,zh={0};
 assert(lift_yp_read(48,&a)==0&&!memcmp(&a,&z,sizeof z));
 moving_read=1;assert(lift_yp_read(-2,&a)==2 && !memcmp(&a,&z,sizeof z));
 moving_read=1;assert(lift_yp_capture(&a,&b,&h)==2);
 assert(!memcmp(&a,&z,sizeof z)&&!memcmp(&b,&z,sizeof z)&&!memcmp(&h,&zh,sizeof zh));
 /* A mixed HLE epoch/token must not be accepted even with stable YP. */
 __atomic_store_n(&hle_published[0].value.probe_epoch,UINT64_MAX,__ATOMIC_SEQ_CST);
 assert(lift_yp_capture(&a,&b,&h)==2 && !memcmp(&a,&z,sizeof z));
 hle_publish(-1);coherent();
}
int main(int argc,char **argv) {
 assert(argc==2);mode=(unsigned)atoi(argv[1]);assert(mode<=10);
 guest=calloc(1,128*1024*1024);assert(guest);publish_read=1;
 me1_threads_init(LIFT_TLS_OFF);assert(me1_thread_create(1,0)==0);
 if(mode<=2){
  put(0x1000,0xc0053c00);put(0x1004,0x13);put(0x1008,0x2000);put(0x100c,0);put(0x1010,0);put(0x1014,0xffffffff);put(0x1018,10);put(0x101c,0xc0001000);put(0x1020,0);
  put(0x2000,1);assert(!lift_pm4_enqueue(0x1000,9));assert(!calls);put(0x2000,0);
 }
 /* Explicit empty/reset/stale frame ARRIVE rejection and lifetime preservation. */
 LiftYieldFrame stale;lift_yp_enter(YP_YIELD,&stale);lift_yp_reset(-1);
 LiftYieldSnapshot reset=current();assert(!lift_yp_arrive(&stale));lift_yp_leave(&stale);
 assert(current().value.depth==0&&current().value.lifetime==reset.value.lifetime);
 host_shim_hit((void *)0xabc,0x1cf4ce0);
 if(mode==5)me1_yield();
 assert(shim_ret==17 && visits==(mode==2?2u:1u));
 LiftYieldSnapshot s=current();assert(s.value.depth==0 && !s.value.hle_token);
 assert(mode!=7 || (s.value.global_rejected==2 && s.value.global_arrivals==1));
 assert(mode!=2 ||(restored==1&&reentries>=1));assert(mode!=9||restored==1);
 assert((mode!=1&&mode!=2&&mode!=3&&mode!=4&&mode!=5&&mode!=6)||dwells>0);
 /* New epoch after reset works; no stale arrival can be resurrected. */
 YP_SHIM_FRAME(control,0xaaa,0x444);LiftHleFrame h;
 lift_hle_observer_enter(-1,0xaaa,0x444,&h);lift_hle_observer_resolve(-1,LIFT_HLE_GENERIC);
 reader_controls();lift_hle_observer_leave(&h);YP_LEAVE_FRAME(control);
 assert(busy_reads>10);
 for(unsigned i=0;i<event_count;i++){
  LiftYieldValue *v=&events[i].snap.value;
  printf("EVENT n=%u generation=%llu",i,(unsigned long long)events[i].snap.generation);
#define PRINT_FIELD(n) printf(" " #n "=%llu",(unsigned long long)v->n);
  LIFT_YP_FIELDS(PRINT_FIELD)
#undef PRINT_FIELD
  printf("\n");
 }
 printf("CORRELATED_YIELD_PASS mode=%u visits=%u callbacks=%u restored=%u dwells=%u cpu_ns=%llu busy_reads=%u stress_valid=%u stress_busy=%u\n",mode,visits,calls,restored,dwells,(unsigned long long)cpu_ns,busy_reads,stress_valid,stress_busy);
 return 0;
}
