#include "lift_safe_dispatch.h"
#include "guest_context.h"
#include "lift_safe_adapters.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <setjmp.h>
struct State{uint64_t r[16];uint8_t v[32][16];uint64_t flags,fpcr,fpsr;}input,output;
uint64_t before_sp,after_sp,canary,request_target=0x1010;
extern void safe_test_run(void),test_owner(void),test_local(void);
static jmp_buf escaped;
static void escape(void*x){(void)x;lift_safe_unbind();longjmp(escaped,1);}
int main(int argc,char**argv){
 uint64_t host_fpcr,host_fpsr;__asm__ volatile("mrs %0,fpcr\n mrs %1,fpsr":"=r"(host_fpcr),"=r"(host_fpsr));
 extern void safe_smash(void*,const LiftSafeFrame*,unsigned);
 static const LiftSafeRow rows[]={{0x1000,0x1000,(uintptr_t)test_owner,1,1},{0x1010,0x1000,(uintptr_t)test_local,2,2}};
 static LiftSafeState state;assert(lift_safe_init(&state,rows,2,1));assert(lift_safe_register(&state,0));assert(lift_safe_set_profile(&state,safe_smash,0));assert(lift_safe_arm(&state));assert(lift_safe_bind(&state,0,escape,0));
 for(unsigned k=0;k<64;k++){
 memset(&input,0,sizeof input);memset(&output,0,sizeof output);for(unsigned j=0;j<16;j++)input.r[j]=0x123456789abc0000ull+k*31+j;input.r[4]=UINT64_MAX;
 for(unsigned j=0;j<32;j++)for(unsigned z=0;z<16;z++)input.v[j][z]=(uint8_t)(k+j*7+z);
 input.flags=(uint64_t)(k&15)<<28;input.fpcr=(uint64_t)(k&3)<<22;input.fpsr=(k&31)|((uint64_t)(k&1)<<27);
 LiftGuestContext*c=lift_guest_context_current();c->pf=k&1;c->af=(k>>1)&1;c->df=(k>>2)&1;
 safe_test_run();assert(memcmp(&input,&output,sizeof input)==0);assert(before_sp==after_sp && canary==0x1234);assert(c->pf==(k&1) && c->af==((k>>1)&1) && c->df==((k>>2)&1));
 }
 assert(atomic_load(&state.locals)==64 && atomic_load(&state.entries)==0);
 request_target=0x1011;if(!setjmp(escaped)){safe_test_run();assert(!"unresolved dispatch returned");}
 assert(atomic_load(&state.unwinding)==1 && lift_safe_poll(&state,0)==LIFT_SAFE_STOPPING);assert(lift_safe_abort_complete(&state));assert(!lift_safe_abort_complete(&state));
 assert(atomic_load(&state.fault_state)==2 && state.fault.target==0x1011 && state.fault.site==0x1008 && state.fault.gpr[4]==UINT64_MAX);assert(lift_safe_poll(&state,0)==LIFT_SAFE_QUIESCENT);
 uint64_t fpcr,fpsr;__asm__ volatile("mrs %0,fpcr\n mrs %1,fpsr":"=r"(fpcr),"=r"(fpsr));assert(fpcr==host_fpcr && fpsr==host_fpsr);if(argc>1){FILE*log=fopen(argv[1],"wb");assert(log);assert(lift_safe_terminal_publish(&state,log));assert(fclose(log)==0);}
 puts("PASS 64 local JMP contexts plus exact-RIP rejection with inaccessible numeric guest SP");return 0;
}
