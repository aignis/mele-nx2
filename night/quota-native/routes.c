#include <assert.h>
#include <stdint.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdio.h>
#include "lift_threads.c"


unsigned lift_fast_diag_block;extern int recomp_sample_enabled; extern unsigned long recomp_lookup_calls;
static _Atomic unsigned lookups;
extern uint64_t probe_call(uint64_t),probe_jump(uint64_t);
extern void target_a(void),target_b(void),host_target(void);
uint64_t lift_diag_block(uint64_t rip){lift_quota_tick();return rip;}
void recomp_note_target(uint64_t rip,unsigned long n){(void)rip;(void)n;}
static void *worker(void *arg){
 uintptr_t id=(uintptr_t)arg;lift_preemptive_mode=1;lift_quota_left=1;
 for(unsigned i=0;i<20000;i++){
  uint64_t rip=(i+id)&1?0x20:0x250270;
  uint64_t want=rip==0x20?111:222;
  assert(probe_call(rip)==want);assert(probe_jump(rip)==want);
 }
 assert(lift_quota_left==1);return 0;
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

void ctx_switch(ThreadCtx *a,ThreadCtx *b){abort();}
uint64_t call_guest_thread(uint64_t a,uint64_t b,uint64_t c,uint64_t d,uint64_t e){abort();}
