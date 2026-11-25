/* SPDX-License-Identifier: MIT */
#include "lift_videocore_bridge.h"
#include "lift_render_job.h"
#include "lift_vc_profile.h"

#include <stdlib.h>
#include <malloc.h>
#include <string.h>
#include <stdio.h>
#include "lift_sync.h"
#include "lift_generation_pause.h"
static LiftMutex bridge_lock=LIFT_MUTEX_INITIALIZER(LIFT_LOCK_BRIDGE);
#define TRY_LOCK() lift_mutex_try_lock(&bridge_lock)
#define BLOCK_LOCK() lift_mutex_lock(&bridge_lock)
#define UNLOCK() lift_mutex_unlock(&bridge_lock)
#include <time.h>
static unsigned long long bridge_fail,bridge_wait_ns,bridge_errors;
static uint64_t bridge_now(void) {
#ifdef __SWITCH__
 return armTicksToNs(armGetSystemTick());
#else
 struct timespec t; clock_gettime(CLOCK_MONOTONIC,&t); return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;
#endif
}
static void bridge_acquire(void) {
 if(TRY_LOCK())return;
 uint64_t t=bridge_now();
 __atomic_fetch_add(&bridge_fail,1,__ATOMIC_RELAXED);
 BLOCK_LOCK();
 __atomic_fetch_add(&bridge_wait_ns,bridge_now()-t,__ATOMIC_RELAXED);
}
#define LOCK() bridge_acquire()
/* FIFO ownership outlives the short service mutex. Every backend operation,
 * including shutdown/present, participates so a queued submit pins the context.
 * Caller must snapshot every guest input before declaring its OS context idle. */
static LiftCond bridge_changed;
static int bridge_cond_ready;
static uint64_t next_ticket, serving_ticket;
static uint64_t reserve_turn(void) {
    LOCK();
    lift_cond_ensure(&bridge_changed, &bridge_cond_ready);
    if (next_ticket == UINT64_MAX) abort();
    uint64_t ticket = next_ticket++;
    UNLOCK();
    return ticket;
}
static unsigned await_turn(uint64_t ticket) {
    unsigned idle = lift_pause_idle_begin("GNM bridge FIFO/backend wait after snapshot");
    LOCK();
    while (ticket != serving_ticket)
        if (lift_cond_wait_ns(&bridge_changed, &bridge_lock, UINT64_MAX)) abort();
    UNLOCK();
    return idle;
}
static void finish_turn(uint64_t ticket, unsigned idle) {
    /* Rejoin guest admission before releasing logical ownership: an acknowledged
     * download must retire before this call or the next submit can publish. */
    lift_pause_idle_end(idle);
    LOCK();
    if (ticket != serving_ticket) abort();
    ++serving_ticket;
    lift_cond_broadcast(&bridge_changed);
    UNLOCK();
}
#define MAX_SPANS 256u
#define MAX_FRAME_BYTES (16u*1024u*1024u)
static int started;
int lift_vc_active;
int lift_vc_bridge_start(void *window, uint32_t width, uint32_t height, void *guest, size_t guest_size) {
    uint64_t ticket=reserve_turn(); unsigned idle=await_turn(ticket);
    lift_pause_idle_end(idle); /* init has no certified idle/backend contract */
    int result=-1;
    if (!started && !lift_vc_init(window,width,height,guest,guest_size)) {
        started=1; __atomic_store_n(&lift_vc_active,1,__ATOMIC_RELEASE); result=0;
    }
    finish_turn(ticket,0); return result;
}
static int submit_locked(const LiftVcSpan *dcb, uint32_t nd, const LiftVcSpan *ccb, uint32_t nc) {
    if (!__atomic_load_n(&lift_vc_active,__ATOMIC_ACQUIRE)) return -1;
    if (nd > MAX_SPANS || nd != nc || (nd && (!dcb || !ccb))) return -1;
    size_t total=0;
    for (uint32_t i=0;i<nd;i++) {
        if (!dcb[i].guest_addr || !dcb[i].words || !dcb[i].dwords || dcb[i].dwords>0xfffffu ||
            ccb[i].dwords>0xfffffu || (!ccb[i].dwords && (ccb[i].guest_addr || ccb[i].words)) ||
            (ccb[i].dwords && (!ccb[i].guest_addr || !ccb[i].words))) return -1;
        size_t bytes=((size_t)dcb[i].dwords+ccb[i].dwords)*4;
        if (bytes>MAX_FRAME_BYTES-total) return -1;
        total+=bytes;
    }
    /* The ABI requires the backend to drain all referenced work before returning. */
    return lift_vc_submit_gfx(dcb,nd,ccb,nc);
}
/* A submit owns deep copies until backend drain and guest readmission. */
typedef struct { LiftVcSpan d[MAX_SPANS], c[MAX_SPANS]; uint32_t nd,nc; size_t bytes; } Staging;
static void stage_clear(Staging *stage) {
    for(uint32_t i=0;i<stage->nd;i++)free((void*)stage->d[i].words);
    for(uint32_t i=0;i<stage->nc;i++)free((void*)stage->c[i].words);
    memset(stage,0,sizeof(*stage));
}
static int copy_spans(Staging *stage,const LiftVcSpan *d,uint32_t nd,const LiftVcSpan *c,uint32_t nc) {
    if(nd>MAX_SPANS||nd!=nc||(nd&&(!d||!c)))return -1;
    for(uint32_t i=0;i<nd;i++) {
        LiftVcSpan ds=d[i],cs=c[i];
        if(!ds.guest_addr||!ds.words||!ds.dwords||ds.dwords>0xfffffu||cs.dwords>0xfffffu||
           (!cs.dwords&&(cs.guest_addr||cs.words))||(cs.dwords&&(!cs.guest_addr||!cs.words)))return -1;
        size_t bytes=((size_t)ds.dwords+cs.dwords)*4;
        if(bytes>MAX_FRAME_BYTES-stage->bytes)return -1;
        void *dp=malloc((size_t)ds.dwords*4);if(!dp)return -1;
        memcpy(dp,ds.words,(size_t)ds.dwords*4);
        stage->d[i]=(LiftVcSpan){ds.guest_addr,dp,ds.dwords};stage->nd++;
        stage->c[i]=(LiftVcSpan){0,NULL,0};stage->nc++;stage->bytes+=bytes;
        if(cs.dwords){void *cp=malloc((size_t)cs.dwords*4);if(!cp)return -1;
            memcpy(cp,cs.words,(size_t)cs.dwords*4);stage->c[i]=(LiftVcSpan){cs.guest_addr,cp,cs.dwords};}
    }
    return 0;
}
static int run_submit(uint64_t ticket,Staging *stage,int invalid,int *inactive) {
    unsigned idle=await_turn(ticket);
    int stopped=!__atomic_load_n(&lift_vc_active,__ATOMIC_ACQUIRE);
    if(inactive)*inactive=stopped;
    int result=(invalid||stopped)?-1:submit_locked(stage->d,stage->nd,stage->c,stage->nc);
    stage_clear(stage);
    finish_turn(ticket,idle);return result;
}
int lift_vc_bridge_submit(const LiftVcSpan *dcb, uint32_t nd, const LiftVcSpan *ccb, uint32_t nc, uint32_t index, uint64_t arg) {
    (void)index;(void)arg;uint64_t ticket=reserve_turn();Staging stage={0};
    int invalid=copy_spans(&stage,dcb,nd,ccb,nc);
    return run_submit(ticket,&stage,invalid,NULL);
}
void lift_vc_bridge_stop(void) {
    uint64_t ticket=reserve_turn();unsigned idle=await_turn(ticket);
    lift_pause_idle_end(idle); /* shutdown is not certified as a guest-idle wait */
    if(started){__atomic_store_n(&lift_vc_active,0,__ATOMIC_RELEASE);
        lift_render_set_sink(NULL,NULL);lift_vc_shutdown();started=0;}
    finish_turn(ticket,0);
}

static int in_guest(size_t size,uint64_t off,uint64_t n) { return off<=size && n<=size-off; }
/* Capture complete pairs: index i in each array always denotes the same submit. */
static int capture_pairs(Staging *stage,const uint8_t *guest, size_t size, uint64_t da, uint64_t ds,
                         uint64_t ca, uint64_t cs, uint32_t count) {
    if (!count) return 0;
    if (!da || !ds || !in_guest(size,da,(uint64_t)count*8) ||
        !in_guest(size,ds,(uint64_t)count*4) ||
        (ca && !in_guest(size,ca,(uint64_t)count*8)) ||
        (cs && !in_guest(size,cs,(uint64_t)count*4)) ||
        count > MAX_SPANS-stage->nd || stage->nd != stage->nc) return -1;
    for (uint32_t i=0;i<count;i++) {
        uint64_t daddr, caddr=0; uint32_t dbytes, cbytes=0;
        memcpy(&daddr,guest+da+8u*i,8); memcpy(&dbytes,guest+ds+4u*i,4);
        if (ca) memcpy(&caddr,guest+ca+8u*i,8);
        if (cs) memcpy(&cbytes,guest+cs+4u*i,4);
        /* f952 requires a DCB at every index. A CCB of zero size is empty. */
        if (!daddr || !dbytes || (dbytes&3) || dbytes>0x3ffffcu ||
            !in_guest(size,daddr,dbytes) || (cbytes && (!caddr || (cbytes&3) ||
            cbytes>0x3ffffcu || !in_guest(size,caddr,cbytes))) ||
            (uint64_t)dbytes+cbytes>MAX_FRAME_BYTES-stage->bytes) return -1;
        void *dcopy=malloc(dbytes); if (!dcopy) return -1;
        memcpy(dcopy,guest+daddr,dbytes);
        uint32_t slot=stage->nd++;
        stage->d[slot]=(LiftVcSpan){daddr,dcopy,dbytes/4};
        stage->c[slot]=(LiftVcSpan){0,NULL,0};
        stage->nc++;
        stage->bytes+=dbytes;
        if (cbytes) {
            void *ccopy=malloc(cbytes); if (!ccopy) return -1;
            memcpy(ccopy,guest+caddr,cbytes);
            stage->c[slot]=(LiftVcSpan){caddr,ccopy,cbytes/4};
            stage->bytes+=cbytes;
        }
    }
    return 0;
}
int lift_vc_bridge_capture_submit(const char *name,const uint64_t *a,const uint8_t *guest,size_t guest_size) {
    if (!__atomic_load_n(&lift_vc_active,__ATOMIC_ACQUIRE)) return 0;
    if (!name || !a) { fprintf(stderr,"LIFT_VC_CAPTURE_INVALID arguments\n"); return -1; }
    int work=!strcmp(name,"sceGnmSubmitCommandBuffersForWorkload") || !strcmp(name,"sceGnmSubmitAndFlipCommandBuffersForWorkload");
    if (!work && strcmp(name,"sceGnmSubmitCommandBuffers") && strcmp(name,"sceGnmSubmitAndFlipCommandBuffers")) return 0;
    uint64_t ticket=reserve_turn();
    Staging stage={0};
    uint64_t count=work?a[4]:a[5], da=work?a[3]:a[4], ds=work?a[2]:a[3], ca=work?a[10]:a[2], cs=work?a[11]:a[10];
    int invalid=!guest || count>16 || capture_pairs(&stage,guest,guest_size,da,ds,ca,cs,(uint32_t)count);
    if(invalid)fprintf(stderr,"LIFT_VC_CAPTURE_INVALID count=%llu\n",(unsigned long long)count);
    int inactive=0;
    int result=run_submit(ticket,&stage,invalid,&inactive);
    if(inactive)return 0;
    return result ? -1 : 1;
}
void lift_vc_bridge_submit_failed(void) { fprintf(stderr,"LIFT_VC_HLE_FAILED_AFTER_SUBMIT\n"); }
static void bridge_sink(const LiftRenderJob *job,void *unused) {
    (void)unused;
    uint64_t ticket=reserve_turn();unsigned idle=await_turn(ticket);
    lift_pause_idle_end(idle);
    int failed=started && job->buffer_index!=-1 &&
        (job->buffer_index<0 || lift_vc_present((uint32_t)job->buffer_index,(uint64_t)job->flip_arg));
    finish_turn(ticket,0);
    if(failed) __atomic_fetch_add(&bridge_errors,1,__ATOMIC_RELAXED);
}
void lift_vc_bridge_profile_snapshot(LiftVcBridgeProfile *out) {
    if(!out)return;
    out->try_fail=__atomic_load_n(&bridge_fail,__ATOMIC_RELAXED);
    out->wait_ns=__atomic_load_n(&bridge_wait_ns,__ATOMIC_RELAXED);
    out->errors=__atomic_load_n(&bridge_errors,__ATOMIC_RELAXED);
}

void lift_vc_bridge_attach(const uint8_t *guest, uint64_t size) {
    lift_render_set_guest(guest,size); lift_render_set_sink(bridge_sink,NULL);
}
#ifdef __SWITCH__
void lift_gfx_log_config(void) { fprintf(stderr,"LIFT_GFX_BACKEND=videocore\n"); }
void lift_gfx_install(const uint8_t *guest,uint64_t size,uint32_t present_frames) {
    (void)present_frames;
    NWindow *nw = nwindowGetDefault();
    if (!nw) { fprintf(stderr,"LIFT_VC_WINDOW_NULL\n"); return; }
    Result dimensions_rc = nwindowSetDimensions(nw,1920,1080);
    Result crop_rc = nwindowSetCrop(nw,0,0,0,0);
    fprintf(stderr,"LIFT_VC_WINDOW dimensions_rc=0x%x crop_rc=0x%x\n",(unsigned)dimensions_rc,(unsigned)crop_rc);
    if (R_FAILED(dimensions_rc) || R_FAILED(crop_rc))
        fprintf(stderr,"LIFT_VC_WINDOW_WARNING using swapchain extent fallback\n");
    if (lift_vc_bridge_start(nw,1920,1080,(void *)guest,(size_t)size)) {
        fprintf(stderr,"LIFT_VC_INIT_FAILED\n"); return;
    }
    lift_vc_bridge_attach(guest,size);
    atexit(lift_vc_bridge_stop);
}
#endif

#ifdef LIFT_VC_ASC_IMPORTS
int lift_vc_bridge_dispatch_compute(const char*name,const uint64_t*a,const uint8_t*guest,size_t size,uint64_t*result){
 (void)guest;
 uint32_t op;
 if(!strcmp(name,"sceGnmMapComputeQueue"))op=0;
 else if(!strcmp(name,"sceGnmDingDong"))op=1;
 else if(!strcmp(name,"sceGnmMapComputeQueueWithPriority"))op=2;
 else if(!strcmp(name,"sceGnmDingDongForWorkload"))op=3;
 else return 0;
 // R8/R9 are snapshot slots 10/11, not RBX/other saved guest registers.
 const uint64_t parameters[6]={a[5],a[4],a[3],a[2],a[10],a[11]};
 if((op==0||op==2)&&(!parameters[2]||!parameters[4]||
    parameters[3]>UINT32_MAX||!in_guest(size,parameters[2],parameters[3]*4)||
    !in_guest(size,parameters[4],4))){*result=(uint64_t)-1;return 1;}
 uint64_t ticket=reserve_turn();unsigned idle=await_turn(ticket);
 // Backend map owns its own explicit idle/generation interval; do not nest idle.
 lift_pause_idle_end(idle);
 if(!__atomic_load_n(&lift_vc_active,__ATOMIC_ACQUIRE))*result=(uint64_t)-1;
 else if(lift_vc_compute_call(op,parameters,result))*result=(uint64_t)-1;
 finish_turn(ticket,0);return 1;
}
#endif
