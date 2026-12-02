#include <stdint.h>
#include <assert.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
unsigned lift_fast_hle_enabled=1,lift_hle_limit,lift_fast_trace_left,lift_fast_diag_block;
int *lift_fast_heap_stats_ptr;
uintptr_t lift_fast_tbl[1]; uint64_t lift_fast_plt_base=0x1000,lift_fast_tbl_count=1;
static _Thread_local unsigned enters,leaves,counts;
static _Thread_local unsigned char guest[4096];
void lift_terminal_fast_enter(uint64_t s,uint64_t r,uint64_t a){assert(s==0x1000&&a==17);enters++;}
void lift_terminal_fast_leave(uint64_t r){assert(r==42);leaves++;}
void lift_fast_count_local(void){counts++;}
void host_shim_hit(void){abort();} void me1_dispatch_external_c(void){abort();}
void _recomp_guest_context_v2(void){abort();} void lift_stub_common(void){abort();}
__attribute__((aligned(16))) static uint64_t fast(unsigned char*g,uint64_t a,uint64_t b,uint64_t c){assert(g==guest&&a==17&&b==19&&c==6);return a+b+c;}
extern uint64_t test_enter_trampoline(unsigned char*,uint64_t,uint64_t,uint64_t,uint64_t);
static void *worker(void*a){assert(!enters&&!leaves&&!counts);
 for(int i=0;i<1000;i++)assert(test_enter_trampoline(guest,0x1000,17,19,6)==42);
#ifdef LIFT_CALL_DIAGNOSTICS
 assert(enters==1000&&leaves==1000&&counts==1000);
#else
 assert(!enters&&!leaves&&!counts);
#endif
 return 0;
}
int main(void){lift_fast_tbl[0]=(uintptr_t)fast;for(int round=0;round<4;round++){pthread_t t[8];for(int i=0;i<8;i++)assert(!pthread_create(t+i,0,worker,0));for(int i=0;i<8;i++)pthread_join(t[i],0);}puts("PASS fast ASM 32000 calls; native TLS lifecycle; terminal off/on");}
