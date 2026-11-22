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
static CONTEXT_TLS LiftGuestContext main_context = {
    .fpu_cw=0x37f, .mxcsr=0x1f80, .arm_nzcv=0x20000000u
};
static CONTEXT_TLS LiftGuestContext *active_context;
LiftGuestContext *lift_guest_context_current(void) {
    return active_context ? active_context : &main_context;
}
void lift_guest_context_activate(LiftGuestContext *context) {
    active_context=context;
}
void lift_guest_context_reset(LiftGuestContext *context) {
    for(size_t i=0;i<sizeof(*context);i++)((unsigned char*)context)[i]=0;
    context->fpu_cw=0x37f;context->mxcsr=0x1f80;context->arm_nzcv=0x20000000u;
}
