#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <pthread.h>
struct Capture { uint64_t x[31], nzcv, fpcr, fpsr; unsigned char q[32][16]; } captured;
uint64_t expected_lr, test_context[128];
/* Quota is per guest thread (lift_thread_state.h); the fast path must use the caller's copy. */
_Thread_local unsigned lift_quota_left=100;
unsigned lift_fast_diag_block,recomp_sample_enabled;
static unsigned long lookups,diag_calls;
#ifdef LIFT_INDIRECT_STATS
extern uint64_t recomp_indirect_hits;
#endif
extern void cache_call(uint64_t),cache_jump(uint64_t),cache_target(void),cache_target_alt(void);
uint64_t me1_diag_block(uint64_t x){diag_calls++;if(lift_quota_left>1)--lift_quota_left;else lift_quota_left=100;return x;}
void *recomp_lookup_guest(uint64_t rip){lookups++;if(rip==0x100)return (void *)cache_target;if(rip==0x1000100)return (void *)cache_target_alt;return 0;}
void _recomp_dispatch_external(void){assert(0);}
static void inspect(uint64_t rip){
 assert(captured.x[0]==rip);
 for(unsigned i=1;i<30;i++)if(i!=16)assert(captured.x[i]==i*101u);
 assert(captured.x[16]==(uint64_t)(uintptr_t)(rip==0x100 ? cache_target : cache_target_alt));
 assert(captured.x[30]==expected_lr);
 assert(captured.nzcv==0xa0000000 && captured.fpcr==0x400000 && captured.fpsr==0x10);
 for(unsigned q=0;q<32;q++)for(unsigned b=0;b<16;b++)assert(captured.q[q][b]==q+1);
}
static unsigned other_quota_after;static unsigned long other_lookups;
static void *other_thread(void *arg){(void)arg;unsigned long before=lookups;cache_call(0x100);inspect(0x100);other_lookups=lookups-before;other_quota_after=lift_quota_left;return 0;}
int main(void){
 cache_call(0x100);assert(lookups==1 && diag_calls==1 && lift_quota_left==99);
 cache_call(0x100);inspect(0x100);assert(lookups==1 && diag_calls==1 && lift_quota_left==98);
 cache_jump(0x100);inspect(0x100);assert(lookups==1 && lift_quota_left==97);
 cache_call(0x1000100);assert(lookups==2 && lift_quota_left==96);
 cache_call(0x1000100);inspect(0x1000100);assert(lookups==2 && lift_quota_left==95);
 cache_call(0x100);assert(lookups==3 && lift_quota_left==94);
 lift_quota_left=1;cache_call(0x100);assert(lookups==4 && lift_quota_left==100);
 recomp_sample_enabled=1;cache_call(0x100);assert(lookups==5 && lift_quota_left==99);
 recomp_sample_enabled=0;lift_fast_diag_block=1;cache_call(0x100);assert(lookups==6 && lift_quota_left==98);
 lift_fast_diag_block=0;lift_quota_left=0;cache_call(0x100);assert(lookups==7 && lift_quota_left==100);
#ifdef LIFT_INDIRECT_STATS
 assert(recomp_indirect_hits==3);
#endif
 /* TLS: a hit on another thread consumes that thread's quota only (sequential, joined). */
 lift_quota_left=50;pthread_t t;assert(!pthread_create(&t,0,other_thread,0));assert(!pthread_join(t,0));
 assert(other_lookups==0 && other_quota_after==99 && lift_quota_left==50);
 puts("INDIRECT_CACHE_TLS_QUOTA_PASS");
 puts("INDIRECT_CACHE_CONTRACT_PASS");return 0;
}
