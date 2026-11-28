// SPDX-License-Identifier: GPL-2.0-or-later
#include "guest_context.h"
#if __STDC_HOSTED__
#define CONTEXT_TLS _Thread_local
#else
/* Freestanding single-CPU boot has no OS TLS; fibers still own their storage. */
#define CONTEXT_TLS
#endif
/* The main context also covers guest entry before scheduler initialization.
 * Each OS thread owns its pointer; cooperative fibers own their context storage. */
CONTEXT_TLS LiftGuestContext lift_host_main_context_v2 = {
    .fpu_cw=0x37f, .mxcsr=0x1f80, .arm_nzcv=0x20000000u
};
CONTEXT_TLS LiftGuestContext *lift_host_active_context_v2;
LiftGuestContext *lift_guest_context_current(void) {
    return lift_host_active_context_v2 ? lift_host_active_context_v2 : &lift_host_main_context_v2;
}
void lift_guest_context_activate(LiftGuestContext *context) {
    lift_host_active_context_v2=context;
}
void lift_guest_context_reset(LiftGuestContext *context) {
    for(size_t i=0;i<sizeof(*context);i++)((unsigned char*)context)[i]=0;
    context->fpu_cw=0x37f;context->mxcsr=0x1f80;context->arm_nzcv=0x20000000u;
}

#ifdef LIFT_BOUNDARY_DIAG
#include "boundary_diag.h"
_Thread_local LiftBoundary *lift_boundary_tls;
LiftBoundary lift_boundary_records[LIFT_BOUNDARY_SLOTS];
uint64_t lift_boundary_next;
int lift_boundary_snapshot(unsigned index,LiftBoundary *out) {
    if(index>=LIFT_BOUNDARY_SLOTS)return 0;
    const uint64_t *src=lift_boundary_records[index].words;
    uint64_t *dst=out->words;
    for(unsigned retry=0;retry<8;retry++){
        uint64_t seq=__atomic_load_n(src,__ATOMIC_ACQUIRE);
        if(!seq || (seq&1))continue;
        for(unsigned j=1;j<16;j++)dst[j]=__atomic_load_n(src+j,__ATOMIC_RELAXED);
        __atomic_thread_fence(__ATOMIC_ACQUIRE);
        if(seq==__atomic_load_n(src,__ATOMIC_RELAXED)){dst[0]=seq;return 1;}
    }
    return 0; // busy/unused explicitly reported; never block the sampler
}
int lift_boundary_stalled(uint64_t ms,uint64_t frames) {
    static uint64_t last_ms,last_frames;static int started,reported;
    if(reported)return 0;
    if(!started || frames!=last_frames){started=1;last_ms=ms;last_frames=frames;return 0;}
    if(ms-last_ms<20000)return 0;
    reported=1;return 1;
}
#endif
