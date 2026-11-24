#include "lift_videocore_abi.h"
#include "lift_sync.h"
extern int lift_videoout_port_ok(int32_t);
#include <assert.h>
#include <stdio.h>
int lift_vc_active=1;
unsigned vc_register_calls;
int lift_vc_register_buffers(uint32_t start,uint32_t count,const uint64_t *a,const LiftVcBufferAttr *p) {
 lift_sync_assert_unlocked(); assert(lift_videoout_port_ok(1));
 if(!vc_register_calls) { assert(start==0 && count==2 && a[0]==0xb520000 && a[1]==0xb520000+1920ull*1080*4); assert(p->width==1920 && p->height==1080); }
 else { assert(count==1 && start==vc_register_calls-1 && a[0]==0xb520000+start*1920ull*1080*4); assert(p->width==1280 && p->height==720); }
 assert(p->pixel_format==0x80000000u && p->tiling_mode==0 && p->pitch==1920);
 vc_register_calls++; puts("VC_REGISTER_BUFFERS_PASS"); return -7;
}
