/* SPDX-License-Identifier: MIT */
#include "lift_videocore_bridge.h"
#include "lift_render_job.h"
static void stage_clear(void);
#include <stdlib.h>
#include <malloc.h>
#include <string.h>
#include <stdio.h>
#ifdef __SWITCH__
#include <switch.h>
typedef Mutex VcMutex;
typedef CondVar VcCond;
typedef Thread VcThread;
#define LOCK(m) mutexLock(m)
#define UNLOCK(m) mutexUnlock(m)
#define WAIT(c,m) condvarWait(c,m)
#define SIGNAL(c) condvarWakeOne(c)
#else
#include <pthread.h>
typedef pthread_mutex_t VcMutex;
typedef pthread_cond_t VcCond;
typedef pthread_t VcThread;
#define LOCK(m) pthread_mutex_lock(m)
#define UNLOCK(m) pthread_mutex_unlock(m)
#define WAIT(c,m) pthread_cond_wait(c,m)
#define SIGNAL(c) pthread_cond_signal(c)
#endif
#define MAX_SPANS 256u
#define MAX_FRAME_BYTES (16u*1024u*1024u)
typedef struct {
    LiftVcSpan *dcb, *ccb;
    uint32_t nd, nc, index;
    uint64_t arg;
} Frame;
static struct {
    VcMutex mutex; VcCond cond; VcThread thread;
    Frame queue[2]; unsigned head, count, inflight, quit, started;
#ifdef __SWITCH__
    void *stack;
#endif
} bridge;
int lift_vc_active;
static void free_spans(LiftVcSpan *spans, uint32_t count) {
    if (!spans) return;
    for (uint32_t i=0; i<count; ++i) free((void *)spans[i].words);
    free(spans);
}
static void free_frame(Frame *f) { free_spans(f->dcb,f->nd); free_spans(f->ccb,f->nc); memset(f,0,sizeof(*f)); }
static int copy_spans(const LiftVcSpan *src, uint32_t count, LiftVcSpan **out, size_t *total) {
    if (count>MAX_SPANS || (count && !src)) return -1;
    if (!count) { *out=NULL; return 0; }
    LiftVcSpan *dst=calloc(count,sizeof(*dst)); if (!dst) return -1;
    for (uint32_t i=0;i<count;i++) {
        size_t bytes=(size_t)src[i].dwords*4;
        if ((bytes && !src[i].words) || bytes>MAX_FRAME_BYTES-*total) { free_spans(dst,count); return -1; }
        dst[i]=src[i]; dst[i].words=NULL;
        if (bytes) { void *p=malloc(bytes); if (!p) { free_spans(dst,count); return -1; } memcpy(p,src[i].words,bytes); dst[i].words=p; }
        *total+=bytes;
    }
    *out=dst; return 0;
}
static void worker_loop(void) {
    for (;;) {
        LOCK(&bridge.mutex);
        while (!bridge.count && !bridge.quit) WAIT(&bridge.cond,&bridge.mutex);
        if (!bridge.count && bridge.quit) { UNLOCK(&bridge.mutex); break; }
        Frame f=bridge.queue[bridge.head]; memset(&bridge.queue[bridge.head],0,sizeof(f));
        bridge.head=(bridge.head+1)%2; --bridge.count; bridge.inflight=1;
        UNLOCK(&bridge.mutex);
        if (lift_vc_submit_gfx(f.dcb,f.nd,f.ccb,f.nc)!=0 || lift_vc_present(f.index,f.arg)!=0)
            fprintf(stderr,"LIFT_VC_WORKER backend error\n");
        free_frame(&f);
        LOCK(&bridge.mutex); bridge.inflight=0; UNLOCK(&bridge.mutex);
    }
}
#ifdef __SWITCH__
static void worker(void *arg) { (void)arg; worker_loop(); }
#else
static void *worker(void *arg) { (void)arg; worker_loop(); return NULL; }
#endif
int lift_vc_bridge_start(void *window, uint32_t width, uint32_t height, void *guest, size_t guest_size) {
    if (bridge.started) return -1;
    if (lift_vc_init(window,width,height,guest,guest_size)) return -1;
#ifdef __SWITCH__
    mutexInit(&bridge.mutex); condvarInit(&bridge.cond);
    bridge.stack=memalign(0x1000,0x40000); if (!bridge.stack) { lift_vc_shutdown(); return -1; }
    if (R_FAILED(threadCreate(&bridge.thread,worker,NULL,bridge.stack,0x40000,0x3b,-2))) { free(bridge.stack); bridge.stack=NULL; lift_vc_shutdown(); return -1; }
    if (R_FAILED(threadStart(&bridge.thread))) { threadClose(&bridge.thread); free(bridge.stack); bridge.stack=NULL; lift_vc_shutdown(); return -1; }
#else
    if (pthread_mutex_init(&bridge.mutex,NULL)) { lift_vc_shutdown(); return -1; }
    if (pthread_cond_init(&bridge.cond,NULL)) { pthread_mutex_destroy(&bridge.mutex); lift_vc_shutdown(); return -1; }
    if (pthread_create(&bridge.thread,NULL,worker,NULL)) { pthread_cond_destroy(&bridge.cond); pthread_mutex_destroy(&bridge.mutex); lift_vc_shutdown(); return -1; }
#endif
    bridge.started=1; __atomic_store_n(&lift_vc_active,1,__ATOMIC_RELEASE); return 0;
}
int lift_vc_bridge_submit(const LiftVcSpan *dcb, uint32_t nd, const LiftVcSpan *ccb, uint32_t nc, uint32_t index, uint64_t arg) {
    if (!__atomic_load_n(&lift_vc_active,__ATOMIC_ACQUIRE)) return -1;
    if (nd > MAX_SPANS || nd != nc || (nd && (!dcb || !ccb))) {
        fprintf(stderr,"LIFT_VC_SUBMIT_INVALID counts=%u/%u\n",nd,nc); return -1;
    }
    for (uint32_t i=0;i<nd;i++) {
        if (!dcb[i].guest_addr || !dcb[i].words || !dcb[i].dwords || dcb[i].dwords > 0xfffffu ||
            ccb[i].dwords > 0xfffffu ||
            ((!ccb[i].dwords) && (ccb[i].guest_addr || ccb[i].words)) ||
            (ccb[i].dwords && (!ccb[i].guest_addr || !ccb[i].words))) {
            fprintf(stderr,"LIFT_VC_SUBMIT_INVALID index=%u\n",i); return -1;
        }
    }
    Frame f={0}; size_t total=0; f.nd=nd; f.nc=nc; f.index=index; f.arg=arg;
    if (copy_spans(dcb,nd,&f.dcb,&total) || copy_spans(ccb,nc,&f.ccb,&total)) { free_frame(&f); return -1; }
    LOCK(&bridge.mutex);
    if (bridge.quit || bridge.count+bridge.inflight>=2) { UNLOCK(&bridge.mutex); free_frame(&f); return -1; }
    bridge.queue[(bridge.head+bridge.count)%2]=f; ++bridge.count; SIGNAL(&bridge.cond); UNLOCK(&bridge.mutex); return 0;
}
void lift_vc_bridge_stop(void) {
    if (!bridge.started) return;
    __atomic_store_n(&lift_vc_active,0,__ATOMIC_RELEASE);
    lift_render_set_sink(NULL,NULL);
    stage_clear();
    LOCK(&bridge.mutex); bridge.quit=1; SIGNAL(&bridge.cond); UNLOCK(&bridge.mutex);
#ifdef __SWITCH__
    threadWaitForExit(&bridge.thread); threadClose(&bridge.thread); free(bridge.stack);
#else
    pthread_join(bridge.thread,NULL); pthread_cond_destroy(&bridge.cond); pthread_mutex_destroy(&bridge.mutex);
#endif
    lift_vc_shutdown(); memset(&bridge,0,sizeof(bridge));
}

/* The existing render-job ring has flattened DCB/CCB, so take typed snapshots from
 * the public GNM call before the original handler consumes either stream. */
typedef struct { LiftVcSpan d[MAX_SPANS], c[MAX_SPANS]; uint32_t nd,nc; size_t bytes; int bad; } Staging;
static Staging stage;
static void stage_clear(void) {
    for (uint32_t i=0;i<stage.nd;i++) free((void *)stage.d[i].words);
    for (uint32_t i=0;i<stage.nc;i++) free((void *)stage.c[i].words);
    memset(&stage,0,sizeof(stage));
}
static int in_guest(size_t size,uint64_t off,uint64_t n) { return off<=size && n<=size-off; }
/* Capture complete pairs: index i in each array always denotes the same submit. */
static int capture_pairs(const uint8_t *guest, size_t size, uint64_t da, uint64_t ds,
                         uint64_t ca, uint64_t cs, uint32_t count) {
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
        void *dcopy=malloc(dbytes); if (!dcopy) return -1;
        memcpy(dcopy,guest+daddr,dbytes);
        uint32_t slot=stage.nd++;
        stage.d[slot]=(LiftVcSpan){daddr,dcopy,dbytes/4};
        stage.c[slot]=(LiftVcSpan){0,NULL,0};
        stage.nc++;
        stage.bytes+=dbytes;
        if (cbytes) {
            void *ccopy=malloc(cbytes); if (!ccopy) return -1;
            memcpy(ccopy,guest+caddr,cbytes);
            stage.c[slot]=(LiftVcSpan){caddr,ccopy,cbytes/4};
            stage.bytes+=cbytes;
        }
    }
    return 0;
}
int lift_vc_bridge_capture_submit(const char *name,const uint64_t *a,const uint8_t *guest,size_t guest_size) {
    if (!__atomic_load_n(&lift_vc_active,__ATOMIC_ACQUIRE)) return 0;
    if (!name || !a) { stage.bad=1; fprintf(stderr,"LIFT_VC_CAPTURE_INVALID arguments\n"); return -1; }
    int work=!strcmp(name,"sceGnmSubmitCommandBuffersForWorkload") || !strcmp(name,"sceGnmSubmitAndFlipCommandBuffersForWorkload");
    if (!work && strcmp(name,"sceGnmSubmitCommandBuffers") && strcmp(name,"sceGnmSubmitAndFlipCommandBuffers")) return 0;
    uint64_t count=work?a[4]:a[5], da=work?a[3]:a[4], ds=work?a[2]:a[3], ca=work?a[10]:a[2], cs=work?a[11]:a[10];
    if (!guest || count>16 || stage.bad || capture_pairs(guest,guest_size,da,ds,ca,cs,(uint32_t)count)) {
        stage.bad=1;
        fprintf(stderr,"LIFT_VC_CAPTURE_INVALID count=%llu\n",(unsigned long long)count);
        return -1;
    }
    return 1;
}
void lift_vc_bridge_submit_failed(void) { stage.bad=1; }
static void bridge_sink(const LiftRenderJob *job,void *unused) {
    (void)unused;
    if (stage.bad || job->buffer_index<0 || lift_vc_bridge_submit(stage.d,stage.nd,stage.c,stage.nc,(uint32_t)job->buffer_index,(uint64_t)job->flip_arg))
        fprintf(stderr,"LIFT_VC_DROPPED flip=%llu\n",(unsigned long long)job->flip_id);
    stage_clear();
}
void lift_vc_bridge_attach(const uint8_t *guest, uint64_t size) {
    lift_render_set_guest(guest,size); lift_render_set_sink(bridge_sink,NULL);
}
#ifdef __SWITCH__
void lift_gfx_log_config(void) { fprintf(stderr,"LIFT_GFX_BACKEND=videocore\n"); }
void lift_gfx_install(const uint8_t *guest,uint64_t size,uint32_t present_frames) {
    (void)present_frames;
    if (lift_vc_bridge_start(nwindowGetDefault(),1920,1080,(void *)guest,(size_t)size)) {
        fprintf(stderr,"LIFT_VC_INIT_FAILED\n"); return;
    }
    lift_vc_bridge_attach(guest,size);
    atexit(lift_vc_bridge_stop);
}
#endif
