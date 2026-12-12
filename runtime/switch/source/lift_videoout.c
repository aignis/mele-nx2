#include "lift_async_present.h"
#ifndef LIFT_EXPERIMENT_ASYNC_EARLY_FLIP
#define LIFT_EXPERIMENT_ASYNC_EARLY_FLIP 0
#endif
#ifndef LIFT_EXPERIMENT_EARLY_FLIP_DEFERRED
#define LIFT_EXPERIMENT_EARLY_FLIP_DEFERRED 0
#endif
#include "lift_overlap.h"
#include "lift_main_waits.h"
#include <pthread.h>
#include "lift_hle_route.h"
#include "lift_diag.h"
#include "lift_sync.h"
#include "lift_wait_profile.h"
#if defined(LIFT_VC_INVAL_TLS_COALESCE) && LIFT_VC_INVAL_TLS_COALESCE
#include "lift_videocore_invalidate.h"
#endif
static LiftMutex g_vo_lock=LIFT_MUTEX_INITIALIZER(LIFT_LOCK_VO);
/* libSceVideoOut for the lifted runtime (NRO and AArch64 host bench), outside runtime/bare.
 *
 * host_shim_hit (lift_dispatch.c) offers every HLE name to lift_videoout_dispatch() before
 * hle_dispatch(); what is not handled here keeps going to libc_shims / gnm_driver as before.
 * Model: one port (handle 1), synchronous flips (there is no GPU thread: the PM4 of a submit
 * has already been walked by gnm_driver when the CPU flips), vblank derived from the
 * monotonic clock at 59.94 Hz, and 16 flip labels (u64) that live in guest memory so the
 * WAIT_REG_MEM emitted by sceGnmInsertWaitFlipDone polls a real guest address.
 *
 * Label protocol (shadPS4): RegisterBuffers clears the label of each registered slot; the GPU
 * (EOP flip / WRITE_DATA in the DCB) may write 1 to lock the buffer it is about to show; every
 * flip clears the label of the previously shown buffer, so InsertWaitFlipDone(buf) - wait
 * until label[buf] == 0 - is released one flip later.
 *
 * Adapted from shadPS4 (GPL-2.0-or-later, decision #21):
 *   C:/src/shadPS4/src/core/libraries/videoout/video_out.cpp  (syscall contracts, errors, Mode)
 *   C:/src/shadPS4/src/core/libraries/videoout/driver.cpp     (RegisterBuffers, Flip, labels)
 *   C:/src/shadPS4/src/core/libraries/videoout/video_out.h, buffer.h, videoout_error.h (layouts)
 *   C:/src/shadPS4/src/core/libraries/gnmdriver/gnmdriver.cpp:1185 (sceGnmInsertWaitFlipDone)
 *
 * Still delegated: SetBufferAttribute (gnm_driver), SetFlipRate (libc_shims).  Flip and vblank
 * events and the equeues live in lift_equeue.c: every completed flip calls
 * lift_equeue_trigger_flip(), and vblank events read lift_videoout_vblank_count().
 * RegisterBuffers and SubmitFlip are also forwarded to gnm_driver afterwards so its observation
 * (frame hash, live feed, PM4 ring publication) is kept; gnm_driver's own attr read (a[1]) only
 * feeds its log and VRAM dump size, never our return value. */
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#ifdef LIFT_VIDEOCORE
#include "lift_videocore_abi.h"
extern int lift_vc_active;
#endif

#ifdef LIFT_VIDEOOUT_TEST
extern uint8_t *guest;
/* Host-test seam: -1 keeps the cap rule. A test sets 0/1 to hold two presents
 * with different early decisions in flight at once (Register/Unregister drain,
 * so buf_count cannot change between two overlapping admissions). */
int lift_videoout_test_early_override = -1;
#define VO_GUEST_SIZE (64ull * 1024ull * 1024ull)
#else
#include "lift_guest_arena.h"
#define VO_GUEST_SIZE LIFT_GUEST_SIZE
#endif

extern uint64_t hle_dispatch(const char *name, const uint64_t *a);
extern int me1_gnm_dispatch(const char *name, const uint64_t *a, uint64_t *ret);
extern void lift_equeue_trigger_flip(int32_t handle, uint64_t flip_arg);
extern void me1_yield(void);
extern void lift_pm4_resume(void) __attribute__((weak));
extern void lift_render_flip(int32_t buffer_index, int64_t flip_arg) __attribute__((weak));   /* lift_render_job.c */
extern void lift_render_set_flip_addr(uint64_t addr) __attribute__((weak));
extern void lift_render_flip_at(int32_t index,int64_t arg,uint64_t addr) __attribute__((weak));
#if LIFT_EXPERIMENT_ASYNC_EARLY_FLIP || LIFT_PRESENT_TRACE
/* T4098: lock-free publication watermark of the renderer queue. Weak: without the
 * backend (or on host tests) UINT64_MAX keeps the pre-T4098 "wait what is pending". */
extern uint64_t lift_vc_presentation_generation(void) __attribute__((weak));
#endif
#if LIFT_EXPERIMENT_ASYNC_EARLY_FLIP && LIFT_EXPERIMENT_EARLY_FLIP_DEFERRED
extern int lift_tanda_is_scene_ready(void) __attribute__((weak));
static int g_early_flip_latched;
#endif

/* T4052: present/async checkpoints. OFF by default: the macro expands to nothing,
 * so the flip path pays no terminal I/O; diagnostic variants rebuild with
 * -DLIFT_PRESENT_TRACE=1 to leave the last reached checkpoint in terminal.log. */
#ifndef LIFT_PRESENT_TRACE
#define LIFT_PRESENT_TRACE 0
#endif
#if LIFT_PRESENT_TRACE
extern void lift_terminal_values(const char*,uint64_t,uint64_t,uint64_t,uint64_t) __attribute__((weak));
extern int me1_current_slot(void) __attribute__((weak));
extern uint64_t lift_async_present_wait_generation(void) __attribute__((weak));
#define PRESENT_TRACE(name,a,b,c,d) do{ if(lift_terminal_values)lift_terminal_values((name),(uint64_t)(a),(uint64_t)(b),(uint64_t)(c),(uint64_t)(d)); }while(0)
static inline uint32_t present_slot_value(void){int s=me1_current_slot?me1_current_slot():-1;return s<0?UINT32_MAX:(uint32_t)s;}
#define PRESENT_SLOT() present_slot_value()
static uint64_t present_frame_seq;
uint64_t lift_present_frame(void){return __atomic_load_n(&present_frame_seq,__ATOMIC_RELAXED);}
static inline void present_frame_advance(void){__atomic_add_fetch(&present_frame_seq,1,__ATOMIC_RELAXED);}
static _Thread_local unsigned g_vo_flip_call_op;
static inline uint64_t vo_trace_pair(uint32_t hi,uint32_t lo){return ((uint64_t)hi<<32)|(uint64_t)lo;}
#define VO_REG_FAIL(err) do { uint64_t _ve = (err); PRESENT_TRACE("present_vo_register_err", vo_trace_pair(PRESENT_SLOT(), (uint32_t)(int32_t)RDI), vo_trace_pair((uint32_t)start, (uint32_t)num), vo_trace_pair((uint32_t)vo.buf_count, (uint32_t)vo.async_inflight), vo_trace_pair(LIFT_OP_sceVideoOutRegisterBuffers, (uint32_t)_ve)); return _ve; } while (0)
#define VO_UNREG_FAIL(gval, err) do { uint64_t _ve = (err); PRESENT_TRACE("present_vo_unregister_err", vo_trace_pair(PRESENT_SLOT(), (uint32_t)(int32_t)RDI), vo_trace_pair((uint32_t)(gval), 0u), vo_trace_pair((uint32_t)vo.buf_count, (uint32_t)vo.async_inflight), vo_trace_pair(LIFT_OP_sceVideoOutUnregisterBuffers, (uint32_t)_ve)); return _ve; } while (0)
#define VO_FLIP_FAIL(err) do { uint64_t _ve = (err); PRESENT_TRACE("present_vo_flip_err", vo_trace_pair(PRESENT_SLOT(), (uint32_t)handle), vo_trace_pair((uint32_t)index, (uint32_t)vo.buf_count), vo_trace_pair(g_vo_flip_call_op, (uint32_t)vo.async_inflight), vo_trace_pair((uint32_t)eop, (uint32_t)_ve)); return _ve; } while (0)
#define VO_GNM_SKIP(h, val) do { uint64_t _vr = (val); PRESENT_TRACE("present_vo_flip_skip", vo_trace_pair(PRESENT_SLOT(), (uint32_t)(h)), vo_trace_pair(UINT32_MAX, (uint32_t)vo.buf_count), vo_trace_pair(g_vo_flip_call_op, (uint32_t)vo.async_inflight), _vr); return _vr; } while (0)
#else
#define PRESENT_TRACE(name,a,b,c,d) ((void)0)
#define PRESENT_SLOT() (-1)
static inline void present_frame_advance(void){}
#define VO_REG_FAIL(err) return (err)
#define VO_UNREG_FAIL(gval, err) return (err)
#define VO_FLIP_FAIL(err) return (err)
#define VO_GNM_SKIP(h, val) return (val)
#endif

/* shim_args layout (trampoline.S): a[0..7] = RAX RBX RCX RDX RSI RDI RBP RSP, a[10]/a[11] = R8/R9 */
#define RDI (a[5])
#define RSI (a[4])
#define RDX (a[3])
#define RCX (a[2])
#define R8  (a[10])
#define R9  (a[11])

#define VO_OK 0u
#define VO_E_INVALID_VALUE        0x80290001u
#define VO_E_INVALID_ADDRESS      0x80290002u
#define VO_E_INVALID_PITCH        0x80290004u
#define VO_E_INVALID_TILING_MODE  0x80290007u
#define VO_E_INVALID_ASPECT_RATIO 0x80290008u
#define VO_E_RESOURCE_BUSY        0x80290009u
#define VO_E_INVALID_INDEX        0x8029000Au
#define VO_E_INVALID_HANDLE       0x8029000Bu
#define VO_E_NO_EMPTY_SLOT        0x8029000Fu
#define VO_E_SLOT_OCCUPIED        0x80290010u
#define VO_E_ENOMEM               0x8029100Cu

#define VO_BUFFERS 16
#define VO_GROUPS 4
#define VO_ATTR_SIZE 40u                 /* BufferAttribute: 8 x u32 + u64 (buffer.h) */
#define VO_VBLANK_NS 16683350ull         /* 59.94 Hz */
#define VO_WIDTH 1920
#define VO_HEIGHT 1080

static struct {
    int open;
    uint64_t labels;                     /* guest address of u64 labels[16] */
    int32_t slot_group[VO_BUFFERS];
    uint64_t slot_addr[VO_BUFFERS];
    uint8_t group_used[VO_GROUPS];
    uint8_t group_attr[VO_GROUPS][VO_ATTR_SIZE];
    int32_t prev_index;
    int32_t buf_count;
    int32_t async_inflight;
    uint32_t async_inflight_mask;
    int32_t async_early_notify;
    int32_t flip_rate;
    uint64_t t0_ns;
    /* FlipStatus */
    uint64_t flip_count, flip_process_time, flip_tsc, submit_tsc;
    int64_t flip_arg;
    int32_t gc_queue_num, flip_pending_num, current_buffer;
} vo;

static uint64_t vo_now_ns(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000000000ull + (uint64_t)ts.tv_nsec;
}
static uint64_t vo_tsc(void) {
#if defined(LIFT_VIDEOOUT_TEST)
    extern uint64_t lift_videoout_test_tsc(void);
    return lift_videoout_test_tsc();
#elif defined(__aarch64__)
    uint64_t c;
#ifdef ME1_HOST_BENCH
    __asm__ volatile("mrs %0, cntvct_el0" : "=r"(c));  /* qemu-user traps CNTPCT_EL0 */
#else
    __asm__ volatile("mrs %0, cntpct_el0" : "=r"(c));  /* same counter as sceKernelReadTsc; CNTVCT kills the NRO */
#endif
    return c;
#else
    return vo_now_ns();
#endif
}
uint64_t lift_videoout_tsc(void) { return vo_tsc(); }
static uint64_t vo_vblank_count(void) {
    return vo.open ? (vo_now_ns() - vo.t0_ns) / VO_VBLANK_NS : 0;
}

static int gok(uint64_t p, uint64_t n) { return p && p < VO_GUEST_SIZE && n <= VO_GUEST_SIZE - p; }
static void put32(uint64_t p, uint32_t v) { memcpy(guest + p, &v, 4); }
static void put64(uint64_t p, uint64_t v) { memcpy(guest + p, &v, 8); }
static uint32_t get32(uint64_t p) { uint32_t v; memcpy(&v, guest + p, 4); return v; }
static uint64_t get64(uint64_t p) { uint64_t v; memcpy(&v, guest + p, 8); return v; }
static void label_set(int i, uint64_t v) { if (vo.labels) { __atomic_store_n((uint64_t *)(void *)(guest+vo.labels+8u*(unsigned)i),v,__ATOMIC_RELEASE);lift_overlap_event(OV_LABEL,((uint64_t)(unsigned)i<<32)|v); } }

static int port_ok(uint64_t handle) { return vo.open && (int32_t)handle == 1; }
int lift_videoout_port_ok(int32_t handle) {
 lift_mutex_lock(&g_vo_lock); int ok=port_ok((uint64_t)(uint32_t)handle);
 lift_mutex_unlock(&g_vo_lock); return ok;
}
uint64_t lift_videoout_vblank_count(void) {
 lift_mutex_lock(&g_vo_lock); uint64_t count=vo_vblank_count();
 lift_mutex_unlock(&g_vo_lock); return count;
}
int lift_videoout_label_pending(uint64_t addr) {
    if (!lift_mutex_try_lock(&g_vo_lock)) {
        lift_overlap_dependency(OV_VO_BEGIN);
        LiftMainWaitsScope mw = {0};
        lift_main_waits_enter(&mw, LIFT_MW_VO);
        lift_mutex_lock(&g_vo_lock);
        lift_main_waits_leave(&mw);
        lift_overlap_event(OV_VO_END, 0);
    }
    int pending=0;
    if(vo.open && vo.labels && addr>=vo.labels && addr<vo.labels+8u*VO_BUFFERS && ((addr-vo.labels)&7u)==0){
        int idx=(int)((addr-vo.labels)/8u);
        if(idx==vo.prev_index || (lift_async_present_enabled() && (vo.async_inflight_mask & (1u<<(unsigned)idx)))){
            pending=__atomic_load_n((uint64_t *)(void *)(guest+addr),__ATOMIC_ACQUIRE) != 0;
        }
    }
    lift_mutex_unlock(&g_vo_lock);if(pending)lift_overlap_label_dependency(addr);return pending;
}

static void reset_port(void) {
    uint64_t labels = vo.labels;
    memset(&vo, 0, sizeof vo);
    vo.labels = labels;                  /* the guest block is reused on the next Open */
    for (int i = 0; i < VO_BUFFERS; i++) vo.slot_group[i] = -1;
    vo.prev_index = -1;
    vo.current_buffer = -1;
    vo.flip_arg = -1;
    if (labels) for(int i=0;i<VO_BUFFERS;i++) label_set(i,0);
}

static void vo_recount_buffers(void) {
    int32_t count = 0;
    for (int i = 0; i < VO_BUFFERS; i++) if (vo.slot_group[i] != -1) count++;
    __atomic_store_n(&vo.buf_count, count, __ATOMIC_RELEASE);
}

int lift_videoout_buf_count(void) {
    return __atomic_load_n(&vo.buf_count, __ATOMIC_ACQUIRE);
}

/* sceVideoOutOpen(userId, busType, index, param) -> handle */
static uint64_t vo_open(const uint64_t *a) {
    if ((int32_t)RSI != 0 || (int32_t)RDX != 0) return VO_E_INVALID_VALUE;   /* main bus, index 0 */
    if (vo.open) return VO_E_RESOURCE_BUSY;
    if (!vo.labels) {
        uint64_t m[38] = {0};
        m[5] = 8u * VO_BUFFERS;                                             /* malloc(128) */
        extern int lift_heap_dispatch(const char *, const uint64_t *, uint64_t *) __attribute__((weak));
        uint64_t p;
        /* one heap only: with lift_heap.c linked, bare's malloc must not hand out the same region */
        if (!(lift_heap_dispatch && lift_heap_dispatch("malloc", m, &p))) p = hle_dispatch("malloc", m);
        if (!gok(p, 8u * VO_BUFFERS)) return VO_E_ENOMEM;
        vo.labels = p;
    }
    reset_port();
    vo.open = 1;
    vo.t0_ns = vo_now_ns();
    LIFT_DIAG_PRINTF("[vo2] Open handle=1 labels=0x%llx\n", (unsigned long long)vo.labels);
    return 1;
}

/* sceVideoOutRegisterBuffers(handle, startIndex, addresses, bufferNum, attribute) -> group */
static uint64_t vo_register(const uint64_t *a) {
    uint64_t addrs = RDX, attr = R8;
    int32_t start = (int32_t)RSI, num = (int32_t)RCX;
    if (!addrs || !attr) VO_REG_FAIL(VO_E_INVALID_ADDRESS);
    if (!port_ok(RDI)) VO_REG_FAIL(VO_E_INVALID_HANDLE);
    int g = 0;
    while (g < VO_GROUPS && vo.group_used[g]) g++;
    if (g >= VO_GROUPS) VO_REG_FAIL(VO_E_NO_EMPTY_SLOT);
    if (start < 0 || num < 0 || start + num > VO_BUFFERS) VO_REG_FAIL(VO_E_INVALID_VALUE);
    if (!gok(attr, VO_ATTR_SIZE) || (num && !gok(addrs, 8ull * (unsigned)num))) VO_REG_FAIL(VO_E_INVALID_ADDRESS);
    for (int i = start; i < start + num; i++) if (vo.slot_group[i] != -1) VO_REG_FAIL(VO_E_SLOT_OCCUPIED);
    /* attr: pixel_format, tiling_mode, aspect_ratio, width, height, pitch, option, reserved0, reserved1 */
    uint32_t tiling = get32(attr + 4), aspect = get32(attr + 8), width = get32(attr + 12);
    uint32_t pitch = get32(attr + 20), res0 = get32(attr + 28);
    uint64_t res1 = get64(attr + 32);
    if (res0 || res1) VO_REG_FAIL(VO_E_INVALID_VALUE);
    if (aspect) VO_REG_FAIL(VO_E_INVALID_ASPECT_RATIO);
    if (width > pitch) VO_REG_FAIL(VO_E_INVALID_PITCH);
    if (tiling > 1) VO_REG_FAIL(VO_E_INVALID_TILING_MODE);
    memcpy(vo.group_attr[g], guest + attr, VO_ATTR_SIZE);
    vo.group_used[g] = 1;
    for (int i = 0; i < num; i++) {
        vo.slot_group[start + i] = g;
        vo.slot_addr[start + i] = get64(addrs + 8u * (unsigned)i);
        label_set(start + i, 0);        /* registering resets the flip label */
    }
    vo_recount_buffers();
    for (int i = 0; i < num; i++) {
        LIFT_DIAG_PRINTF("[vo2] RegisterBuffers slot=%d addr=0x%llx group=%d %ux%u pitch=%u buf_count=%d\n", start + i,
               (unsigned long long)vo.slot_addr[start + i], g, width, get32(attr + 16), pitch, vo.buf_count);
    }
#if LIFT_PRESENT_TRACE
    PRESENT_TRACE("present_vo_register",
                  vo_trace_pair(PRESENT_SLOT(), (uint32_t)(int32_t)RDI),
                  vo_trace_pair((uint32_t)start, (uint32_t)num),
                  vo_trace_pair((uint32_t)vo.buf_count, (uint32_t)vo.async_inflight),
                  vo_trace_pair(LIFT_OP_sceVideoOutRegisterBuffers, (uint32_t)g));
#endif
#ifdef LIFT_VIDEOCORE
    if (__atomic_load_n(&lift_vc_active, __ATOMIC_ACQUIRE)) {
        LiftVcBufferAttr vc_attr = {get32(attr), tiling, width, get32(attr + 16), pitch};
        uint64_t addresses[VO_BUFFERS];
        memcpy(addresses,&vo.slot_addr[start],(size_t)num*sizeof(addresses[0]));
        int32_t buf_count = vo.buf_count;
        lift_mutex_unlock(&g_vo_lock);
        lift_sync_assert_unlocked();
        int rc=lift_vc_register_buffers((uint32_t)start,(uint32_t)num,addresses,&vc_attr);
        fprintf(stderr,"LIFT_VC_REGISTER start=%d count=%d buf_count=%d rc=%d\n",start,num,buf_count,rc);
        lift_mutex_lock(&g_vo_lock);
    }
#endif
    return (uint64_t)g;
}

/* sceVideoOutUnregisterBuffers(handle, attributeIndex) */
static uint64_t vo_unregister(const uint64_t *a) {
    if (!port_ok(RDI)) VO_UNREG_FAIL((int32_t)RSI, VO_E_INVALID_HANDLE);
    int32_t g = (int32_t)RSI;
    if (g < 0 || g >= VO_GROUPS || !vo.group_used[g]) VO_UNREG_FAIL(g, VO_E_INVALID_VALUE);
    vo.group_used[g] = 0;
#if LIFT_PRESENT_TRACE
    uint32_t unreg_mask = 0;
    for (int i = 0; i < VO_BUFFERS; i++) if (vo.slot_group[i] == g) {
        vo.slot_group[i] = -1;
        unreg_mask |= (1u << (unsigned)i);
    }
#else
    for (int i = 0; i < VO_BUFFERS; i++) if (vo.slot_group[i] == g) vo.slot_group[i] = -1;
#endif
    vo_recount_buffers();
#if LIFT_PRESENT_TRACE
    PRESENT_TRACE("present_vo_unregister",
                  vo_trace_pair(PRESENT_SLOT(), (uint32_t)(int32_t)RDI),
                  vo_trace_pair((uint32_t)g, unreg_mask),
                  vo_trace_pair((uint32_t)vo.buf_count, (uint32_t)vo.async_inflight),
                  vo_trace_pair(LIFT_OP_sceVideoOutUnregisterBuffers, (uint32_t)VO_OK));
#endif
    return VO_OK;
}

/* sceVideoOutSubmitChangeBufferAttribute(handle, attributeIndex, attribute) */
static uint64_t vo_change_attr(const uint64_t *a) {
    if (!port_ok(RDI)) return VO_E_INVALID_HANDLE;
    int32_t g = (int32_t)RSI;
    uint64_t attr = RDX;
    if (g < 0 || g >= VO_GROUPS || !vo.group_used[g] || !gok(attr, VO_ATTR_SIZE)) return VO_E_INVALID_VALUE;
    memcpy(vo.group_attr[g], guest + attr, VO_ATTR_SIZE);
#ifdef LIFT_VIDEOCORE
    if (__atomic_load_n(&lift_vc_active, __ATOMIC_ACQUIRE)) {
        LiftVcBufferAttr vc_attr = {get32(attr), get32(attr+4), get32(attr+12), get32(attr+16), get32(attr+20)};
        uint32_t indices[VO_BUFFERS],count=0;
        uint64_t addresses[VO_BUFFERS];
        for (int i=0;i<VO_BUFFERS;i++) if (vo.slot_group[i]==g) {
            indices[count]=(uint32_t)i; addresses[count++]=vo.slot_addr[i];
        }
        lift_mutex_unlock(&g_vo_lock);
        lift_sync_assert_unlocked();
        for (uint32_t i=0;i<count;i++) {
            int rc=lift_vc_register_buffers(indices[i],1,&addresses[i],&vc_attr);
            fprintf(stderr,"LIFT_VC_REGISTER start=%u count=1 rc=%d\n",indices[i],rc);
        }
        lift_mutex_lock(&g_vo_lock);
    }
#endif
    return VO_OK;
}

static LiftCond g_vo_async_cv;
static int g_vo_async_cv_init;
static int async_failed;
static void async_cp_done(const LiftAsyncPresent *p,int rc) {
 uint64_t frame=0;
 lift_mutex_lock(&g_vo_lock);
 /* T4091: the early decision belongs to the request, not to the port. With more
  * than one present in flight the completion of request A must not read the flag
  * another request B overwrote at admission. vo.async_early_notify stays as
  * telemetry (last admitted request) and is no longer read for control flow.
  * Compiled only with the experiment on so the OFF object is unchanged. */
#if LIFT_EXPERIMENT_ASYNC_EARLY_FLIP
 const int early=p->early_notify;
#else
 const int early=vo.async_early_notify;
#endif
#if LIFT_PRESENT_TRACE
 frame=vo.flip_count+(early?0:1);
#endif
 (void)frame;
 if(!early){
  if(vo.flip_pending_num>0)vo.flip_pending_num--;
  if(vo.gc_queue_num>0)vo.gc_queue_num--;
 }
 if(rc){async_failed=rc;}
 else {
  if(!early){
   vo.submit_tsc=p->submit_tsc;vo.flip_count++;present_frame_advance();
   vo.flip_process_time=vo_now_ns()/1000u;vo.flip_tsc=vo_tsc();
   vo.flip_arg=p->arg;vo.current_buffer=p->index;
  }
  if(vo.prev_index!=-1 && !(vo.async_inflight_mask & (1u<<(unsigned)vo.prev_index)))label_set(vo.prev_index,0);
  if(p->index!=-1)label_set(p->index,0);
  vo.prev_index=p->index;
 }
 lift_mutex_unlock(&g_vo_lock);
 PRESENT_TRACE("present_async_cp_done",p->slot,frame,p->index,(uint32_t)(int32_t)rc);
 if(!rc && !early){
  PRESENT_TRACE("present_flip_trigger_enter",p->slot,frame,p->handle,p->index);
  lift_equeue_trigger_flip(p->handle,(uint64_t)p->arg);
  PRESENT_TRACE("present_flip_trigger_leave",p->slot,frame,p->handle,p->index);
 }
}
static void async_finish(const LiftAsyncPresent *p,int rc) {
#if LIFT_PRESENT_TRACE
 const uint64_t wait_gen=lift_async_present_wait_generation?lift_async_present_wait_generation():UINT64_MAX;
 const uint64_t vc_gen=lift_vc_presentation_generation?lift_vc_presentation_generation():UINT64_MAX;
#endif
 lift_mutex_lock(&g_vo_lock);
 if(vo.async_inflight>0)vo.async_inflight--;
 if(p->index>=0 && p->index<VO_BUFFERS)vo.async_inflight_mask&=~(1u<<(unsigned)p->index);
 if(rc)async_failed=rc;
 lift_cond_broadcast(lift_cond_ensure(&g_vo_async_cv,&g_vo_async_cv_init));
 lift_mutex_unlock(&g_vo_lock);
 PRESENT_TRACE("present_async_finish",p->slot,(uint32_t)(int32_t)rc,wait_gen,vc_gen);
}
/* Synchronous flip (driver.cpp SubmitFlip + Flip): status, then release the previous label. */
static uint64_t vo_flip(int32_t handle, int32_t index, int64_t arg, int eop) {
    if (!port_ok((uint64_t)(uint32_t)handle)) VO_FLIP_FAIL(VO_E_INVALID_HANDLE);
    if (index < -1 || index >= VO_BUFFERS) VO_FLIP_FAIL(VO_E_INVALID_INDEX);
    if (index != -1 && vo.slot_group[index] < 0) VO_FLIP_FAIL(VO_E_INVALID_INDEX);
    lift_overlap_event(OV_REQUEST,(uint64_t)(int64_t)index);
    if(lift_async_present_enabled()) {
        if(lift_vc_is_cp_thread()) VO_FLIP_FAIL(VO_E_INVALID_VALUE);
        if(async_failed) VO_FLIP_FAIL(VO_E_INVALID_VALUE);
#if LIFT_EXPERIMENT_ASYNC_EARLY_FLIP && LIFT_EXPERIMENT_EARLY_FLIP_DEFERRED
        const int deferred_ready = !g_early_flip_latched &&
            ((lift_tanda_is_scene_ready && lift_tanda_is_scene_ready()) || vo.flip_count >= 100ull);
#else
        const int deferred_ready = 0;
#endif
        int32_t cap=vo.buf_count>1?(vo.buf_count>VO_BUFFERS?VO_BUFFERS:vo.buf_count):1;
        int waited=0;LiftMainWaitsScope mw={0};
        while(vo.async_inflight>=cap || (index>=0 && (vo.async_inflight_mask & (1u<<(unsigned)index))) ||
              (deferred_ready && vo.async_inflight>0)) {
            if(!waited){waited=1;lift_overlap_dependency(OV_DRAIN_BEGIN);lift_main_waits_enter(&mw,LIFT_MW_VO);}
            lift_cond_wait_ns(lift_cond_ensure(&g_vo_async_cv,&g_vo_async_cv_init),&g_vo_lock,UINT64_MAX);
            if(!port_ok((uint64_t)(uint32_t)handle)){if(waited){lift_main_waits_leave(&mw);lift_overlap_event(OV_DRAIN_END,0);} VO_FLIP_FAIL(VO_E_INVALID_HANDLE);}
            if(index!=-1 && vo.slot_group[index]<0){if(waited){lift_main_waits_leave(&mw);lift_overlap_event(OV_DRAIN_END,0);} VO_FLIP_FAIL(VO_E_INVALID_INDEX);}
            if(async_failed){if(waited){lift_main_waits_leave(&mw);lift_overlap_event(OV_DRAIN_END,0);} VO_FLIP_FAIL(VO_E_INVALID_VALUE);}
            cap=vo.buf_count>1?(vo.buf_count>VO_BUFFERS?VO_BUFFERS:vo.buf_count):1;
        }
        if(waited){lift_main_waits_leave(&mw);lift_overlap_event(OV_DRAIN_END,0);}
#if LIFT_EXPERIMENT_ASYNC_EARLY_FLIP && LIFT_EXPERIMENT_EARLY_FLIP_DEFERRED
        if (deferred_ready) {
            g_early_flip_latched = 1;
        }
        const int early_allowed = g_early_flip_latched;
#else
        const int early_allowed = 1;
#endif
#ifdef LIFT_VIDEOOUT_TEST
        const int early=LIFT_EXPERIMENT_ASYNC_EARLY_FLIP && early_allowed &&
                        (lift_videoout_test_early_override >= 0 ? lift_videoout_test_early_override : cap>=2);
#else
        const int early=LIFT_EXPERIMENT_ASYNC_EARLY_FLIP && early_allowed && cap>=2;
#endif
        LiftAsyncPresent p={handle,index,arg,index>=0?vo.slot_addr[index]:0,vo_tsc(),
#if LIFT_PRESENT_TRACE
                            PRESENT_SLOT()
#endif
                           };
        vo.async_inflight++;
        vo.async_early_notify=early;   /* telemetry only: last admit; never read for control flow */
#if LIFT_EXPERIMENT_ASYNC_EARLY_FLIP
        p.early_notify=early;          /* T4091: this request completes with its own decision */
#endif
        if(index>=0){vo.async_inflight_mask|=(1u<<(unsigned)index);label_set(index,1);}
        vo.flip_pending_num++;vo.gc_queue_num++;
#if LIFT_PRESENT_TRACE
        const int32_t inflight_snap = vo.async_inflight;
        const int32_t buf_count_snap = vo.buf_count;
#endif
        lift_mutex_unlock(&g_vo_lock);lift_sync_assert_unlocked();
#ifdef __SWITCH__
        { extern void lift_overlay_present(uint64_t); lift_overlay_present(vo_now_ns()); }
#endif
        if(lift_pm4_resume)lift_pm4_resume();
#if LIFT_EXPERIMENT_ASYNC_EARLY_FLIP
        /* T4098: freeze the publication watermark at admission, before the guest
         * can enqueue the work the early flip is meant to overlap. New batches get
         * a higher generation, so the worker waits exactly what was submitted
         * before this flip and nothing later (PS4 SubmitFlip semantics). */
        const uint64_t wait_generation = early && lift_vc_presentation_generation
                                       ? lift_vc_presentation_generation() : UINT64_MAX;
#if LIFT_PRESENT_TRACE
        {
            const uint64_t vc_gen=lift_vc_presentation_generation?lift_vc_presentation_generation():UINT64_MAX;
            PRESENT_TRACE("present_vo_admit",p.slot,(uint64_t)(int64_t)index,wait_generation,vc_gen);
            PRESENT_TRACE("present_vo_admit_ctx",
                          vo_trace_pair(p.slot,(uint32_t)handle),
                          vo_trace_pair((uint32_t)index,(uint32_t)buf_count_snap),
                          vo_trace_pair(g_vo_flip_call_op,(uint32_t)inflight_snap),
                          vo_trace_pair((uint32_t)early,(uint32_t)eop));
        }
#endif
        int rc=lift_async_present_submit_ex_gen(&p,wait_generation,async_cp_done,async_finish);
#else
#if LIFT_PRESENT_TRACE
        {
            const uint64_t vc_gen=lift_vc_presentation_generation?lift_vc_presentation_generation():UINT64_MAX;
            PRESENT_TRACE("present_vo_admit",p.slot,(uint64_t)(int64_t)index,UINT64_MAX,vc_gen);
            PRESENT_TRACE("present_vo_admit_ctx",
                          vo_trace_pair(p.slot,(uint32_t)handle),
                          vo_trace_pair((uint32_t)index,(uint32_t)buf_count_snap),
                          vo_trace_pair(g_vo_flip_call_op,(uint32_t)inflight_snap),
                          vo_trace_pair((uint32_t)early,(uint32_t)eop));
        }
#endif
        int rc=lift_async_present_submit_ex(&p,async_cp_done,async_finish);
#endif
        lift_mutex_lock(&g_vo_lock);
        if(rc){
            if(vo.async_inflight>0)vo.async_inflight--;
            if(index>=0){vo.async_inflight_mask&=~(1u<<(unsigned)index);label_set(index,0);}
            if(vo.flip_pending_num>0)vo.flip_pending_num--;
            if(vo.gc_queue_num>0)vo.gc_queue_num--;
            VO_FLIP_FAIL(VO_E_INVALID_VALUE);
        }
        if(early){
            if(vo.flip_pending_num>0)vo.flip_pending_num--;
            if(vo.gc_queue_num>0)vo.gc_queue_num--;
            if(!async_failed){
                vo.submit_tsc=p.submit_tsc;vo.flip_count++;present_frame_advance();
                vo.flip_process_time=vo_now_ns()/1000u;vo.flip_tsc=vo_tsc();
                vo.flip_arg=arg;vo.current_buffer=index;
#if LIFT_PRESENT_TRACE
                uint64_t opt_frame=vo.flip_count;
#endif
                lift_mutex_unlock(&g_vo_lock);lift_sync_assert_unlocked();
                PRESENT_TRACE("present_flip_trigger_enter",PRESENT_SLOT(),opt_frame,handle,index);
                lift_equeue_trigger_flip(handle,(uint64_t)arg);
                PRESENT_TRACE("present_flip_trigger_leave",PRESENT_SLOT(),opt_frame,handle,index);
                lift_mutex_lock(&g_vo_lock);
            }
        }
        return async_failed?VO_E_INVALID_VALUE:VO_OK;
    }
    vo.submit_tsc = vo_tsc();
    vo.flip_count++;present_frame_advance();
#ifdef LIFT_WG_ENABLED
    uint64_t wg_flip_seq=vo.flip_count;
    lift_wg_flip(wg_flip_seq,index,0);
#endif
    vo.flip_process_time = vo_now_ns() / 1000u;
    vo.flip_tsc = vo_tsc();
    vo.flip_arg = arg;
    vo.current_buffer = index;
    vo.flip_pending_num = 0;             /* submitted and completed in the same call */
    vo.gc_queue_num = 0;
    if (vo.prev_index != -1) label_set(vo.prev_index, 0);   /* driver.cpp Flip: always, even same index */
    if (index != -1) label_set(index, 1);
    vo.prev_index = index;
    uint64_t frame_addr=index >= 0 && index < VO_BUFFERS ? vo.slot_addr[index] : 0;
#if LIFT_PRESENT_TRACE
    const uint32_t sync_slot = PRESENT_SLOT();
    const uint64_t sync_seq = vo.flip_count;
    const int32_t sync_buf_count = vo.buf_count;
    const int32_t sync_inflight = vo.async_inflight;
    const unsigned sync_op = g_vo_flip_call_op;
#endif
    lift_mutex_unlock(&g_vo_lock);
    lift_sync_assert_unlocked();
#if LIFT_PRESENT_TRACE
    PRESENT_TRACE("present_vo_sync_flip_enter",
                  vo_trace_pair(sync_slot, (uint32_t)handle),
                  vo_trace_pair((uint32_t)index, (uint32_t)sync_buf_count),
                  vo_trace_pair(sync_op, (uint32_t)sync_inflight),
                  sync_seq);
#endif
#ifdef __SWITCH__
    { extern void lift_overlay_present(uint64_t); lift_overlay_present(vo_now_ns()); }
#endif
    if (lift_pm4_resume) lift_pm4_resume();
    if (lift_render_flip_at) lift_render_flip_at(index,arg,frame_addr);
    else {
        if (lift_render_set_flip_addr) lift_render_set_flip_addr(frame_addr);
        if (lift_render_flip) lift_render_flip(index,arg);
    }   /* render job: pm4 streams since the last flip */
#ifdef LIFT_VIDEOCORE
    /* #491: the #440 sink completes the present synchronously before returning;
     * vo.labels is read under the VO lock (released again before equeue). */
    if (index != -1 && __atomic_load_n(&lift_vc_active, __ATOMIC_ACQUIRE)) {
        lift_mutex_lock(&g_vo_lock); label_set(index, 0); lift_mutex_unlock(&g_vo_lock);
    }
#endif
    lift_equeue_trigger_flip(handle, (uint64_t)arg);   /* driver.cpp Flip: flip events of the port */
#if LIFT_PRESENT_TRACE
    PRESENT_TRACE("present_vo_sync_flip_leave",
                  vo_trace_pair(sync_slot, (uint32_t)handle),
                  vo_trace_pair((uint32_t)index, (uint32_t)sync_buf_count),
                  vo_trace_pair(sync_op, (uint32_t)sync_inflight),
                  sync_seq);
#endif
    lift_mutex_lock(&g_vo_lock);
    (void)eop;
#ifdef LIFT_WG_ENABLED
    lift_wg_flip(wg_flip_seq,index,1);
#endif
    return VO_OK;
}

/* sceVideoOutGetFlipStatus(handle, FlipStatus *) - 64-byte layout of video_out.h */
static uint64_t vo_flip_status(const uint64_t *a) {
    uint64_t p = RSI;
    if (!p) return VO_E_INVALID_ADDRESS;
    if (!port_ok(RDI)) return VO_E_INVALID_HANDLE;
    if (!gok(p, 64)) return VO_E_INVALID_ADDRESS;
    put64(p + 0, vo.flip_count);
    put64(p + 8, vo.flip_process_time);
    put64(p + 16, vo.flip_tsc);
    put64(p + 24, (uint64_t)vo.flip_arg);
    put64(p + 32, vo.submit_tsc);
    put64(p + 40, 0);
    put32(p + 48, (uint32_t)vo.gc_queue_num);
    put32(p + 52, (uint32_t)vo.flip_pending_num);
    put32(p + 56, (uint32_t)vo.current_buffer);
    put32(p + 60, 0);
    return VO_OK;
}

/* sceVideoOutGetVblankStatus(handle, SceVideoOutVblankStatus *) - 40 bytes */
static uint64_t vo_vblank_status(const uint64_t *a) {
    uint64_t p = RSI;
    if (!p) return VO_E_INVALID_ADDRESS;
    if (!port_ok(RDI)) return VO_E_INVALID_HANDLE;
    if (!gok(p, 40)) return VO_E_INVALID_ADDRESS;
    put64(p + 0, vo_vblank_count());
    put64(p + 8, vo_now_ns() / 1000u);
    put64(p + 16, vo_tsc());
    put64(p + 24, 0);
    put64(p + 32, 0);
    return VO_OK;
}

/* sceVideoOutWaitVblank(handle): returns at the next 59.94 Hz boundary, yielding meanwhile. */
static uint64_t vo_wait_vblank(const uint64_t *a) {
    if (!port_ok(RDI)) return VO_E_INVALID_HANDLE;
    uint64_t target = (vo_vblank_count() + 1) * VO_VBLANK_NS + vo.t0_ns;
    lift_mutex_unlock(&g_vo_lock);
    lift_sync_assert_unlocked();
    if (vo_now_ns() < target) {
        lift_overlap_dependency(OV_VO_BEGIN);
        LiftMainWaitsScope mw = {0};
        lift_main_waits_enter(&mw, LIFT_MW_VO);
        uint64_t wt=lift_wait_enter(LIFT_WAIT_VBLANK);
        extern int lift_leaving(void) __attribute__((weak));
        while (vo_now_ns() < target && !(lift_leaving && lift_leaving())) me1_yield();
        lift_wait_leave(LIFT_WAIT_VBLANK,wt);
        lift_main_waits_leave(&mw);
        lift_overlap_event(OV_VO_END, 0);
    }
    lift_mutex_lock(&g_vo_lock);
    return VO_OK;
}

/* sceVideoOutGetResolutionStatus(handle, SceVideoOutResolutionStatus *) */
static uint64_t vo_resolution(const uint64_t *a) {
    uint64_t p = RSI;
    if (!port_ok(RDI)) return VO_E_INVALID_HANDLE;
    if (!gok(p, 44)) return VO_E_INVALID_ADDRESS;
    put32(p + 0, VO_WIDTH); put32(p + 4, VO_HEIGHT);           /* full */
    put32(p + 8, VO_WIDTH); put32(p + 12, VO_HEIGHT);          /* pane */
    put64(p + 16, 3);                                         /* SCE_VIDEO_OUT_REFRESH_RATE_59_94HZ */
    float inch = 50.0f; memcpy(guest + p + 24, &inch, 4);
    memset(guest + p + 28, 0, 16);                            /* flags, reserved */
    return VO_OK;
}

/* sceGnmInsertWaitFlipDone(cmdbuf, size, videoOutHandle, displayBufferIndex): WAIT_REG_MEM
 * (mem, ==, ref 0) on labels[buf]; PM4 type-3 header 0xC0053C00 = WAIT_REG_MEM, 5 dwords. */
static int gnm_wait_flip_done(const uint64_t *a, uint64_t *ret) {
    uint64_t c = RDI;
    uint32_t size = (uint32_t)RSI, buf = (uint32_t)RCX;
    if (!port_ok(RDX) || !vo.labels) { *ret = (uint64_t)-1; return 1; }
    if (size != 7 || !gok(c, 28) || buf >= VO_BUFFERS) { *ret = (uint64_t)-1; return 1; }
    uint64_t addr = (vo.labels + 8ull * buf) & ~3ull;
    put32(c + 0, 0xC0053C00u);
    put32(c + 4, 0x13u);                 /* memory space, function "equal" */
    put32(c + 8, (uint32_t)addr);
    put32(c + 12, (uint32_t)(addr >> 32));
    put32(c + 16, 0);                    /* reference */
    put32(c + 20, 0xffffffffu);          /* mask */
    put32(c + 24, 10);                   /* poll interval */
    *ret = 0;
    return 1;
}

static int vo_gnm_unlocked(const char *name,const uint64_t *a,uint64_t *ret) {
 lift_mutex_unlock(&g_vo_lock); lift_sync_assert_unlocked();
 int handled=me1_gnm_dispatch(name,a,ret);
 lift_mutex_lock(&g_vo_lock); return handled;
}

static int seq(const char *n, const char *s) { return strcmp(n, s) == 0; }

/* sceGnmSubmitAndFlipCommandBuffers(count, dcbs, dcb_sizes, ccbs, ccb_sizes, vo_handle,
 * buffer_index, flip_mode, flip_arg) and the ForWorkload variant (workload first, so every
 * argument shifts by one). The first six arguments are registers; the rest are on the guest
 * stack above the return address (a[7] = RSP). Like shadPS4 the command buffers are submitted
 * first and the flip (SubmitFlip: event, labels) follows; a failed submit skips the flip. */
static uint64_t gnm_submit_and_flip(const char *name, const uint64_t *a, int workload) {
    uint64_t r = 0;
    if (!vo_gnm_unlocked(name, a, &r)) VO_GNM_SKIP(workload ? UINT32_MAX : (uint32_t)R9, VO_E_INVALID_VALUE);
    if ((int64_t)r != 0) VO_GNM_SKIP(workload ? UINT32_MAX : (uint32_t)R9, r);                       /* enqueue failed: no flip */
    const uint64_t sp = a[7];
    const uint64_t nstack = workload ? 4 : 3;            /* handle?, index, mode, arg */
    if (sp == 0 || !gok(sp + 8, 8 * nstack)) VO_GNM_SKIP(workload ? UINT32_MAX : (uint32_t)R9, VO_E_INVALID_ADDRESS);
    const uint32_t handle = workload ? (uint32_t)get64(sp + 8) : (uint32_t)R9;
    const uint64_t k = workload ? 1 : 0;                 /* index of buffer_index among the stack slots */
    const int32_t index = (int32_t)get64(sp + 8 + 8 * k);
    /* flip_mode (slot k+1) is accepted and ignored: every flip completes immediately */
    const int64_t arg = (int64_t)get64(sp + 8 + 8 * (k + 2));
    return vo_flip((int32_t)handle, index, arg, 0);
}

/* Returns 1 if `name` was handled (*ret = RAX). a[] as in hle_dispatch. */
static int videoout_dispatch_locked(const char *name, const uint64_t *a, uint64_t *ret,unsigned operation) {
    if (name[0] != 's' || name[1] != 'c' || name[2] != 'e') return 0;
    if ((operation==LIFT_OP_sceGnmInsertWaitFlipDone)) return gnm_wait_flip_done(a, ret);
    if ((operation==LIFT_OP_sceGnmSubmitAndFlipCommandBuffers)) {
#if defined(LIFT_VC_INVAL_TLS_COALESCE) && LIFT_VC_INVAL_TLS_COALESCE
        lift_vc_invalidate_tls_flush_safe();
#endif
#if LIFT_PRESENT_TRACE
        g_vo_flip_call_op = operation;
#endif
        LiftMainWaitsScope mw={0}; lift_main_waits_enter(&mw,LIFT_MW_VO); uint64_t wt=lift_wait_enter(LIFT_WAIT_SUBMIT_FLIP); *ret = gnm_submit_and_flip(name, a, 0); lift_wait_leave(LIFT_WAIT_SUBMIT_FLIP,wt); lift_main_waits_leave(&mw);
#if LIFT_PRESENT_TRACE
        g_vo_flip_call_op = 0;
#endif
        return 1;
    }
    if ((operation==LIFT_OP_sceGnmSubmitAndFlipCommandBuffersForWorkload)) {
#if defined(LIFT_VC_INVAL_TLS_COALESCE) && LIFT_VC_INVAL_TLS_COALESCE
        lift_vc_invalidate_tls_flush_safe();
#endif
#if LIFT_PRESENT_TRACE
        g_vo_flip_call_op = operation;
#endif
        LiftMainWaitsScope mw={0}; lift_main_waits_enter(&mw,LIFT_MW_VO); uint64_t wt=lift_wait_enter(LIFT_WAIT_SUBMIT_FLIP); *ret = gnm_submit_and_flip(name, a, 1); lift_wait_leave(LIFT_WAIT_SUBMIT_FLIP,wt); lift_main_waits_leave(&mw);
#if LIFT_PRESENT_TRACE
        g_vo_flip_call_op = 0;
#endif
        return 1;
    }
    if (strncmp(name, "sceVideoOut", 11) != 0) return 0;
    const char *n = name + 11;
    uint64_t r, ignored;
    if ((operation==LIFT_OP_sceVideoOutOpen)) r = vo_open(a);
    else if ((operation==LIFT_OP_sceVideoOutClose)) {
        if (port_ok(RDI)) {
#if LIFT_PRESENT_TRACE
            const int32_t old_buf_count = vo.buf_count;
            const int32_t inflight_snap = vo.async_inflight;
#endif
            reset_port();
#if LIFT_PRESENT_TRACE
            PRESENT_TRACE("present_vo_close",
                          vo_trace_pair(PRESENT_SLOT(), (uint32_t)(int32_t)RDI),
                          vo_trace_pair((uint32_t)old_buf_count, (uint32_t)vo.buf_count),
                          vo_trace_pair(LIFT_OP_sceVideoOutClose, (uint32_t)inflight_snap),
                          0);
#endif
        }
        r = VO_OK;
    }
    else if ((operation==LIFT_OP_sceVideoOutRegisterBuffers)) {
        r = vo_register(a);
        if (r < VO_GROUPS) (void)vo_gnm_unlocked(name, a, &ignored);   /* keep the observer */
    }
    else if ((operation==LIFT_OP_sceVideoOutUnregisterBuffers)) r = vo_unregister(a);
    else if ((operation==LIFT_OP_sceVideoOutSubmitChangeBufferAttribute)) r = vo_change_attr(a);
    else if ((operation==LIFT_OP_sceVideoOutGetBufferLabelAddress)) {
        if (!RSI || !gok(RSI, 8)) r = VO_E_INVALID_ADDRESS;
        else if (!port_ok(RDI)) r = VO_E_INVALID_HANDLE;
        else { put64(RSI, vo.labels); r = 16; }
    }
    else if ((operation==LIFT_OP_sceVideoOutSubmitFlip)) {
        /* (handle, bufferIndex, flipMode, flipArg) */
#if defined(LIFT_VC_INVAL_TLS_COALESCE) && LIFT_VC_INVAL_TLS_COALESCE
        lift_vc_invalidate_tls_flush_safe();
#endif
#if LIFT_PRESENT_TRACE
        g_vo_flip_call_op = operation;
#endif
        LiftMainWaitsScope mw={0}; lift_main_waits_enter(&mw,LIFT_MW_VO);
        uint64_t wt=lift_wait_enter(LIFT_WAIT_SUBMIT_FLIP);
        r = vo_flip((int32_t)RDI, (int32_t)RSI, (int64_t)RCX, 0);
        lift_wait_leave(LIFT_WAIT_SUBMIT_FLIP,wt);
        lift_main_waits_leave(&mw);
#if LIFT_PRESENT_TRACE
        g_vo_flip_call_op = 0;
#endif
        if (r == VO_OK) (void)vo_gnm_unlocked(name, a, &ignored);      /* hash, live feed, flip event */
    }
    else if ((operation==LIFT_OP_sceVideoOutSubmitEopFlip)) {
        /* (handle, buf_id, mode, flip_arg, void **unk) */
#if defined(LIFT_VC_INVAL_TLS_COALESCE) && LIFT_VC_INVAL_TLS_COALESCE
        lift_vc_invalidate_tls_flush_safe();
#endif
#if LIFT_PRESENT_TRACE
        g_vo_flip_call_op = operation;
#endif
        LiftMainWaitsScope mw={0}; lift_main_waits_enter(&mw,LIFT_MW_VO);
        r = vo_flip((int32_t)RDI, (int32_t)RSI, (int64_t)RCX, 1);
        lift_main_waits_leave(&mw);
#if LIFT_PRESENT_TRACE
        g_vo_flip_call_op = 0;
#endif
    }
    else if ((operation==LIFT_OP_sceVideoOutGetFlipStatus)) r = vo_flip_status(a);
    else if ((operation==LIFT_OP_sceVideoOutIsFlipPending)) r = port_ok(RDI) ? (uint64_t)(uint32_t)vo.flip_pending_num : VO_E_INVALID_HANDLE;
    else if ((operation==LIFT_OP_sceVideoOutGetVblankStatus)) r = vo_vblank_status(a);
    else if ((operation==LIFT_OP_sceVideoOutWaitVblank)) r = vo_wait_vblank(a);
    else if ((operation==LIFT_OP_sceVideoOutGetResolutionStatus)) r = vo_resolution(a);
    else if ((operation==LIFT_OP_sceVideoOutConfigureOutputMode_)) {
        /* (handle, reserved, const Mode *, options, size_mode, size_options) */
        if (!port_ok(RDI)) r = VO_E_INVALID_HANDLE;
        else if ((uint32_t)RSI != 0) r = VO_E_INVALID_VALUE;
        else r = VO_OK;
    }
    else if ((operation==LIFT_OP_sceVideoOutModeSetAny_)) {
        /* (Mode *mode, u32 size): all fields "any" (0xff), then mode->size = size */
        uint32_t size = (uint32_t)RSI;
        if (gok(RDI, size) && size >= 4) { memset(guest + RDI, 0xff, size); put32(RDI, size); }
        r = VO_OK;
    }
    else if ((operation==LIFT_OP_sceVideoOutGetDeviceCapabilityInfo_)) {
        if (gok(RSI, 8)) put64(RSI, 0);   /* no HDR */
        r = VO_OK;
    }
    else return 0;
    *ret = r;
    return 1;
}

unsigned lift_videoout_resolve(const char *name) {
 if(!name)return 0;
 if(!strcmp(name,"sceGnmInsertWaitFlipDone"))return LIFT_OP_sceGnmInsertWaitFlipDone;
 if(!strcmp(name,"sceGnmSubmitAndFlipCommandBuffers"))return LIFT_OP_sceGnmSubmitAndFlipCommandBuffers;
 if(!strcmp(name,"sceGnmSubmitAndFlipCommandBuffersForWorkload"))return LIFT_OP_sceGnmSubmitAndFlipCommandBuffersForWorkload;
 if(!strcmp(name,"sceVideoOutClose"))return LIFT_OP_sceVideoOutClose;
 if(!strcmp(name,"sceVideoOutConfigureOutputMode_"))return LIFT_OP_sceVideoOutConfigureOutputMode_;
 if(!strcmp(name,"sceVideoOutGetBufferLabelAddress"))return LIFT_OP_sceVideoOutGetBufferLabelAddress;
 if(!strcmp(name,"sceVideoOutGetDeviceCapabilityInfo_"))return LIFT_OP_sceVideoOutGetDeviceCapabilityInfo_;
 if(!strcmp(name,"sceVideoOutGetFlipStatus"))return LIFT_OP_sceVideoOutGetFlipStatus;
 if(!strcmp(name,"sceVideoOutGetResolutionStatus"))return LIFT_OP_sceVideoOutGetResolutionStatus;
 if(!strcmp(name,"sceVideoOutGetVblankStatus"))return LIFT_OP_sceVideoOutGetVblankStatus;
 if(!strcmp(name,"sceVideoOutIsFlipPending"))return LIFT_OP_sceVideoOutIsFlipPending;
 if(!strcmp(name,"sceVideoOutModeSetAny_"))return LIFT_OP_sceVideoOutModeSetAny_;
 if(!strcmp(name,"sceVideoOutOpen"))return LIFT_OP_sceVideoOutOpen;
 if(!strcmp(name,"sceVideoOutRegisterBuffers"))return LIFT_OP_sceVideoOutRegisterBuffers;
 if(!strcmp(name,"sceVideoOutSubmitChangeBufferAttribute"))return LIFT_OP_sceVideoOutSubmitChangeBufferAttribute;
 if(!strcmp(name,"sceVideoOutSubmitEopFlip"))return LIFT_OP_sceVideoOutSubmitEopFlip;
 if(!strcmp(name,"sceVideoOutSubmitFlip"))return LIFT_OP_sceVideoOutSubmitFlip;
 if(!strcmp(name,"sceVideoOutUnregisterBuffers"))return LIFT_OP_sceVideoOutUnregisterBuffers;
 if(!strcmp(name,"sceVideoOutWaitVblank"))return LIFT_OP_sceVideoOutWaitVblank;
 return 0;
}
int lift_videoout_dispatch(const char *name,const uint64_t *a,uint64_t *ret) {return lift_videoout_dispatch_op(lift_videoout_resolve(name),name,a,ret);}
static int vo_is_nonblocking_query(unsigned operation) {
 return operation==LIFT_OP_sceGnmInsertWaitFlipDone ||
        operation==LIFT_OP_sceVideoOutGetFlipStatus ||
        operation==LIFT_OP_sceVideoOutIsFlipPending ||
        operation==LIFT_OP_sceVideoOutGetVblankStatus ||
        operation==LIFT_OP_sceVideoOutGetResolutionStatus ||
        operation==LIFT_OP_sceVideoOutGetBufferLabelAddress ||
        operation==LIFT_OP_sceVideoOutConfigureOutputMode_ ||
        operation==LIFT_OP_sceVideoOutModeSetAny_ ||
        operation==LIFT_OP_sceVideoOutGetDeviceCapabilityInfo_;
}
int lift_videoout_dispatch_op(unsigned operation,const char *name,const uint64_t *a,uint64_t *ret) {
 if(!operation)return 0;
 const int diag_flip=operation==LIFT_OP_sceVideoOutSubmitFlip || operation==LIFT_OP_sceVideoOutSubmitEopFlip || operation==LIFT_OP_sceGnmSubmitAndFlipCommandBuffers || operation==LIFT_OP_sceGnmSubmitAndFlipCommandBuffersForWorkload;
 if(diag_flip)lift_overlap_admit(operation);
 /* Only the principal may admit the experiment. CP callback returns an error
    before taking the gate; it cannot wait for itself through close/backpressure. */
 static pthread_mutex_t admission=PTHREAD_MUTEX_INITIALIZER;
 const int experiment=lift_async_present_enabled();
 const int drain_op=operation==LIFT_OP_sceVideoOutOpen || operation==LIFT_OP_sceVideoOutClose || operation==LIFT_OP_sceVideoOutRegisterBuffers || operation==LIFT_OP_sceVideoOutUnregisterBuffers || operation==LIFT_OP_sceVideoOutSubmitChangeBufferAttribute;
 const int serialize=drain_op || (experiment && diag_flip);
 if(serialize && lift_vc_is_cp_thread()){
#if LIFT_PRESENT_TRACE
  if(diag_flip){
   const int32_t cp_handle=(operation==LIFT_OP_sceVideoOutSubmitFlip||operation==LIFT_OP_sceVideoOutSubmitEopFlip)?(int32_t)RDI:(operation==LIFT_OP_sceGnmSubmitAndFlipCommandBuffers?(int32_t)R9:-1);
   const int32_t cp_index=(operation==LIFT_OP_sceVideoOutSubmitFlip||operation==LIFT_OP_sceVideoOutSubmitEopFlip)?(int32_t)RSI:-1;
   PRESENT_TRACE("present_vo_flip_cp_reject",
                 vo_trace_pair(PRESENT_SLOT(),(uint32_t)cp_handle),
                 vo_trace_pair((uint32_t)cp_index,(uint32_t)__atomic_load_n(&vo.buf_count,__ATOMIC_RELAXED)),
                 vo_trace_pair(operation,(uint32_t)__atomic_load_n(&vo.async_inflight,__ATOMIC_RELAXED)),
                 (uint64_t)VO_E_INVALID_VALUE);
  }
#endif
  *ret=VO_E_INVALID_VALUE;if(diag_flip)lift_overlap_return(*ret);return 1;
 }
 if(serialize){
  if(pthread_mutex_trylock(&admission)!=0){
   lift_overlap_dependency(OV_GATE_BEGIN);
   LiftMainWaitsScope adm_mw={0};lift_main_waits_enter(&adm_mw,LIFT_MW_VO);
   pthread_mutex_lock(&admission);
   lift_main_waits_leave(&adm_mw);lift_overlap_event(OV_GATE_END,0);
  }
  if(drain_op)lift_async_present_drain_all();
 }
 const int query=vo_is_nonblocking_query(operation);
 if(!lift_mutex_try_lock(&g_vo_lock)){
  if(!query)lift_overlap_dependency(OV_VO_BEGIN);
  LiftMainWaitsScope vo_mw={0};lift_main_waits_enter(&vo_mw,LIFT_MW_VO);
  lift_mutex_lock(&g_vo_lock);
  lift_main_waits_leave(&vo_mw);
  if(!query)lift_overlap_event(OV_VO_END,0);
 }
 int handled=videoout_dispatch_locked(name,a,ret,operation);
 lift_mutex_unlock(&g_vo_lock);
 if(serialize)pthread_mutex_unlock(&admission);
 if(diag_flip)lift_overlap_return(*ret);
 return handled;
}

#if LIFT_PRESENT_TRACE
/* T4097: read-only snapshot for the async-present watchdog thread (lift_async_present.c).
 * No lock and no GPU call on purpose: a stopped CP may hold g_vo_lock forever and the
 * line still has to say whether the process is alive. Racy by design, diagnostic only. */
void lift_videoout_present_trace(uint64_t *flips,uint64_t *pending,uint64_t *inflight,uint64_t *mask)
{
 *flips=__atomic_load_n(&vo.flip_count,__ATOMIC_RELAXED);
 *pending=(uint64_t)(uint32_t)__atomic_load_n(&vo.flip_pending_num,__ATOMIC_RELAXED);
 *inflight=(uint64_t)(uint32_t)__atomic_load_n(&vo.async_inflight,__ATOMIC_RELAXED);
 *mask=(uint64_t)__atomic_load_n(&vo.async_inflight_mask,__ATOMIC_RELAXED);
}
#endif
