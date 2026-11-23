// Exercise the production runtime_thread entry using real libnx threadCreate.
// Only the guest entry and telemetry are fixtures; scheduler/prologue/TLS are real.
#ifdef RUNTIME_SD_WRAPPED
#include "runtime_thread_report.h"
#endif
#define main production_runtime_main
#include "../source/runtime_lift.c"
#undef main
#include <stdlib.h>
#include "guest_context.h"
uint8_t *guest;
int lift_diag_enabled(void){return 1;}
__attribute__((noreturn)) void host_shim_hit(void){abort();}
__attribute__((noreturn)) void me1_dispatch_external_c(void){abort();}
static LiftGuestContext *expected_main,*entry_context;
static unsigned failures,checks,fiber_visits;
static uint64_t ui_tid,runtime_tid;
void me1_threads_init(uint64_t);int me1_thread_create(uint64_t,uint64_t);
void me1_switch_to(int);int me1_thread_join(int);void me1_yield(void);
extern void runtime_test_fiber(void);
static void check(int ok,const char *what) {
#ifdef RUNTIME_SD_WRAPPED
 runtime_report_check(&checks,&failures,ok,what);
#else
 checks++;printf("CHECK %u %s %s\n",checks,ok?"PASS":"FAIL",what);
 if(!ok){failures++;printf("RUNTIME_THREAD_FAIL %s\n",what);}
#endif
}
// Telemetry sinks used by production runtime_thread (no guest/CPU substitutions).
void lift_log_early(const char *s){printf("EARLY %s\n",s);}
int lift_early_mark(const char *s){printf("MARK %s\n",s);return 0;}
void lift_log_flush(void){
#ifdef RUNTIME_SD_WRAPPED
 runtime_report_flush();
#else
 fflush(stdout);
#endif
}
void lift_trace(const char *kind,const char *name,uint64_t a,uint64_t b){
 printf("TRACE %s %s %llx %llx\n",kind,name,(unsigned long long)a,(unsigned long long)b);
}
void *recomp_lookup_guest(uint64_t rip) {check(rip==1,"fiber lookup");return (void*)runtime_test_fiber;}
uint64_t runtime_test_worker(void) {
 LiftGuestContext *fiber=lift_guest_context_current();
 check(fiber!=expected_main,"fiber owns distinct context");fiber->pf=0;fiber->af=0;fiber->df=0;
 fiber_visits++;
#ifdef RUNTIME_TEST_QUOTA
 extern void lift_quota_tick(void);lift_quota_tick();
#else
 me1_yield();
#endif
 check(lift_guest_context_current()==fiber&&!fiber->pf&&!fiber->af&&!fiber->df,"fiber survives resume");
 return 0x77;
}
uint64_t runtime_test_guest(LiftGuestContext *accessor,uint64_t nzcv,uint64_t fs) {
 svcGetThreadId(&runtime_tid,CUR_THREAD_HANDLE);
 entry_context=lift_guest_context_current();
 check(runtime_tid!=ui_tid,"entry runs on libnx runtime OS thread");
 check(entry_context==expected_main,"entry uses scheduler main, not thread fallback");
 check(accessor==expected_main,"ASM accessor matches scheduler main before first yield");
 check(nzcv==0x90000000u,"prologue imports initialized main NZCV");
 check(entry_context->pf==1&&entry_context->af==1&&entry_context->df==1,"initial side flags preserved");
 check(entry_context->mxcsr==0x3f80,"initialized main MXCSR preserved");
 check(fs==LIFT_TLS_OFF&&*(uint64_t*)(guest+fs+0x70)==fs,"FS70 remains numeric");
 int slot=me1_thread_create(1,1);check(slot>=0,"fiber created on runtime OS thread");
 if(slot>=0){me1_switch_to(slot);check(me1_thread_join(slot)==0x77,"fiber result");}
 check(lift_guest_context_current()==entry_context,"entry context identity survives fiber roundtrip");
 check(lift_guest_context_current()==expected_main,"scheduler restores original initialized main");
 check(expected_main->pf==1&&expected_main->af==1&&expected_main->df==1,"main side flags survive fiber");
 return 0x1234;
}
#ifdef RUNTIME_SD_WRAPPED
int runtime_bank_main(void) {
#else
int main(void) {
#endif
#ifndef RUNTIME_SD_WRAPPED
 if(!fsdevGetDeviceFileSystem("sdmc")&&R_FAILED(fsdevMountSdmc()))return 90;
 if(!freopen("sdmc:/runtime-thread-context.txt","w",stdout))return 91;
#endif
 #ifndef RUNTIME_SD_WRAPPED
 if(setvbuf(stdout,NULL,_IONBF,0))return 93;
 #endif
 guest=calloc(1,0x8000000);if(!guest)return 92;
#ifdef RUNTIME_TEST_QUOTA
 extern unsigned lift_yield_quota;lift_yield_quota=1;
#endif
 me1_threads_init(LIFT_TLS_OFF);expected_main=lift_guest_context_current();
 expected_main->pf=1;expected_main->af=1;expected_main->df=1;
 expected_main->arm_nzcv=0x90000000u;expected_main->mxcsr=0x3f80;
 *(uint64_t*)(guest+LIFT_TLS_OFF+0x70)=LIFT_TLS_OFF;
 svcGetThreadId(&ui_tid,CUR_THREAD_HANDLE);
 Thread t;Result rc=threadCreate(&t,runtime_thread,NULL,NULL,RUNTIME_STACK,0x2E,-2);
 check(R_SUCCEEDED(rc),"threadCreate real production entry");
 if(R_SUCCEEDED(rc)) {rc=threadStart(&t);check(R_SUCCEEDED(rc),"threadStart");
  if(R_SUCCEEDED(rc))check(R_SUCCEEDED(threadWaitForExit(&t)),"threadWaitForExit");
  check(R_SUCCEEDED(threadClose(&t)),"threadClose");}
 check(g_thread_ran&&g_entry_done&&g_entry_rax==0x1234,"runtime entry finished and returned");
 check(fiber_visits==1,"fiber executed once");
 check(lift_guest_context_current()==expected_main,"UI TLS binding untouched");
 printf("RUNTIME_THREAD_CONTEXT checks=%u failures=%u fiber_visits=%u done=%d ui_tid=%llx runtime_tid=%llx\n",checks,failures,fiber_visits,g_entry_done,(unsigned long long)ui_tid,(unsigned long long)runtime_tid);
#ifdef RUNTIME_TEST_QUOTA
 extern unsigned long long lift_quota_yields;
 printf("QUOTA yields=%llu returned=%d\n",lift_quota_yields,g_entry_done);
 if(lift_quota_yields!=1)failures++;
#endif
 free(guest);lift_log_flush();return failures?1:0;
}
