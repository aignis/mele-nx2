#define main previous_map_main
#include "../e2_fast_libc/import_map_test.c"
#undef main
#include "lift_cpu_budget.h"
#include <assert.h>
#include <string.h>
int main(void){assert(previous_map_main()==0);
 for(unsigned i=0;i<8;i++)arena[8+i]=(uint8_t)(i+1);
 typedef uint64_t (*Fn)(uint8_t *,uint64_t,uint64_t,uint64_t);
 Fn fn=(Fn)(lift_fast_tbl[0]&~(uintptr_t)3);assert(fn(arena,16,8,8)==16);assert(!memcmp(arena+16,arena+8,8));
#ifdef LIFT_CPU_BUDGET
 LiftCpuBudgetSnapshot v;assert(lift_cpu_budget_read(-1,&v)&&v.calls==1&&v.sampled_calls==1&&v.clock_reads==2);
#endif
 puts("CPU_BUDGET_REAL_FAST_MAP_TARGET_AND_RETURN_PASS");return 0;}
