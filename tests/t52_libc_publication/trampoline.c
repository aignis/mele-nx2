#include "cases.h"
#include <stdint.h>
#include <string.h>
extern uintptr_t lift_fast_tbl[];extern uint64_t lift_fast_plt_base,lift_fast_tbl_count;
extern unsigned lift_fast_hle_enabled,lift_fast_trace_left,lift_fast_diag_block;
extern int *lift_fast_heap_stats_ptr;
extern uint64_t lift_fast_memcpy(uint8_t*,uint64_t,uint64_t,uint64_t),lift_fast_memmove(uint8_t*,uint64_t,uint64_t,uint64_t),lift_fast_memset(uint8_t*,uint64_t,uint64_t,uint64_t);
extern uint64_t test_enter_trampoline(uint8_t*,uint64_t,uint64_t,uint64_t,uint64_t);
uint64_t t52_trampoline_execute(T52Case*c){
 lift_fast_plt_base=0x1000;lift_fast_tbl_count=3;lift_fast_hle_enabled=!strcmp(c->route,"fast-plt");lift_fast_trace_left=lift_fast_diag_block=0;lift_fast_heap_stats_ptr=0;
 lift_fast_tbl[0]=(uintptr_t)lift_fast_memcpy;lift_fast_tbl[1]=(uintptr_t)lift_fast_memmove;lift_fast_tbl[2]=(uintptr_t)lift_fast_memset;
 uint64_t site=!strcmp(c->name,"memcpy")?0x1000:!strcmp(c->name,"memmove")?0x1010:0x1020;
 return test_enter_trampoline(guest,site,c->dst,c->src,c->n);
}
