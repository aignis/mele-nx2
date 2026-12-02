#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
struct Capture { uint64_t x[31], nzcv, fpcr, fpsr; unsigned char q[32][16]; } captured;
uint64_t expected_lr, test_context[128];
__thread unsigned lift_quota_left=100;unsigned lift_fast_diag_block;extern int recomp_sample_enabled;
extern unsigned long recomp_lookup_calls;
#define lookups recomp_lookup_calls
static unsigned long diag_calls;
#ifdef LIFT_INDIRECT_STATS
extern uint64_t recomp_indirect_hits,recomp_indirect_slow;
#endif
extern void _fn_0x20(void),_fn_0x250270(void);
extern void cache_call(uint64_t),cache_jump(uint64_t),cache_target(void),cache_target_alt(void);
uint64_t lift_diag_block(uint64_t x){diag_calls++;if(lift_quota_left>1)--lift_quota_left;else lift_quota_left=100;return x;}
void recomp_note_target(uint64_t rip,unsigned long n){assert(n==65536);cache_jump(0x20);(void)rip;}
void _recomp_dispatch_external(void){assert(0);}
static void inspect(uint64_t rip){
 assert(captured.x[0]==rip);
 for(unsigned i=1;i<30;i++)if(i!=16)assert(captured.x[i]==i*101u);
 assert(captured.x[16]==(uint64_t)(uintptr_t)(rip==0x20 ? _fn_0x20 : _fn_0x250270));
 assert(captured.x[30]==expected_lr);
 assert(captured.nzcv==0x50000000 && captured.fpcr==0x400000 && captured.fpsr==0x10);
 for(unsigned q=0;q<32;q++)for(unsigned b=0;b<16;b++)assert(captured.q[q][b]==q+1);
}
int main(void){
 cache_call(0x20);assert(lookups==0 && diag_calls==0 && lift_quota_left==99);
 cache_call(0x20);inspect(0x20);assert(lookups==0 && diag_calls==0 && lift_quota_left==98);
 cache_jump(0x20);inspect(0x20);assert(lookups==0 && lift_quota_left==97);
 cache_call(0x250270);assert(lookups==0 && lift_quota_left==96);
 cache_call(0x250270);inspect(0x250270);assert(lookups==0 && lift_quota_left==95);
 cache_call(0x20);assert(lookups==0 && lift_quota_left==94);
 lift_quota_left=1;cache_call(0x20);assert(lookups==0 && lift_quota_left==100);
 recomp_sample_enabled=1;cache_call(0x20);assert(lookups==1 && lift_quota_left==99);
 recomp_sample_enabled=0;lift_fast_diag_block=1;cache_call(0x20);assert(lookups==1 && lift_quota_left==98);
 lift_fast_diag_block=0;lift_quota_left=0;cache_call(0x20);assert(lookups==1 && lift_quota_left==100);
#ifdef LIFT_INDIRECT_STATS
 assert(recomp_indirect_hits==3);assert(recomp_indirect_slow==7);assert(recomp_lookup_calls==7);
#endif
 recomp_lookup_calls=65535;recomp_sample_enabled=1;cache_call(0x20);assert(recomp_lookup_calls==65537 && diag_calls==6);

 recomp_sample_enabled=0;lift_fast_diag_block=0;
 extern uint64_t recomp_indirect_cache[];
 uint64_t *entry=recomp_indirect_cache+((0x20^(0x20>>12))&4095)*4;
 const uint64_t sequences[]={1,3,UINT64_MAX,UINT64_MAX-1,0,2};
 for(unsigned i=0;i<6;i++){
  entry[0]=i&1?0x250270:0x20;entry[1]=0;entry[2]=sequences[i];
  unsigned long olddiag=diag_calls;lift_quota_left=2;cache_call(0x20);inspect(0x20);
  assert(lift_quota_left==1 && diag_calls==olddiag);
  lift_quota_left=UINT32_MAX;cache_jump(0x20);inspect(0x20);
  assert(lift_quota_left==UINT32_MAX-1 && diag_calls==olddiag);
 }
 puts("INDIRECT_CACHE_CONTRACT_PASS");return 0;
}
