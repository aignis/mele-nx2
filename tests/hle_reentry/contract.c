/* SPDX-License-Identifier: GPL-3.0-or-later */
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include "hle_call.h"
#include "guest_context.h"
#include "profiler.h"
#include "lift_hle_route.h"
#include "lift_terminal_runtime.h"
#include "import_map.h"
#define THREAD_MAX 1
#define LIFT_DIAG_PRINTF(...) ((void)0)
#define ROOT_RET UINT64_C(0x123456789abcdef0)
static unsigned char arena[1<<20] __attribute__((aligned(16)));
uint8_t *guest=arena;
static unsigned failures,depth,max_depth,outer_mode,crossings;
static const uint64_t *live_args[4];
static LiftGuestContext rebound;
static unsigned rebound_once;
unsigned lift_yield_quota=4096;
_Thread_local unsigned lift_quota_left __attribute__((visibility("hidden")))=4096;
_Thread_local unsigned lift_preemptive_mode,native_backoff_rounds,lift_native_spin_left;
static void native_progress(const char *event){(void)event;}
static void native_backoff(void){failures++;puts("UNEXPECTED_NATIVE_BACKOFF");}
void pf_event(unsigned k,uint64_t f,uintptr_t sp){(void)k;(void)f;(void)sp;}
void pf_activate(void *p,uint64_t t){(void)p;(void)t;}
void pf_reset(void *p){(void)p;}
unsigned long long lift_quota_yields,lift_quota_skipped_hle;
static int g_started=1,g_current_idx=-1;
static unsigned g_hle_depth[THREAD_MAX+1];
static int has_runnable_other(int slot){(void)slot;return 1;}
void me1_yield(void){failures++;puts("UNEXPECTED_QUOTA_YIELD");}
/* PRODUCTION_QUOTA_AND_DEPTH */
int me1_current_slot(void){return g_current_idx;}
void me1_thread_exit(uint64_t value){(void)value;abort();}
int me1_sema_delete(int id){(void)id;return 0;}
int lift_videoout_dispatch(const char*n,const uint64_t*a,uint64_t*r){(void)n;(void)a;(void)r;return 0;}
int lift_equeue_dispatch(const char*n,const uint64_t*a,uint64_t*r){(void)n;(void)a;(void)r;return 0;}
void lift_trace(const char*k,const char*n,uint64_t a,uint64_t b){(void)k;(void)n;(void)a;(void)b;}
void lift_trace_hle(const char*n,uint64_t s,const uint64_t*a,uint64_t r){(void)n;(void)s;(void)a;(void)r;}
void outer_shim(void){} void inner_shim(void){} void leaf_shim(void){}
typedef struct {uint64_t vaddr;uint32_t type;void(*fn)(void);const char *name;} import_slot;
const import_slot import_slots[]={{0x1000,0,outer_shim,"outer"},{0x10001000,0,inner_shim,"inner"},{0x20001000,0,leaf_shim,"leaf"}};
const unsigned import_slots_len=3;
typedef struct{const char*name;void*fn;} shim_entry;
const shim_entry shim_table[1]={{0}};const unsigned shim_table_len=0;
const Me1Import *me1_import_by_entry(uint64_t entry){(void)entry;return NULL;}
const char *me1_name_for(uint64_t entry){(void)entry;return NULL;}
extern uint64_t call_guest_cb(void*,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t);
extern void inner_guest(void),leaf_guest(void);
extern int bridge_probe(uint8_t*,uint64_t);
static void check(int ok,const char*what){if(!ok){failures++;printf("FAIL_%s depth=%u\n",what,depth);}}
static uint64_t fpcr(void){uint64_t x;__asm__ volatile("mrs %0,fpcr":"=r"(x));return x;}
static uint64_t fpsr(void){uint64_t x;__asm__ volatile("mrs %0,fpsr":"=r"(x));return x;}
uint64_t hle_dispatch_frame(const char *name,const uint64_t *a,LiftHleResult *out){
 unsigned index=depth++;crossings++;if(depth>max_depth)max_depth=depth;
 for(unsigned i=0;i<index;i++)check(live_args[i]!=a,"FRAME_ALIAS");
 live_args[index]=a;uint64_t original[38];memcpy(original,a,sizeof original);
 check(g_hle_depth[0]==depth,"HLE_DEPTH");
 uint64_t result=0;
 if(!strcmp(name,"outer") || !strcmp(name,"inner")){
  int outer=!strcmp(name,"outer");
  if(outer && !rebound_once++){
   rebound=*lift_guest_context_current();
   lift_guest_context_activate(&rebound);
  }
  uint64_t bits=outer?UINT64_C(0x400a000000000000):UINT64_C(0x4023000000000000);
  out->fp_set=outer?outer_mode:1;out->fp_bits=bits;
  unsigned selector=(unsigned)out->fp_set;
  __asm__ volatile("mov x16,#0x800000\n msr fpcr,x16\n mov x16,#0x81\n msr fpsr,x16":::"x16","cc");
  lift_quota_left=1; /* callback ticks must respect the enclosing HLE depth */
  uint64_t ret=call_guest_cb(outer?(void*)inner_guest:(void*)leaf_guest,(uint64_t)guest,a[18],(a[7]-1024u)&~15ull,outer?0x2222:0x3333,0,0);
  check(ret==(outer?0x6543u:0u),"NESTED_INTEGER");
  check(!memcmp(original,a,sizeof original),"ARGUMENT_OVERWRITE");
  check(out->fp_set==selector && out->fp_bits==bits,"FP_RETURN_ALIAS");
  check(fpcr()==0x800000 && fpsr()==0x81,"CALLBACK_FP_ENV");
  result=outer?ROOT_RET:0x6543u;
 } else {
  check(!strcmp(name,"leaf"),"RESOLVE");
  uint64_t integer=0;check(me1_math_dispatch_frame("sqrt",a,&integer,sizeof arena,out),"MATH_ROUTE");
  check(out->fp_set==1 && out->fp_bits==UINT64_C(0x4008000000000000),"LEAF_FP");
 }
 /* Deliberately dirty all vector lanes and caller GPRs before crossing back. */
 /* AGGRESSIVE_CLOBBER */
 depth--;return result;
}
int main(void){
 for(outer_mode=0;outer_mode<2;outer_mode++){
  unsigned char *ctx=(unsigned char*)lift_guest_context_current();ctx[0x9c]=ctx[0x9d]=ctx[0x9e]=1;
  int bad=bridge_probe(guest,0x80000);check(!bad,"ABI2_REGISTERS");
  ctx=(unsigned char*)lift_guest_context_current();
  check(ctx==(unsigned char*)&rebound,"ACTIVE_CONTEXT");
  check(ctx[0x9c]==1 && ctx[0x9d]==1 && ctx[0x9e]==1,"ABI2_PF_AF_DF");
  check(lift_guest_context_current()->arm_nzcv==UINT64_C(0xa0000000),"ABI2_NZCV");
  check(!depth && !g_hle_depth[0],"BALANCED_DEPTH");
 }
 check(max_depth==3 && crossings==6,"NESTING_COVERAGE");
 check(lift_quota_skipped_hle==4 && !lift_quota_yields,"QUOTA_GUARD");
 printf("REENTRY crossings=%u depth=%u skipped_hle=%llu failures=%u\n",crossings,max_depth,lift_quota_skipped_hle,failures);
 return failures?1:0;
}

/* Service/diagnostic fixtures; production dispatcher and context code remain real. */
void hle_resolve_route(const char *n,LiftHleRoute *r){(void)n;memset(r,0,sizeof *r);}
uint64_t hle_dispatch_route(const char *n,const uint64_t *a,LiftHleResult *o,const LiftHleRoute *r){(void)r;return hle_dispatch_frame(n,a,o);}
unsigned lift_videoout_resolve(const char *n){(void)n;return 0;}
unsigned lift_equeue_resolve(const char *n){(void)n;return 0;}
int lift_videoout_dispatch_op(unsigned op,const char *n,const uint64_t *a,uint64_t *r){(void)op;return lift_videoout_dispatch(n,a,r);}
int lift_equeue_dispatch_op(unsigned op,const char *n,const uint64_t *a,uint64_t *r){(void)op;return lift_equeue_dispatch(n,a,r);}
void lift_terminal_values(const char *e,uint64_t a,uint64_t b,uint64_t c,uint64_t d){(void)e;(void)a;(void)b;(void)c;(void)d;}
void lift_terminal_indirect(const char *e,uint64_t r,uint64_t f,uint64_t s,unsigned v,unsigned stop,const char *l){(void)e;(void)r;(void)f;(void)s;(void)v;(void)stop;(void)l;abort();}

void lift_stub_common(void){abort();} /* Unexpected production stub is fatal. */
