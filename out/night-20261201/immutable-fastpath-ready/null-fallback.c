#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
struct Capture { uint64_t x[31], nzcv, fpcr, fpsr; unsigned char q[32][16]; } captured;
uint64_t expected_lr, test_context[128];
__thread unsigned lift_quota_left=100;unsigned lift_fast_diag_block;int recomp_sample_enabled;
unsigned long recomp_lookup_calls;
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
 for(unsigned i=8;i<30;i++)if(i!=16 && i!=17 && i!=18)assert(captured.x[i]==i*101u);
 assert(captured.x[16]==(uint64_t)(uintptr_t)(rip==0x20 ? _fn_0x20 : _fn_0x250270));
 assert(captured.x[30]==expected_lr || ((uint32_t*)(uintptr_t)captured.x[30])[-1]==0xd63f0200u);
 assert(captured.nzcv==0xa0000000 && captured.fpcr==0x400000 && captured.fpsr==0x10);
 for(unsigned q=0;q<32;q++)for(unsigned b=0;b<16;b++)assert(captured.q[q][b]==q+1);
}

#include <stdint.h>
typedef struct{uint64_t key;void(*fn)(void);} Row;
const Row recomp_dispatch_rows[]={{0x20,0}};
const uint32_t recomp_dispatch_index[262144]={[203708]=1};

void *recomp_lookup_guest(uint64_t rip){assert(rip==0x20);recomp_lookup_calls++;return _fn_0x20;}
extern uint64_t recomp_indirect_cache[];
int main(void){
 for(unsigned mode=0;mode<2;mode++)for(unsigned state=0;state<3;state++){
  memset(recomp_indirect_cache,0,131072);
  uint64_t *e=recomp_indirect_cache+((0x20^(0x20>>12))&4095)*4;
  if(state==1)e[2]=1;
  if(state==2){e[0]=0x20;e[1]=0;e[2]=2;}
  lift_quota_left=100;unsigned long d=diag_calls,l=recomp_lookup_calls;
  if(mode)cache_jump(0x20);else cache_call(0x20);
  inspect(0x20);if(mode)assert(captured.x[30]==expected_lr);else assert(((uint32_t*)(uintptr_t)captured.x[30])[-1]==0xd63f0200u);assert(diag_calls==d+1 && recomp_lookup_calls==l+1 && lift_quota_left==99);
 }
 puts("NULL_FN_ORIGINAL_CALL_JMP_FALLBACK_ABI_PASS_6");return 0;
}
