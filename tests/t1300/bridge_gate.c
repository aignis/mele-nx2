#include "profiler.h"
#include "hle_call.h"
#include "lift_wait_profile.h"
#define LIFT_HLE_OBSERVER 1
#include "lift_hle_observer_impl.h"
#include <assert.h>
#include <stdio.h>
typedef unsigned long long u64;
typedef struct{unsigned handle;} Thread;
static Thread self={1};static unsigned g_main_os_handle=1;
static Thread*threadGetSelf(void){return &self;}
static unsigned long long ticks;
static uint64_t wait_now_ns(void){return ++ticks;}
static uint64_t armTicksToNs(uint64_t t){return t;}
#define R_SUCCEEDED(x) (!(x))
#define InfoType_ThreadTickCount 0
#define TickCountInfo_Total 0
static int svcGetInfo(u64*out,int type,unsigned handle,int subtype){(void)type;(void)handle;(void)subtype;*out=++ticks;return 0;}
#include "wait.inc"
static int me1_current_slot(void){return -1;}
static void lift_hle_enter(void){pf_event(PF_HLE_IN,0,0);}
static void lift_hle_leave(void){pf_event(PF_HLE_OUT,0,0);}
static void host_shim_hit_inner(const void*,uint64_t,LiftHleCall*);
#include "wrapper.inc"
static void host_shim_hit_inner(const void*shim,uint64_t site,LiftHleCall*call){
 const PfSample*s;lift_hle_observer_resolve(-1,LIFT_HLE_GENERIC);
 uint64_t a=lift_wait_begin(LIFT_WAIT_SPIN),b=lift_wait_begin(LIFT_WAIT_SLEEP);
 pf_sample_thread(++ticks,11);size_t n=pf_records(&s);assert(s[n-1].hle_known && s[n-1].shim==(uintptr_t)shim && s[n-1].site==site && s[n-1].wait_known && s[n-1].wait_kind==LIFT_WAIT_SPIN);
 lift_wait_end(LIFT_WAIT_SLEEP,b);lift_wait_end(LIFT_WAIT_SPIN,a);
 assert(lift_wait_ns[LIFT_WAIT_SPIN] && !lift_wait_ns[LIFT_WAIT_SLEEP]);
 call->result.value=call->args[0]+7;call->result.fp_set=1;call->result.fp_bits=0x123456789abcdefULL;
}
int main(void){int key;assert(!pf_configure(1));assert(!pf_activate(&key,11));pf_event(PF_ROOT,0,0);pf_event(PF_ENTER,1,4096);
 LiftHleCall call={0};call.args[0]=12;host_shim_hit((void*)0x123,0x100000001ULL,&call);assert(call.result.value==19 && call.result.fp_set==1 && call.result.fp_bits==0x123456789abcdefULL);
 const PfSample*s;pf_sample_thread(++ticks,11);size_t n=pf_records(&s);assert(s[n-1].coverage==PF_VALID && !s[n-1].hle_known);
 LiftHleFrame stale;lift_hle_observer_enter(-1,0x456,0x200000001ULL,&stale);pf_event(PF_HLE_IN,0,0);lift_hle_observer_reset(-1);lift_hle_observer_leave(&stale);
 pf_sample_thread(++ticks,11);n=pf_records(&s);assert(s[n-1].coverage==PF_HLE && !s[n-1].hle_known);
 uint64_t generation=s[n-1].generation;pf_reset(&key);pf_sample_thread(++ticks,11);n=pf_records(&s);assert(s[n-1].generation>generation && !s[n-1].hle_known);
 puts("PASS actual host_shim_hit wrapper, actual nested wait scopes, integer and FP result ABI, restoration");}
