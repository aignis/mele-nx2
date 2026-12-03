/* SPDX-License-Identifier: MIT */
#include "lift_videocore_bridge.h"
#include "lift_render_job.h"
#include "lift_vc_profile.h"
#include "lift_frame_v2.h"
static void stage_clear(void);
#include <stdlib.h>
#include <malloc.h>
#include <string.h>
#include <stdio.h>
#include "lift_sync.h"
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
#define MAX_SPANS 256u
#define MAX_FRAME_BYTES (16u*1024u*1024u)
static LiftVcSubmitObserver observer;
static void *observer_context;
static uint64_t observer_sequence;
static int observer_failed;
static int frame_recording;
void lift_vc_bridge_observe(LiftVcSubmitObserver sink, void *context) {
    LOCK(); if(frame_recording) { observer_failed=1; UNLOCK(); return; } observer=sink; observer_context=context;
    if (sink) { observer_sequence=0; observer_failed=0; }
    UNLOCK();
}
int lift_vc_bridge_observation_failed(void) {
    LOCK(); int failed=observer_failed; UNLOCK(); return failed;
}
static uint64_t frame_thread(void) {
#ifdef __SWITCH__
    u64 id=0;if(R_FAILED(svcGetThreadId(&id,CUR_THREAD_HANDLE)))return 0;return id;
#else
    return (uint64_t)(uintptr_t)pthread_self();
#endif
}
#include "lift_frame_sink.h"
static Fv2Sink frame_sink=FV2_SINK_INIT;
#include "lift_r0_adapter.h"
static int frame_submit(void *context,uint64_t sequence,const LiftVcSpan *d,uint32_t nd,const LiftVcSpan *c,uint32_t nc) {
    (void)context;int rc=fvs_submit(&frame_sink,fvs_epoch(&frame_sink),frame_thread(),sequence,d,nd,c,nc);
    return rc?rc:r0_expect(sequence,d,nd,c,nc);
}
uint64_t lift_vc_bridge_frame_epoch(void){return fvs_epoch(&frame_sink);}
int lift_vc_bridge_frame_bind(uint64_t e,uint64_t submit,uint32_t q,uint64_t ticket){return fvs_bind(&frame_sink,e,submit,q,ticket);}
int lift_vc_bridge_frame_read(uint64_t e,uint32_t q,uint64_t ticket,uint64_t site,uint64_t packet,uint64_t va,const void *bytes,size_t n){return fvs_read(&frame_sink,e,frame_thread(),q,ticket,site,packet,va,bytes,n);}
int lift_vc_bridge_frame_done(uint64_t e,uint32_t q,uint64_t ticket,uint64_t timeline){return fvs_done(&frame_sink,e,frame_thread(),q,ticket,timeline);}
static int started;
int lift_vc_active;
int lift_vc_bridge_frame_begin(const char *path,const unsigned char f4[32],const unsigned char backend[32]) {
    LOCK();
    // Starting late would hide initialization. Even an early bridge-only file
    // is partial: guest stores, consumed IB/resources and GPU lifetimes missing.
    if(started||observer||frame_recording){UNLOCK();return -1;}
    if(fvs_open(&frame_sink,path,f4,backend)){UNLOCK();return -1;}
    r0_start(fvs_epoch(&frame_sink));
    frame_recording=1;observer=frame_submit;observer_context=NULL;
    observer_sequence=0;observer_failed=0;UNLOCK();return 0;
}
int lift_vc_bridge_frame_end(void) {
    LOCK();if(!frame_recording){UNLOCK();return -1;}

    observer=NULL;observer_context=NULL;frame_recording=0;
    // Never publish as complete: E1's consumed-version/ticket hooks pending.
    r0_stop();
    int rc=fvs_close(&frame_sink,frame_thread(),observer_failed);UNLOCK();return rc;
}

int lift_vc_bridge_start(void *window, uint32_t width, uint32_t height, void *guest, size_t guest_size) {
    LOCK();
    if (started || lift_vc_init(window,width,height,guest,guest_size)) { UNLOCK(); return -1; }
    started=1; __atomic_store_n(&lift_vc_active,1,__ATOMIC_RELEASE); UNLOCK(); return 0;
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
    /* Backend captures once and retains immutable storage until its CP FIFO ticket. */
    return lift_vc_submit_gfx(dcb,nd,ccb,nc);
}
int lift_vc_bridge_submit(const LiftVcSpan *dcb, uint32_t nd, const LiftVcSpan *ccb, uint32_t nc, uint32_t index, uint64_t arg) {
    (void)index; (void)arg;
    LOCK(); if(observer) observer_failed=1; /* unobserved route */
    int result=submit_locked(dcb,nd,ccb,nc); UNLOCK(); return result;
}
void lift_vc_bridge_stop(void) {
    LOCK();
    if (!started) { UNLOCK(); return; }
    __atomic_store_n(&lift_vc_active,0,__ATOMIC_RELEASE);
    if(observer) observer_failed=1; /* shutdown cancels an active observer */
    observer=NULL; observer_context=NULL;
    lift_render_set_sink(NULL,NULL); stage_clear(); lift_vc_shutdown(); r0_stop(); started=0; UNLOCK();
}

/* The existing render-job ring has flattened DCB/CCB, so take typed snapshots from
 * the public GNM call before the original handler consumes either stream. */
typedef struct { LiftVcSpan d[MAX_SPANS], c[MAX_SPANS]; uint32_t nd,nc; size_t bytes; int bad; } Staging;
static Staging stage;
static void stage_clear(void) {
    memset(&stage,0,sizeof(stage));
}
static int in_guest(size_t size,uint64_t off,uint64_t n) { return off<=size && n<=size-off; }
/* Capture complete pairs: index i in each array always denotes the same submit. */
static int capture_pairs(const uint8_t *guest, size_t size, uint64_t da, uint64_t ds,
                         uint64_t ca, uint64_t cs, uint32_t count) {
    if (!count) return 0;
    if (!da || !ds || !in_guest(size,da,(uint64_t)count*8) ||
        !in_guest(size,ds,(uint64_t)count*4) ||
        (ca && !in_guest(size,ca,(uint64_t)count*8)) ||
        (cs && !in_guest(size,cs,(uint64_t)count*4)) ||
        count > MAX_SPANS-stage.nd || stage.nd != stage.nc) return -1;
    for (uint32_t i=0;i<count;i++) {
        uint64_t daddr, caddr=0; uint32_t dbytes, cbytes=0;
        memcpy(&daddr,guest+da+8u*i,8); memcpy(&dbytes,guest+ds+4u*i,4);
        if (ca) memcpy(&caddr,guest+ca+8u*i,8);
        if (cs) memcpy(&cbytes,guest+cs+4u*i,4);
        /* f952 requires a DCB at every index. A CCB of zero size is empty. */
        if (!daddr || !dbytes || (dbytes&3) || dbytes>0x3ffffcu ||
            !in_guest(size,daddr,dbytes) || (cbytes && (!caddr || (cbytes&3) ||
            cbytes>0x3ffffcu || !in_guest(size,caddr,cbytes))) ||
            (uint64_t)dbytes+cbytes>MAX_FRAME_BYTES-stage.bytes) return -1;
        /* Borrow only until backend admission; no command bytes allocated yet. */
        const void *dcopy=guest+daddr;
        uint32_t slot=stage.nd++;
        stage.d[slot]=(LiftVcSpan){daddr,dcopy,dbytes/4};
        stage.c[slot]=(LiftVcSpan){0,NULL,0};
        stage.nc++;
        stage.bytes+=dbytes;
        if (cbytes) {
            const void *ccopy=guest+caddr;
            stage.c[slot]=(LiftVcSpan){caddr,ccopy,cbytes/4};
            stage.bytes+=cbytes;
        }
    }
    return 0;
}
static int bridge_capture_words(void *opaque,LiftVcSpan *d,uint32_t nd,LiftVcSpan *c,uint32_t nc,void **owner) {
    size_t bytes=*(const size_t *)opaque;
    unsigned char *block=malloc(bytes), *next=block;
    if (!block) return -1;
    for (uint32_t i=0;i<nd+nc;++i) {
        LiftVcSpan *span=i<nd?&d[i]:&c[i-nd];
        size_t n=(size_t)span->dwords*4;
        if (!n) continue;
        memcpy(next,span->words,n);span->words=(const uint32_t *)next;next+=n;
    }
    *owner=block;
    if (observer && !observer_failed) {
        /* The CP owns block. A second allocation belongs only to observation;
         * reserve/write failures disable capture without changing F4 execution. */
        LiftVcSpan dd[MAX_SPANS], cc[MAX_SPANS];
        memcpy(dd,d,nd*sizeof(*d)); memcpy(cc,c,nc*sizeof(*c));
        unsigned char *copy=malloc(bytes), *cursor=copy;
        if (!copy) observer_failed=1;
        else {
            for (uint32_t i=0;i<nd+nc;++i) {
                LiftVcSpan *span=i<nd?&dd[i]:&cc[i-nd];
                size_t n=(size_t)span->dwords*4;
                if(n){memcpy(cursor,span->words,n);span->words=(const uint32_t*)cursor;cursor+=n;}
            }
            if(observer(observer_context,observer_sequence,dd,nd,cc,nc)) observer_failed=1;
            free(copy);
        }
    }
    return 0;
}
int lift_vc_bridge_capture_submit(const char *name,const uint64_t *a,const uint8_t *guest,size_t guest_size) {
    if (!__atomic_load_n(&lift_vc_active,__ATOMIC_ACQUIRE)) return 0;
    if (!name || !a) { fprintf(stderr,"LIFT_VC_CAPTURE_INVALID arguments\n"); return -1; }
    int work=!strcmp(name,"sceGnmSubmitCommandBuffersForWorkload") || !strcmp(name,"sceGnmSubmitAndFlipCommandBuffersForWorkload");
    if (!work && strcmp(name,"sceGnmSubmitCommandBuffers") && strcmp(name,"sceGnmSubmitAndFlipCommandBuffers")) return 0;
    LOCK();
    if (!__atomic_load_n(&lift_vc_active,__ATOMIC_ACQUIRE)) { UNLOCK(); return 0; }
    uint64_t count=work?a[4]:a[5], da=work?a[3]:a[4], ds=work?a[2]:a[3], ca=work?a[10]:a[2], cs=work?a[11]:a[10];
    if(observer) ++observer_sequence;
    stage_clear();
    if (!guest || count>16 || capture_pairs(guest,guest_size,da,ds,ca,cs,(uint32_t)count)) {
        if(observer) observer_failed=1;
        stage_clear(); UNLOCK(); fprintf(stderr,"LIFT_VC_CAPTURE_INVALID count=%llu\n",(unsigned long long)count); return -1;
    }
    int result=lift_vc_submit_gfx_capture(stage.d,stage.nd,stage.c,stage.nc,bridge_capture_words,free,&stage.bytes);
    r0_admission=0;
    if(result && observer) observer_failed=1;
    stage_clear(); UNLOCK();
    return result ? -1 : 1;
}
void lift_vc_bridge_submit_failed(void) { fprintf(stderr,"LIFT_VC_HLE_FAILED_AFTER_SUBMIT\n"); }
static void bridge_sink(const LiftRenderJob *job,void *unused) {
    (void)unused;
    LOCK();
    int failed=started && job->buffer_index!=-1 &&
        (job->buffer_index<0 || lift_vc_present((uint32_t)job->buffer_index,(uint64_t)job->flip_arg));
    UNLOCK();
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
