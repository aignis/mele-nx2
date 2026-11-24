#include "lift_sync.h"
#include <assert.h>
#include <stdio.h>
int me1_current_slot(void){return 0;}
int main(void){uint64_t a[19]={0};LiftWgFrame outer,inner;LiftWgSnapshot x;a[6]=0x160;lift_wg_enter("outer",a,0x80,&outer);assert(lift_wg_read(0,&x) && x.rbp==0x160 && x.active==1);a[6]=0x180;lift_wg_enter("inner",a,0x90,&inner);assert(lift_wg_read(0,&x) && x.rbp==0x180 && x.active==2);lift_wg_leave(&inner);assert(lift_wg_read(0,&x) && x.rbp==0x160 && x.active==1);lift_wg_leave(&outer);assert(lift_wg_read(0,&x) && x.active==0);puts("OWNER_RBP_NESTED_RECORD_PASS");}
