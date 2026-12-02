#include <assert.h>
#include <stdint.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdio.h>
__thread unsigned lift_quota_left=100;
__thread unsigned char lift_host_main_context_v2[1024];
__thread void *lift_host_active_context_v2;
unsigned lift_fast_diag_block;extern int recomp_sample_enabled; extern unsigned long recomp_lookup_calls;
static _Atomic unsigned lookups;
extern uint64_t probe_call(uint64_t),probe_jump(uint64_t);
extern void target_a(void),target_b(void),host_target(void);
uint64_t lift_diag_block(uint64_t rip){lift_quota_left=100;return rip;}
void recomp_note_target(uint64_t rip,unsigned long n){(void)rip;(void)n;}
static void *worker(void *arg){
 uintptr_t id=(uintptr_t)arg;
 for(unsigned i=0;i<20000;i++){
  uint64_t rip=(i+id)&1?0x20:0x250270;
  uint64_t want=rip==0x20?111:222;
  assert(probe_call(rip)==want);assert(probe_jump(rip)==want);
 }
 return 0;
}
int main(int argc,char **argv){
 (void)argv;
 /* Miss below host threshold routes to external, preserving guest identity.
    Never execute arbitrary invalid host addresses. */
 const uint64_t invalid[]={0,1,0x333,0x3fffffff};
 for(unsigned i=0;i<4;i++){
  assert(probe_call(invalid[i])==invalid[i]);
  assert(probe_jump(invalid[i])==invalid[i]);
 }
 assert(probe_call((uintptr_t)host_target)==333);
 assert(probe_jump((uintptr_t)host_target)==333);
 recomp_sample_enabled=argc>1;
 pthread_t threads[4];
 for(uintptr_t i=0;i<4;i++)assert(!pthread_create(&threads[i],0,worker,(void*)i));
 for(unsigned i=0;i<4;i++)assert(!pthread_join(threads[i],0));
 assert(recomp_lookup_calls==(argc>1?160000:0));
 printf("ROUTES_PASS invalid=8 host=2 concurrent=160000 lookups=%lu\n",recomp_lookup_calls);
}
