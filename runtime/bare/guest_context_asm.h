#include "guest_context_abi.h"
// SPDX-License-Identifier: GPL-2.0-or-later
// Host prefix mirrors are materialized at canonical C=!CF boundaries.
// Scratch x5 only. Preserves NZCV; PF/AF/DF already live in this host context.
.macro LIFT_MATERIALIZE_GUEST_FLAGS ctx, flags
    str \flags, [\ctx, #0x330]
    ubfx x5, \flags, #29, #1
    eor x5, x5, #1
    strb w5, [\ctx, #0x98]
    ubfx x5, \flags, #30, #1
    strb w5, [\ctx, #0x99]
    ubfx x5, \flags, #31, #1
    strb w5, [\ctx, #0x9a]
    ubfx x5, \flags, #28, #1
    strb w5, [\ctx, #0x9b]
.endm

// ABI3: x18 caches the current TLS context only while executing guest code.
// x16/LR are live at these boundaries. The v2 getter has no other effects.
.macro LIFT_REFRESH_CONTEXT
    LIFT_BOUNDARY 2 // host returned; x18 may be clobbered
    stp x16,x30,[sp,#-16]!
#ifdef LIFT_CONTEXT_POISON
    mov x18,#0xdead
#endif
    bl _recomp_guest_context_v2
    mov x18,x16
#ifdef LIFT_CONTEXT_ASSERT
    bl _recomp_guest_context_v2
    eor x16,x16,x18
    cbz x16,.Lctx_ok\@
    brk #0x823
.Lctx_ok\@:
#endif
    ldp x16,x30,[sp],#16
    LIFT_BOUNDARY 3 // refreshed, about to resume guest
.endm

// Independent consumer assertion. EOR/CBZ leave guest NZCV unchanged.
.macro LIFT_CHECK_CONTEXT
#ifdef LIFT_CONTEXT_ASSERT
    stp x16,x30,[sp,#-16]!
    bl _recomp_guest_context_v2
    eor x16,x16,x18
    cbz x16,.Lctx_checked\@
    brk #0x823
.Lctx_checked\@:
    ldp x16,x30,[sp],#16
#endif
.endm

// T868: bounded breadcrumbs. x16/x17/LR and every architectural state are preserved.
.macro LIFT_BOUNDARY tag
#ifdef LIFT_BOUNDARY_DIAG
    stp x16,x17,[sp,#-32]!
    str x30,[sp,#16]
    mov x16,#\tag
    mov x17,x30
    bl lift_boundary_publish
    ldr x30,[sp,#16]
    ldp x16,x17,[sp],#32
#endif
.endm
