#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <assert.h>
uint8_t *guest;
unsigned hle_guard_hits;
const char *lift_last_shim;
int lift_arena_map(void){return 0;}
long lift_arena_load_image(const char*p){(void)p;return 0;}
void lift_arena_init_state(void){}
void me1_threads_init(uint64_t);int me1_thread_create(uint64_t,uint64_t);void me1_switch_to(int);void me1_yield(void);int me1_thread_join(int);int me1_current_slot(void);
uint64_t lift_fast_threadid(uint8_t*,uint64_t,uint64_t,uint64_t),lift_fast_timecounter(uint8_t*,uint64_t,uint64_t,uint64_t);
static unsigned ran[2];
uintptr_t lift_fast_tbl[2];uint64_t lift_fast_plt_base=0x1000,lift_fast_tbl_count=2;
unsigned lift_fast_hle_enabled=1,lift_fast_hle_calls,lift_fast_diag_block,lift_fast_trace_left,lift_hle_limit;
int *lift_fast_heap_stats_ptr;
extern uint64_t shim_ret;
void host_shim_hit(void *shim,uint64_t site){(void)shim;(void)site;abort();}
void me1_dispatch_external_c(void){}
void lift_stub_hit(const char *name){(void)name;abort();}
uint64_t test_enter_trampoline(uint8_t *,uint64_t,uint64_t,uint64_t,uint64_t);
static uint64_t worker(uint64_t who){
 uint64_t expected=0x100u+(uint64_t)me1_current_slot(),last=0;
 for(unsigned i=0;i<130;i++) { assert(test_enter_trampoline(guest,0x1000,0,0,0)==expected);uint64_t t=test_enter_trampoline(guest,0x1010,0,0,0);assert(t>=last && t!=UINT64_MAX);last=t;ran[who-1]++; }
 return 0;
}
void *recomp_lookup_guest(uint64_t rip){(void)rip;return (void*)worker;}
uint64_t call_guest_thread(uint64_t fn,uint64_t b,uint64_t sp,uint64_t fs,uint64_t arg){(void)b;(void)sp;(void)fs;return ((uint64_t(*)(uint64_t))(uintptr_t)fn)(arg);}
int main(void){lift_fast_tbl[0]=(uintptr_t)lift_fast_threadid|1;lift_fast_tbl[1]=(uintptr_t)lift_fast_timecounter|1;guest=calloc(1,65536);assert(guest);me1_threads_init(0x1000);assert(lift_fast_threadid(guest,0,0,0)==0xff);
 int a=me1_thread_create(1,1),b=me1_thread_create(2,2);assert(a>=0 && b>=0 && a!=b);me1_switch_to(a);
 for(unsigned i=0;i<20;i++)me1_yield();me1_thread_join(a);me1_thread_join(b);
 assert(ran[0]==130 && ran[1]==130 && lift_fast_threadid(guest,0,0,0)==0xff);puts("E2_TIER2_FIBERS_PASS");return 0;}
