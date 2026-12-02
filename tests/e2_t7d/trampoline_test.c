#include <stdint.h>
int me1_current_slot(void){return -1;}
void me1_time_yield(unsigned long long v){(void)v;}
void lift_hle_enter(void){}
void lift_hle_leave(void){}
#include <stdio.h>
#include <string.h>
uintptr_t lift_fast_tbl[4]; uint64_t lift_fast_plt_base=0x1000,lift_fast_tbl_count=4;
extern uint64_t lift_fast_memcmp(uint8_t *,uint64_t,uint64_t,uint64_t);
unsigned lift_fast_hle_enabled=1,lift_fast_hle_calls,lift_fast_diag_block,lift_fast_trace_left,lift_hle_limit;
int *lift_fast_heap_stats_ptr;
extern uint64_t shim_ret;
static unsigned slow_count; static uint64_t seen_site;
void host_shim_hit(void *shim,uint64_t site){(void)shim;seen_site=site;slow_count++;shim_ret=0x123;}
void me1_dispatch_external_c(void){}
void lift_stub_hit(const char *name){(void)name;}
uint64_t test_enter_trampoline(uint8_t *,uint64_t,uint64_t,uint64_t,uint64_t);
uint64_t lift_fast_memset(uint8_t *,uint64_t,uint64_t,uint64_t);
static uint64_t simd_clobber(uint8_t *g,uint64_t a,uint64_t b,uint64_t c){(void)g;(void)a;(void)b;(void)c;__asm__ volatile("movi v0.16b,#0xee\n\tmovi v7.16b,#0xdd" ::: "v0","v7");return 77;}
static uint64_t fallback(uint8_t *g,uint64_t a,uint64_t b,uint64_t c){(void)g;(void)a;(void)b;(void)c;return UINT64_MAX;}
#define CHECK(x) do { if(!(x)){printf("FAIL %d\n",__LINE__);return 1;} }while(0)
unsigned hle_guard_hits;
int main(void){uint8_t guest[4096]={0}; int stats=0; lift_fast_heap_stats_ptr=&stats;
 lift_fast_tbl[0]=(uintptr_t)lift_fast_memset; lift_fast_tbl[1]=(uintptr_t)fallback|1;
 CHECK(test_enter_trampoline(guest,0x1000,0x20,0xa5,4)==0x20);CHECK(guest[0x20]==0xa5 && lift_fast_hle_calls==1 && !slow_count);
 CHECK(test_enter_trampoline(guest,0x1010,0,0,0)==0x123);CHECK(slow_count==1 && seen_site==0x1010 && lift_fast_hle_calls==1);
 guest[0x40]=0xff;guest[0x50]=1;lift_fast_tbl[2]=(uintptr_t)lift_fast_memcmp;
 CHECK(test_enter_trampoline(guest,0x1020,0x40,0x50,1)==254);CHECK(lift_fast_hle_calls==2);
 lift_fast_tbl[3]=(uintptr_t)simd_clobber;CHECK(test_enter_trampoline(guest,0x1030,0,0,0)==77);CHECK(lift_fast_hle_calls==3);
 lift_fast_hle_enabled=0;CHECK(test_enter_trampoline(guest,0x1000,0x20,0,1)==0x123);lift_fast_hle_enabled=1;
 lift_fast_trace_left=1;CHECK(test_enter_trampoline(guest,0x1000,0x20,0,1)==0x123);lift_fast_trace_left=0;
 lift_hle_limit=1;CHECK(test_enter_trampoline(guest,0x1000,0x20,0,1)==0x123);lift_hle_limit=0;
 lift_fast_diag_block=1;CHECK(test_enter_trampoline(guest,0x1000,0x20,0,1)==0x123);lift_fast_diag_block=0;
 stats=1;CHECK(test_enter_trampoline(guest,0x1000,0x20,0,1)==0x123);stats=0;
 CHECK(test_enter_trampoline(guest,0x1001,0x20,0,1)==0x123);
 CHECK(test_enter_trampoline(guest,0x1040,0x20,0,1)==0x123);
 puts("E2_TIER2_TRAMPOLINE_PASS");return 0;}
