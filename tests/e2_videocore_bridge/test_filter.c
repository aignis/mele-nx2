#include "lift_videocore_invalidate.h"
#include <assert.h>
#include <stdio.h>
int lift_vc_active;
static unsigned calls;
static uint64_t addr;static size_t len;
void lift_vc_invalidate_memory(uint64_t a,size_t n){calls++;addr=a;len=n;}
int main(void){
 lift_vc_active=1;
 lift_vc_invalidate_checked(0x3fffff,1);lift_vc_invalidate_checked(0x10001000,0x1000);lift_vc_invalidate_checked(0x3fffffff,1);lift_vc_invalidate_checked(0xe0000000,1);assert(!calls);
 lift_vc_invalidate_checked(0x3ffffffc,12);assert(calls==1 && addr==0x40000000 && len==8);
 lift_vc_invalidate_checked(0xdffffffc,12);assert(calls==2 && addr==0xdffffffc && len==4);
 lift_vc_invalidate_checked(0x40000008,8);assert(calls==3 && addr==0x40000008 && len==8);
 lift_vc_invalidate_checked(1,UINT64_MAX);assert(calls==4 && addr==0x40000000 && len==0xa0000000);
 lift_vc_invalidate_checked(0x40000000,0);assert(calls==4);
 lift_vc_active=0;lift_vc_invalidate_checked(0x40000000,8);assert(calls==4);puts("VC_FILTER_PASS");
}
