
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
struct Capture {uint64_t x[31],nzcv,fpcr,fpsr;unsigned char q[32][16];} captured;
uint64_t expected_lr,test_context[128],expected_sp,captured_sp,seed_regs[31],flag_seed,rejected;
unsigned lift_fast_diag_block,recomp_sample_enabled;
_Thread_local unsigned lift_preemptive_mode,lift_quota_left;
extern uint64_t recomp_indirect_packed_cache[4096];
extern char _start;extern void cache_target(void),cache_call(uint64_t),cache_jump(uint64_t);
uint64_t recomp_lookup_guest(uint64_t x){abort();}
uint64_t lift_diag_block(uint64_t x){abort();}
void _recomp_dispatch_external(void){abort();}
static uint64_t rng=0x9e3779b97f4a7c15ULL;
static uint64_t random64(void){rng^=rng<<13;rng^=rng>>7;rng^=rng<<17;return rng;}
int main(void){
 uint64_t row=((uint64_t)((uintptr_t)cache_target-(uintptr_t)&_start)<<32)|0x20;
 assert((uintptr_t)cache_target>(uintptr_t)&_start && (uintptr_t)cache_target-(uintptr_t)&_start<UINT32_MAX);
 unsigned cases=0;
 for(unsigned seed=0;seed<8;seed++)for(unsigned flag=0;flag<16;flag++)for(unsigned branch=0;branch<2;branch++)for(unsigned kind=0;kind<13;kind++){
  for(unsigned i=0;i<31;i++)seed_regs[i]=random64();flag_seed=(uint64_t)flag<<28;
  memset(recomp_indirect_packed_cache,0,32768);recomp_indirect_packed_cache[32]=row;
  lift_fast_diag_block=kind==1;recomp_sample_enabled=kind==2;lift_preemptive_mode=kind==7;lift_quota_left=kind==5?0:kind==6?1:kind==8?UINT32_MAX:2;
  uint64_t target=kind==4?0x100000020ULL:kind==10?0:0x20; // same low32/hash bucket; must reject full-width mismatch
  if(kind==3)recomp_indirect_packed_cache[32]=row^1;
  if(kind==4){unsigned h=(target^(target>>12))&4095;recomp_indirect_packed_cache[h]=row;}
  if(kind==0)recomp_indirect_packed_cache[32]=0x20; // zero offset rejection
  if(kind==9){recomp_indirect_packed_cache[32]=row^1;recomp_indirect_packed_cache[2048+32]=row;}
  if(kind==10){recomp_indirect_packed_cache[0]=0;recomp_indirect_packed_cache[2048]=(row&~0xffffffffULL);}
  if(kind==11){recomp_indirect_packed_cache[32]=0x20;recomp_indirect_packed_cache[2048+32]=row;}
  if(kind==12){recomp_indirect_packed_cache[32]=row^1;recomp_indirect_packed_cache[2048+32]=row^2;}
  rejected=0;memset(&captured,0,sizeof captured);
  uintptr_t before,after;asm volatile("mov %0,sp":"=r"(before));
  if(branch)cache_jump(target);else cache_call(target);
  asm volatile("mov %0,sp":"=r"(after));
  assert(before==after && captured_sp==expected_sp && !(captured_sp&15));
  assert(captured.x[0]==target && captured.x[30]==expected_lr);
  for(unsigned i=1;i<30;i++)if(i!=16)assert(captured.x[i]==seed_regs[i]);
  assert(captured.nzcv==flag_seed && captured.fpcr==0x400000 && captured.fpsr==0x10);
  for(unsigned q=0;q<32;q++)for(unsigned b=0;b<16;b++)assert(captured.q[q][b]==q+1);
  int miss=kind<7||kind==12;assert(rejected==(uint64_t)miss);
  if(!miss)assert(captured.x[16]==(uintptr_t)cache_target);
  assert(lift_quota_left==(kind==5?0:kind==6?1:kind==7?2:kind==8?UINT32_MAX-1:kind>=9&&kind<=11?1:2));
  cases++;
 }
 printf("BOUNDARY_FULL_ABI_SP_PASS cases=%u seeds=8 NZCV=16 call+jump routes=13 primary/secondary/invalid/two-miss\n",cases);
}
