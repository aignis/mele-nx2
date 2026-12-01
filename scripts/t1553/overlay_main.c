#include "partial-mode.h"
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
extern const LiftSafeRow __lift_safe_rows_v2_begin[],__lift_safe_rows_v2_end[];
int lift_partial_terminal_sink(void *p,const LiftSafeFrame *f){(void)p;(void)f;return 0;}
void _recomp_indirect_call(void){assert(0);}
void _recomp_indirect_jump(void){assert(0);}
void *recomp_lookup_guest(uint64_t x){(void)x;return 0;}
const unsigned import_slots_len=0,shim_table_len=0;
const uint64_t import_slots[4]={0},shim_table[2]={0};
extern void overlay_run(void);
int main(void){
 assert(__lift_safe_rows_v2_end-__lift_safe_rows_v2_begin==1);
 assert(__lift_safe_rows_v2_begin[0].rip==0x1010 && __lift_safe_rows_v2_begin[0].kind==2);
 LiftSafeState fake;LiftSafeRow copy=__lift_safe_rows_v2_begin[0];assert(!lift_safe_init(&fake,&copy,1,0));
 #ifdef EXPECT_INVALID
 assert(!lift_partial_start_linked());puts("PASS invalid linked v2 metadata rejected");return 0;
#endif
 assert(lift_partial_start_linked());assert(lift_partial_enter());
 for(int i=0;i<4096;i++)overlay_run();
 lift_partial_leave();puts("PASS exact overlay, linked RO metadata, rejected mutable copy, 4096 continuations");
}
