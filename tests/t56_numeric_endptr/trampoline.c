#include "api.h"
#include <stdint.h>
extern uintptr_t lift_fast_tbl[];extern uint64_t lift_fast_plt_base,lift_fast_tbl_count;
extern unsigned lift_fast_hle_enabled,lift_fast_trace_left,lift_fast_diag_block;
extern int *lift_fast_heap_stats_ptr;
extern uint64_t t56_enter_trampoline(uint8_t*,uint64_t,uint64_t,uint64_t,uint64_t,LiftHleResult*);
uint64_t t56_trampoline_execute(T56Case*c){
 lift_fast_plt_base=0x1000;lift_fast_tbl_count=10;lift_fast_hle_enabled=1;lift_fast_trace_left=lift_fast_diag_block=0;lift_fast_heap_stats_ptr=0;
 for(unsigned i=0;i<10;i++)lift_fast_tbl[i]=0;
 c->result.fp_set=c->floating;
 return t56_enter_trampoline(guest,t56_site(c->name),c->args[5],c->args[4],c->args[3],&c->result);
}
