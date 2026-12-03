/* Real VideoOut -> render job -> bridge; controlled asynchronous renderer tail. */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <pthread.h>
#include "lift_videocore_bridge.h"
uint8_t *guest;
uint64_t lift_videoout_test_tsc(void){return 123;}
uint64_t hle_dispatch(const char*n,const uint64_t*a){(void)n;(void)a;return 0x100000;}
int me1_gnm_dispatch(const char*n,const uint64_t*a,uint64_t*r){(void)n;(void)a;*r=0;return 1;}
void me1_yield(void){}
static unsigned events;
static uint64_t args[4096];
int lift_videoout_port_ok(int32_t);
void lift_equeue_trigger_flip(int32_t h,uint64_t a){assert(h==1 && lift_videoout_port_ok(h));args[events++]=a;}
int lift_vc_init(void*w,uint32_t x,uint32_t y,void*g,size_t z){(void)w;(void)x;(void)y;(void)g;(void)z;return 0;}
int lift_vc_register_buffers(uint32_t s,uint32_t c,const uint64_t*a,const LiftVcBufferAttr*b){(void)s;(void)c;(void)a;(void)b;return 0;}
int lift_vc_submit_gfx(const LiftVcSpan*d,uint32_t n,const LiftVcSpan*c,uint32_t m){(void)d;(void)n;(void)c;(void)m;return 0;}
int lift_vc_submit_gfx_capture(const LiftVcSpan*d,uint32_t n,const LiftVcSpan*c,uint32_t m,LiftVcCapture f,LiftVcRelease r,void*p){(void)f;(void)r;(void)p;return lift_vc_submit_gfx(d,n,c,m);}
int lift_vc_present(uint32_t i,uint64_t a){(void)i;(void)a;assert(0);return -1;}
static struct {LiftVcFlip d;LiftVcFlipDone done;} submitted[4096];
static unsigned count;
static int reject;
int lift_vc_present_flip(uint32_t i,uint64_t a,const LiftVcFlip*d,LiftVcFlipDone done){
    assert(i==(uint32_t)d->index && a==(uint64_t)d->arg);
    if(reject){done(d,0,0,0);return -1;}
    submitted[count].d=*d;submitted[count++].done=done;return 0;
}
void lift_vc_shutdown(void){for(unsigned i=0;i<count;i++)submitted[i].done(&submitted[i].d,0,0,0);}
int lift_videoout_dispatch(const char*,const uint64_t*,uint64_t*);
int lift_videoout_label_pending(uint64_t);
static uint64_t call(const char*n,uint64_t di,uint64_t si,uint64_t dx,uint64_t cx,uint64_t r8){
    uint64_t a[38]={0},r=0;a[5]=di;a[4]=si;a[3]=dx;a[2]=cx;a[10]=r8;
    assert(lift_videoout_dispatch(n,a,&r));return r;
}
static void put32(unsigned p,uint32_t v){memcpy(guest+p,&v,4);}
static void put64(unsigned p,uint64_t v){memcpy(guest+p,&v,8);}
static uint64_t get64(unsigned p){uint64_t v;memcpy(&v,guest+p,8);return v;}
static uint64_t labels;
static void open_port(void){
    assert(call("sceVideoOutOpen",0,0,0,0,0)==1);
    put32(0x1000+12,1920);put32(0x1000+16,1080);put32(0x1000+20,1920);
    put64(0x2000,0x400000);put64(0x2008,0x800000);
    assert(call("sceVideoOutRegisterBuffers",1,0,0x2000,2,0x1000)==0);
    assert(call("sceVideoOutGetBufferLabelAddress",1,0x3000,0,0,0)==16);labels=get64(0x3000);
}
/* Controlled renderer fixture: emulate the GPU's command-ordered label write.
 * The integrated WAIT_REG_MEM bank separately exercises actual packet ordering. */
static uint64_t flip(int i,int arg){if(i>=0)put64((unsigned)labels+8u*(unsigned)i,1);return call("sceVideoOutSubmitFlip",1,(uint64_t)i,0,arg,0);}
static void done(unsigned i,int success){submitted[i].done(&submitted[i].d,success,17+i,100+i);}
static void *race_complete(void *p){done((unsigned)(uintptr_t)p,1);return NULL;}
static unsigned frames(void){assert(!call("sceVideoOutGetFlipStatus",1,0x4000,0,0,0));return (unsigned)get64(0x4000);}
int main(void){
    guest=calloc(1,64u<<20);assert(guest);
    assert(!lift_vc_bridge_start((void*)1,1920,1080,guest,64u<<20));lift_vc_bridge_attach(guest,64u<<20);
    open_port();
    assert(!flip(0,11) && !flip(0,22));assert(events==0 && frames()==0 && get64(labels)==1);
    assert(lift_videoout_label_pending(labels));
    assert(submitted[0].d.sequence!=submitted[1].d.sequence && submitted[0].d.arg==11);
    done(0,1);assert(events==1 && frames()==1 && get64(labels)==0 && args[0]==11);
    assert(!lift_videoout_label_pending(labels)); /* future B cannot retain A */
    done(0,1);assert(events==1); /* duplicate */
    done(1,1);assert(events==2 && frames()==2 && get64(labels)==0 && args[1]==22);
    assert(!flip(1,33));assert(!flip(0,44));done(3,1);assert(events==2); /* preserve acceptance order */
    done(2,1);assert(events==4 && args[2]==33 && args[3]==44 && frames()==4);
    assert(!flip(-1,55));done(4,1);assert(events==5 && frames()==5);
    assert(!flip(0,66));assert(!call("sceVideoOutClose",1,0,0,0,0));open_port();
    assert(!flip(0,77));done(5,1);assert(events==5 && frames()==0 && get64(labels)==1);
    done(6,1);assert(events==6 && frames()==1 && args[5]==77 && get64(labels)==0);
    assert(!flip(1,88));done(7,0);done(7,1);assert(events==6 && frames()==1 && get64(labels+8)==1);
    assert(flip(1,99)!=0); /* sticky failure until reset */
    assert(!call("sceVideoOutClose",1,0,0,0,0));open_port();reject=1;
    assert(flip(0,111)!=0);assert(events==6 && frames()==0 && get64(labels)==1);reject=0;
    assert(!call("sceVideoOutClose",1,0,0,0,0));open_port();
    /* Serialize event enqueue against close/reopen; stale generations cannot
     * publish into the reopened port even when completion races lifecycle. */
    for(unsigned i=0;i<100;i++){
        const unsigned n=count;assert(!flip(0,200+i));pthread_t thread;
        assert(!pthread_create(&thread,NULL,race_complete,(void*)(uintptr_t)n));
        assert(!call("sceVideoOutClose",1,0,0,0,0));open_port();
        assert(!pthread_join(thread,NULL));assert(frames()==0);
    }
    const unsigned before=events;
    assert(!flip(0,222));lift_vc_bridge_stop();assert(events==before && frames()==0);
    assert(!call("sceVideoOutClose",1,0,0,0,0));free(guest);
    puts("PASS async flip: deferred labels/status/event, repeated index, value descriptor, duplicate/order, blank, error, close/reopen, rejection and shutdown");
}
