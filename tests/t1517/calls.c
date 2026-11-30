#include "lift_safe_dispatch.h"
#include "guest_context.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
struct State{uint64_t r[16];uint8_t v[32][16];uint64_t flags,fpcr,fpsr;}input,output;
uint64_t before_sp,after_sp,canary,request_target,mode,final_gsp;
static _Alignas(16) uint64_t stack[512];
extern void safe_test_run(void),test_owner(void),test_local(void),test_entry(void),test_veneer(void);
static void unexpected(void*x){(void)x;abort();}
int main(void){
 extern void safe_smash(void*,const LiftSafeFrame*,unsigned);
 static const LiftSafeRow rows[]={{0x1000,0x1000,(uintptr_t)test_owner,1,1},{0x1010,0x1000,(uintptr_t)test_local,2,2},{0x1020,0x1000,(uintptr_t)test_veneer,3,3},{0x2000,0x2000,(uintptr_t)test_entry,1,1}};
 LiftSafeState state;assert(lift_safe_init(&state,rows,4,1));assert(lift_safe_register(&state,0));assert(lift_safe_set_profile(&state,safe_smash,0));assert(lift_safe_arm(&state));assert(lift_safe_bind(&state,0,unexpected,0));unsigned cases=0;
 for(mode=0;mode<5;mode++)for(unsigned k=0;k<32;k++){
 memset(stack,0xa5,sizeof stack);memset(&input,0,sizeof input);memset(&output,0,sizeof output);for(unsigned j=0;j<16;j++)input.r[j]=0x123456789abc0000ull+k*31+j;input.r[4]=(uintptr_t)(stack+400);*(uint64_t*)input.r[4]=0x3000;input.r[3]=4;
 for(unsigned j=0;j<32;j++)for(unsigned z=0;z<16;z++)input.v[j][z]=(uint8_t)(k+j*7+z);
 input.flags=(uint64_t)(k&15)<<28;input.fpcr=(uint64_t)(k&3)<<22;input.fpsr=(k&31)|((uint64_t)(k&1)<<27);request_target=mode==2?0x1020:0x2000;
 LiftGuestContext*c=lift_guest_context_current();c->pf=k&1;c->af=(k>>1)&1;c->df=(k>>2)&1;
 struct State expected=input;unsigned entries=mode==0?0:mode==4?4:1;
 expected.r[0]+=17*entries;if(mode==4)expected.r[3]=0;if(entries&1)for(unsigned z=0;z<16;z++)expected.v[0][z]^=input.v[1][z];if(entries){expected.flags=0x90000000;expected.fpcr=0x800000;expected.fpsr=0x800001f;}
 safe_test_run();if(memcmp(&expected,&output,sizeof output)){fprintf(stderr,"mismatch mode=%llu k=%u\n",(unsigned long long)mode,k);for(size_t i=0;i<sizeof output;i++)if(((unsigned char*)&expected)[i]!=((unsigned char*)&output)[i])fprintf(stderr," %zu:%02x/%02x",i,((unsigned char*)&expected)[i],((unsigned char*)&output)[i]);abort();}
 assert(final_gsp==input.r[4]+8 && *(uint64_t*)input.r[4]==0x3000 && canary==0x1234);if(mode==1 || mode==2 || mode==4)assert(*(uint64_t*)(input.r[4]-8)==0x100c);if(mode!=3)assert(before_sp==after_sp);assert(c->pf==(k&1) && c->af==((k>>1)&1) && c->df==((k>>2)&1));cases++;
 }
 assert(atomic_load(&state.locals)==32 && atomic_load(&state.veneers)==32 && atomic_load(&state.entries)==192);lift_safe_unbind();printf("PASS %u real CALL/JMP/RET/typed-veneer/recursive bridge cases, all GPR/SIMD/flags/FP and guest/native stack effects\n",cases);return 0;
}
