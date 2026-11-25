#include "api.h"
#include <stdint.h>
extern uintptr_t lift_fast_tbl[];extern uint64_t lift_fast_plt_base,lift_fast_tbl_count;
extern unsigned lift_fast_hle_enabled,lift_fast_trace_left,lift_fast_diag_block;
extern int *lift_fast_heap_stats_ptr;
extern uint64_t test_enter_trampoline(uint8_t*,uint64_t,uint64_t,uint64_t,uint64_t);
uint64_t t55_trampoline_execute(T55Case*c){
 lift_fast_plt_base=0x1000;lift_fast_tbl_count=9;lift_fast_hle_enabled=1;lift_fast_trace_left=lift_fast_diag_block=0;lift_fast_heap_stats_ptr=0;
 for(unsigned i=0;i<9;i++)lift_fast_tbl[i]=0; /* No fast string/tokenizer provider exists. */
 T55Step*s=c->steps+c->index;return test_enter_trampoline(guest,t55_site(c->name),s->args[5],s->args[4],s->args[3]);
}
