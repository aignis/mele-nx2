/* SPDX-License-Identifier: MIT */
#include "lift_videocore_bridge.h"
#include "lift_render_job.h"
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

static unsigned char guest[8192];
static unsigned expected_count, submitted, presented;
static uint64_t want_d[8], want_c[8];
static void put64(size_t off,uint64_t value){memcpy(guest+off,&value,8);}
static void put32(size_t off,uint32_t value){memcpy(guest+off,&value,4);}
int lift_vc_init(void *w,uint32_t x,uint32_t y,void *g,size_t n){(void)w;(void)x;(void)y;(void)g;(void)n;return 0;}
int lift_vc_register_buffers(uint32_t s,uint32_t n,const uint64_t *a,const LiftVcBufferAttr *b){(void)s;(void)n;(void)a;(void)b;return 0;}
int lift_vc_submit_gfx(const LiftVcSpan *d,uint32_t nd,const LiftVcSpan *c,uint32_t nc){
    assert(nd==expected_count && nc==nd);
    for(unsigned i=0;i<nd;i++) {
        assert(d[i].guest_addr==want_d[i] && d[i].words && d[i].dwords==1);
        assert(d[i].words[0]==0xd0000000u+i);
        assert(c[i].guest_addr==want_c[i]);
        if(want_c[i]) assert(c[i].words && c[i].dwords==1 && c[i].words[0]==0xc0000000u+i);
        else assert(!c[i].words && !c[i].dwords);
    }
    ++submitted;return 0;
}
int lift_vc_present(uint32_t index,uint64_t arg){assert(index==2 && arg==99);++presented;return 0;}
void lift_vc_invalidate_memory(uint64_t a,size_t n){(void)a;(void)n;}
void lift_vc_shutdown(void){}
static void start(void){submitted=presented=0;assert(!lift_vc_bridge_start(NULL,1920,1080,guest,sizeof guest));lift_vc_bridge_attach(guest,sizeof guest);}
static void finish(int valid){lift_render_flip(2,99);lift_vc_bridge_stop();assert(submitted==(unsigned)valid && presented==(unsigned)valid);}
static int capture(uint64_t count,uint64_t da,uint64_t ds,uint64_t ca,uint64_t cs){
    uint64_t args[16]={0};args[5]=count;args[4]=da;args[3]=ds;args[2]=ca;args[10]=cs;
    return lift_vc_bridge_capture_submit("sceGnmSubmitCommandBuffers",args,guest,sizeof guest);
}
static void setup(void){
    memset(guest,0,sizeof guest);
    for(unsigned i=0;i<4;i++){
        uint64_t da=0x400+4*i,ca=0x600+4*i;put64(0x100+8*i,da);put32(0x180+4*i,4);
        put64(0x200+8*i,ca);put32(0x280+4*i,4);put32(da,0xd0000000u+i);put32(ca,0xc0000000u+i);
        want_d[i]=da;want_c[i]=ca;
    }
}
static int capture_work(uint64_t count,uint64_t da,uint64_t ds,uint64_t ca,uint64_t cs){
    uint64_t args[16]={0};args[4]=count;args[3]=da;args[2]=ds;args[10]=ca;args[11]=cs;
    return lift_vc_bridge_capture_submit("sceGnmSubmitCommandBuffersForWorkload",args,guest,sizeof guest);
}
int main(void){
    /* Distinct CCB holes retain positions; snapshot survives guest mutation. */
    setup();put64(0x200,0);put32(0x280,0);put32(0x288,0);want_c[0]=want_c[2]=0;expected_count=4;
    start();assert(capture(4,0x100,0x180,0x200,0x280)==1);
    memset(guest+0x400,0,16);memset(guest+0x600,0,16);finish(1);
    /* Two submits append pairs without moving holes across submit boundaries. */
    setup();put64(0x200,0);put32(0x280,0);put32(0x288,0);want_c[0]=want_c[2]=0;expected_count=4;
    start();assert(capture(2,0x100,0x180,0x200,0x280)==1);
    assert(capture_work(2,0x110,0x188,0x210,0x288)==1);finish(1);
    /* Both optional CCB arrays absent: a zero CCB accompanies each DCB. */
    setup();want_c[0]=want_c[1]=0;expected_count=2;
    start();assert(capture(2,0x100,0x180,0,0)==1);finish(1);
    /* Missing CCB length array: upstream treats all sizes as zero. */
    setup();want_c[0]=want_c[1]=0;expected_count=2;
    start();assert(capture(2,0x100,0x180,0x200,0)==1);finish(1);
    /* Missing CCB address array is valid only if each specified size is zero. */
    setup();put32(0x280,0);put32(0x284,0);want_c[0]=want_c[1]=0;expected_count=2;
    start();assert(capture(2,0x100,0x180,0,0x280)==1);finish(1);
    /* DCB hole, including a pair with both sides empty, is upstream-invalid. */
    setup();put64(0x108,0);put32(0x184,0);expected_count=0;
    start();assert(capture(3,0x100,0x180,0x200,0x280)==-1);finish(0);
    setup();put64(0x108,0);put32(0x184,0);put64(0x208,0);put32(0x284,0);
    start();assert(capture(3,0x100,0x180,0x200,0x280)==-1);finish(0);
    /* Required DCB arrays missing, even for zero count; nonempty CCB without address; bad range/length. */
    setup();start();assert(capture(1,0,0x180,0,0)==-1);finish(0);
    setup();start();assert(capture(1,0x100,0,0,0)==-1);finish(0);
    setup();start();assert(capture(0,0,0,0,0)==-1);finish(0);
    setup();start();assert(capture(1,0x100,0x180,0,0x280)==-1);finish(0);
    setup();put32(0x180,3);start();assert(capture(1,0x100,0x180,0,0)==-1);finish(0);
    setup();put32(0x180,0x400000);start();assert(capture(1,0x100,0x180,0,0)==-1);finish(0);
    setup();put64(0x100,sizeof guest-2);start();assert(capture(1,0x100,0x180,0,0)==-1);finish(0);
    setup();start();assert(capture(17,0x100,0x180,0,0)==-1);finish(0);
    setup();start();assert(lift_vc_bridge_capture_submit(NULL,NULL,guest,sizeof guest)==-1);finish(0);
    setup();start();assert(lift_vc_bridge_capture_submit("sceGnmSubmitCommandBuffers",NULL,guest,sizeof guest)==-1);finish(0);
    /* Zero count with required arrays present remains an empty frame. */
    setup();expected_count=0;start();assert(capture(0,0x100,0x180,0,0)==1);finish(1);
    /* Empty frame and invalid direct ABI calls do not invent unpaired spans. */
    setup();expected_count=0;start();assert(!lift_vc_bridge_submit(NULL,0,NULL,0,2,99));lift_vc_bridge_stop();assert(submitted==1 && presented==1);
    setup();start();LiftVcSpan d={0x400,(const uint32_t *)(void *)(guest+0x400),1};
    LiftVcSpan empty={0,NULL,0};assert(lift_vc_bridge_submit(&d,1,NULL,0,2,99)==-1);
    assert(lift_vc_bridge_submit(&empty,1,&empty,1,2,99)==-1);
    assert(lift_vc_bridge_submit(&d,257,&empty,257,2,99)==-1);
    d.dwords=0x100000;assert(lift_vc_bridge_submit(&d,1,&empty,1,2,99)==-1);
    d.dwords=1;LiftVcSpan oversize={0x600,(const uint32_t *)(void *)(guest+0x600),0x100000};
    assert(lift_vc_bridge_submit(&d,1,&oversize,1,2,99)==-1);lift_vc_bridge_stop();assert(!submitted && !presented);
    puts("VC_PAIRED_SPANS_PASS");return 0;
}
