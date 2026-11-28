#include "guest_context_abi.h"
// SPDX-License-Identifier: GPL-2.0-or-later
// ABI v2: x16 output only; no calls, stack, vectors, FP or NZCV writes.
// Switch sequence matches linked libnx __aarch64_read_tp (ThreadVars TP at TLS+504).
.macro LIFT_HOST_TP
#ifdef __SWITCH__
    mrs x16, tpidrro_el0
    ldr x16, [x16, #504]
#else
    mrs x16, tpidr_el0
#endif
.endm
.text
.global _recomp_guest_context_v2
.p2align 2
_recomp_guest_context_v2:
#if defined(__linux__) || defined(__SWITCH__)
    LIFT_HOST_TP
    add x16, x16, #:tprel_hi12:lift_host_active_context_v2
    add x16, x16, #:tprel_lo12_nc:lift_host_active_context_v2
    ldr x16, [x16]
    cbnz x16, 1f
    LIFT_HOST_TP
    add x16, x16, #:tprel_hi12:lift_host_main_context_v2
    add x16, x16, #:tprel_lo12_nc:lift_host_main_context_v2
#else
    adrp x16, lift_host_active_context_v2
    ldr x16, [x16, :lo12:lift_host_active_context_v2]
    cbnz x16, 1f
    adrp x16, lift_host_main_context_v2
    add x16, x16, :lo12:lift_host_main_context_v2
#endif
1:
    ret

#ifdef LIFT_BOUNDARY_DIAG
// No host calls, SIMD/FP access or waits. One writer per OS TLS owner.
// x16=tag, x17=last known caller LR; x30=boundary call return (host PC).
.global lift_boundary_publish
lift_boundary_publish:
    stp x0,x1,[sp,#-80]!
    stp x2,x3,[sp,#16]
    stp x4,x5,[sp,#32]
    stp x16,x30,[sp,#48]
    mrs x0,nzcv
    str x0,[sp,#64]
    bl _recomp_guest_context_v2
    mov x0,x16
    LIFT_HOST_TP
    mov x5,x16
    add x1,x16,#:tprel_hi12:lift_boundary_tls
    add x1,x1,#:tprel_lo12_nc:lift_boundary_tls
    ldr x2,[x1]
    tbnz x2,#63,4f
    cbnz x2,3f
    adrp x2,lift_boundary_next
    add x2,x2,:lo12:lift_boundary_next
1:  ldxr x3,[x2]
    add x4,x3,#1
    stxr w16,x4,[x2]
    cbnz w16,1b
    cmp x3,#64
    b.lo 2f
    mov x3,#-1
    str x3,[x1]
    b 4f
2:
    adrp x2,lift_boundary_records
    add x2,x2,:lo12:lift_boundary_records
    add x2,x2,x3,lsl #7
    str x2,[x1]
3:  ldr x3,[x2]
    add x3,x3,#1
    str x3,[x2]
    dmb ish // odd must be visible before any payload changes
    ldr x4,[sp,#48]
    str x4,[x2,#8]
    stp x0,x18,[x2,#16]
    ldr x4,[sp,#56]
    sub x4,x4,#4
    stp x4,x17,[x2,#32]
    stp x26,x27,[x2,#48]
    stp x28,x5,[x2,#64]
    ldr x4,[sp,#64]
    str x4,[x2,#80]
    add x3,x3,#1
    stlr x3,[x2]
4:  ldr x0,[sp,#64]
    msr nzcv,x0
    ldp x16,x30,[sp,#48]
    ldp x4,x5,[sp,#32]
    ldp x2,x3,[sp,#16]
    ldp x0,x1,[sp],#80
    ret
#endif
