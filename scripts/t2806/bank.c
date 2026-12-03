#define _GNU_SOURCE
#include <stdint.h>
#include <assert.h>
#include <stdio.h>
#include <pthread.h>
#include <string.h>
#include "guest_context.h"
#include "hle_call.h"
unsigned lift_fast_hle_calls;
unsigned lift_fast_hle_enabled=1,lift_hle_limit,lift_fast_trace_left,lift_fast_diag_block;
int *lift_fast_heap_stats_ptr; uintptr_t lift_fast_tbl[1];uint64_t lift_fast_plt_base=0x1000,lift_fast_tbl_count=1;
_Thread_local LiftGuestContext lift_host_main_context_v2;
_Thread_local LiftGuestContext *lift_host_active_context_v2;
static _Thread_local LiftGuestContext alternate;
static _Thread_local uint8_t guest[4096];
static _Thread_local unsigned depth,slow,fp_return,nest,rebind,external_entry;
static _Thread_local uint64_t flags,expected_site,fast_value=42;
static uint64_t readcr(void){uint64_t v;__asm__ volatile("mrs %0,fpcr":"=r"(v));return v;}
static uint64_t readsr(void){uint64_t v;__asm__ volatile("mrs %0,fpsr":"=r"(v));return v;}
static void setfp(uint64_t c,uint64_t s){__asm__ volatile("msr fpcr,%0\nmsr fpsr,%1"::"r"(c),"r"(s):"memory");}
extern uint64_t test_enter_trampoline(uint8_t*,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t);
extern uint64_t test_enter_external(uint8_t*,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t);
static uint64_t invoke(void){return (external_entry?test_enter_external:test_enter_trampoline)(guest,expected_site,17,19,6,flags,fp_return?0x3ff0000000000000ULL:0x0101010101010101ULL);}
void lift_terminal_fast_enter(){}void lift_terminal_fast_leave(){}void lift_fast_count_local(){}
void host_shim_hit(uint64_t,uint64_t,LiftHleCall*);
void me1_dispatch_external_c(uint64_t shim,uint64_t rsp,LiftHleCall*call){assert(rsp==0x100);host_shim_hit(shim,rsp,call);}void lift_stub_common(){assert(0);}
__attribute__((aligned(16))) static uint64_t fast(uint8_t*g,uint64_t a,uint64_t b,uint64_t c){assert(g==guest&&a==17&&b==19&&c==6);return fast_value;}
void host_shim_hit(uint64_t shim,uint64_t site,LiftHleCall *call){
 uint64_t *f=(void*)call;assert(!((uintptr_t)call&15));assert(site==expected_site);assert(f[3]==6&&f[4]==19&&f[5]==17&&f[7]==0x100);
 assert(f[100]==flags&&f[104]==flags);slow++;
 if(nest&&!depth){depth++;assert(invoke()==12345);depth--;}
 if(rebind)lift_host_active_context_v2=&alternate;
 setfp(0x800000,0x10);
 call->result.value=12345;
 if(fp_return){call->result.fp_set=1;call->result.fp_bits=0x3ff0000000000000ULL;}
}
static void once(unsigned nf,unsigned cr){flags=(uint64_t)nf<<28;setfp((uint64_t)cr<<22,1);unsigned before=slow;uint64_t ret=invoke();assert(ret==12345&&slow==before+1+(nest?1:0));assert(readcr()==((uint64_t)cr<<22)&&readsr()==1);LiftGuestContext *ctx=lift_host_active_context_v2?lift_host_active_context_v2:&lift_host_main_context_v2;assert(ctx->arm_nzcv==flags&&ctx->cf==!(nf&2)&&ctx->zf==!!(nf&4)&&ctx->sf==!!(nf&8)&&ctx->of==!!(nf&1));}
static void *worker(void*a){expected_site=0x1000;for(unsigned n=0;n<16;n++)once(n,0);return 0;}
int main(int argc,char**argv){
 if(argc>1)goto extra;
 lift_fast_tbl[0]=(uintptr_t)fast;
 for(unsigned mode=0;mode<10;mode++)for(unsigned n=0;n<16;n++)for(unsigned cr=0;cr<4;cr++){
  lift_fast_hle_enabled=1;lift_hle_limit=lift_fast_trace_left=lift_fast_diag_block=0;int stats=0;lift_fast_heap_stats_ptr=0;expected_site=0x1000;lift_fast_tbl[0]=(uintptr_t)fast;fp_return=n&1;nest=0;rebind=n&1;
  if(mode==0)lift_fast_hle_enabled=0;if(mode==1)lift_hle_limit=1;if(mode==2)lift_fast_trace_left=1;if(mode==3)lift_fast_diag_block=1;if(mode==4){stats=1;lift_fast_heap_stats_ptr=&stats;}if(mode==5)expected_site=0xff0;if(mode==6)expected_site=0x1001;if(mode==7)expected_site=0x1010;if(mode==8)lift_fast_tbl[0]=0;if(mode==9){fast_value=UINT64_MAX;lift_fast_tbl[0]=(uintptr_t)fast|1;}
  once(n,cr);
 }
 lift_fast_heap_stats_ptr=0;lift_fast_hle_enabled=0;lift_hle_limit=lift_fast_trace_left=lift_fast_diag_block=0;expected_site=0x1000;fp_return=0;rebind=1;nest=1;
 for(unsigned n=0;n<16;n++)once(n,0);
 nest=0;pthread_t threads[8];for(unsigned t=0;t<8;t++)assert(!pthread_create(&threads[t],0,worker,0));for(unsigned t=0;t<8;t++)pthread_join(threads[t],0);
extra:;
 lift_fast_hle_enabled=1;lift_hle_limit=lift_fast_trace_left=lift_fast_diag_block=0;fp_return=nest=rebind=0;expected_site=0x1000;int zero=0;
 for(unsigned stats_case=0;stats_case<2;stats_case++){lift_fast_heap_stats_ptr=stats_case?&zero:0;
 lift_fast_tbl[0]=(uintptr_t)fast;for(unsigned n=0;n<16;n++){flags=(uint64_t)n<<28;fast_value=UINT64_MAX;assert(invoke()==UINT64_MAX);fast_value=42;assert(invoke()==42);lift_fast_tbl[0]=(uintptr_t)fast|1;assert(invoke()==42);lift_fast_tbl[0]=(uintptr_t)fast;}
 }
 lift_fast_heap_stats_ptr=0;external_entry=1;expected_site=0x100;rebind=1;for(unsigned n=0;n<16;n++)for(unsigned cr=0;cr<4;cr++){fp_return=n&1;once(n,cr);}
 puts("PASS full bank unless --extra; 64 external and 96 heap-stats NULL/zero fast cases; 640 guard/bounds/fallback x NZCV/FP cases; 16 nested+rebound contexts; 8 native threads x16 flags; 48 fast calls; GPR/SIMD/RSP+8/FP state canaries");
}

#include <stdlib.h>
void bank_fail(unsigned id){fprintf(stderr,"CANARY_FAIL=%u flags=%llx site=%llx slow=%u\n",id,(unsigned long long)flags,(unsigned long long)expected_site,slow);abort();}
