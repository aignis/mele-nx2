// SPDX-License-Identifier: GPL-3.0-or-later
#include "guest_context_asm.h"
#include "hle_call.h"
// Each invocation owns arguments, return channels and live guest state on SP.
// No mutable process/TLS mailbox is involved, including nested callbacks/yields.
.text
.macro HLE_SAVE scalar=0
    sub sp,sp,#HLE_BRIDGE_SIZE
    str x0,[sp,#736]
    str x1,[sp,#744]
    str x2,[sp,#752]
    str x3,[sp,#760]
    str x4,[sp,#768]
    str x5,[sp,#776]
    str x6,[sp,#784]
    str x7,[sp,#792]
    str x16,[sp,#800]
    str x17,[sp,#808]
    str x18,[sp,#816]
    str x29,[sp,#824]
    mrs x16,nzcv
    str x16,[sp,#832]
    mrs x16,fpcr
    mrs x17,fpsr
    str x16,[sp,#720]
    str x17,[sp,#728]
    stp x19,x20,[sp,#0]
    stp x21,x22,[sp,#16]
    stp x23,x24,[sp,#32]
    stp x25,x26,[sp,#48]
    str x30,[sp,#64]
    str xzr,[sp,#72]
    stp x8,x9,[sp,#80]
    stp x10,x11,[sp,#96]
    stp x12,x13,[sp,#112]
    stp x14,x15,[sp,#128]
    stp x27,x28,[sp,#144]
    stp xzr,xzr,[sp,#160]
.if !\scalar
    stp q0,q1,[sp,#176]
    stp q2,q3,[sp,#208]
    stp q4,q5,[sp,#240]
    stp q6,q7,[sp,#272]
.endif
    stp xzr,xzr,[sp,#304]
    stp xzr,xzr,[sp,#320]
.if !\scalar
    stp q8,q9,[sp,#336]
    stp q10,q11,[sp,#368]
    stp q12,q13,[sp,#400]
    stp q14,q15,[sp,#432]
    stp q16,q17,[sp,#464]
    stp q18,q19,[sp,#496]
    stp q20,q21,[sp,#528]
    stp q22,q23,[sp,#560]
    stp q24,q25,[sp,#592]
    stp q26,q27,[sp,#624]
    stp q28,q29,[sp,#656]
    stp q30,q31,[sp,#688]
.endif
    bl _recomp_guest_context_v2
    ldr x3,[sp,#832]
    LIFT_MATERIALIZE_GUEST_FLAGS x16,x3
    ldr x3,[x16,#0x98]
    str x3,[sp,#840]
.endm
.macro HLE_RETURN scalar=0, consume=1
    // Callbacks/scheduler initialization may rebind the active CPU context.
    // Restore this activation's flag prefix into the context active on return.
    bl _recomp_guest_context_v2
    ldr x3,[sp,#840]
    str x3,[x16,#0x98]
    ldr x3,[sp,#832]
    LIFT_MATERIALIZE_GUEST_FLAGS x16,x3
.if !\scalar
    ldp q0,q1,[sp,#176]
    ldp q2,q3,[sp,#208]
    ldp q4,q5,[sp,#240]
    ldp q6,q7,[sp,#272]
    ldp q8,q9,[sp,#336]
    ldp q10,q11,[sp,#368]
    ldp q12,q13,[sp,#400]
    ldp q14,q15,[sp,#432]
    ldp q16,q17,[sp,#464]
    ldp q18,q19,[sp,#496]
    ldp q20,q21,[sp,#528]
    ldp q22,q23,[sp,#560]
    ldp q24,q25,[sp,#592]
    ldp q26,q27,[sp,#624]
    ldp q28,q29,[sp,#656]
    ldp q30,q31,[sp,#688]
.endif
    ldr x16,[sp,#720]
    ldr x17,[sp,#728]
    msr fpcr,x16
    msr fpsr,x17
.if !\scalar
    ldr x17,[sp,#HLE_CALL_FP_SET]
    cbz x17,1f
    ldr d0,[sp,#HLE_CALL_FP_BITS]
1:
.endif
.if \consume
    ldr x19,[sp,#HLE_CALL_RET]
.else
    ldr x19,[sp,#0]
.endif
    ldr x20,[sp,#8]
    ldp x21,x22,[sp,#16]
    ldp x23,x24,[sp,#32]
    ldp x25,x26,[sp,#48]
    ldr x30,[sp,#64]
    ldp x8,x9,[sp,#80]
    ldp x10,x11,[sp,#96]
    ldp x12,x13,[sp,#112]
    ldp x14,x15,[sp,#128]
    ldp x27,x28,[sp,#144]
    ldr x0,[sp,#736]
    ldr x1,[sp,#744]
    ldr x2,[sp,#752]
    ldr x3,[sp,#760]
    ldr x4,[sp,#768]
    ldr x5,[sp,#776]
    ldr x6,[sp,#784]
    ldr x7,[sp,#792]
    ldr x18,[sp,#816]
    ldr x29,[sp,#824]
    ldr x16,[sp,#832]
    msr nzcv,x16
    ldr x16,[sp,#800]
    ldr x17,[sp,#808]
    add sp,sp,#HLE_BRIDGE_SIZE
.if \scalar
    add sp,sp,#48  // scalar selector owns this outer activation
.endif
.if \consume
    add x26,x26,#8  // consume the one guest CALL return word, exactly once
    ret
.endif
.endm
.global _recomp_call_shim
.p2align 2
_recomp_call_shim:
#ifdef LIFT_LIGHT_GNM
    b .Lgnm_light_check
.Lgnm_light_full:
#endif
    sub sp, sp, #16
    mrs x16, nzcv
    str x16, [sp]
    adrp x2, lift_fast_hle_enabled
    ldr w2, [x2, :lo12:lift_fast_hle_enabled]
    cbz w2, .Lfast_slow
    adrp x2, lift_hle_limit
    ldr w2, [x2, :lo12:lift_hle_limit]
    cbnz w2, .Lfast_slow
    adrp x2, lift_fast_trace_left
    ldr w2, [x2, :lo12:lift_fast_trace_left]
    cbnz w2, .Lfast_slow
    adrp x2, lift_fast_diag_block
    ldr w2, [x2, :lo12:lift_fast_diag_block]
    cbnz w2, .Lfast_slow
    adrp x2, lift_fast_heap_stats_ptr
    ldr x2, [x2, :lo12:lift_fast_heap_stats_ptr]
    cbz x2, .Lfast_stats_ok
    ldr w2, [x2]
    cbnz w2, .Lfast_slow
.Lfast_stats_ok:
    adrp x2, lift_fast_plt_base
    ldr x2, [x2, :lo12:lift_fast_plt_base]
    subs x3, x1, x2
    b.lo .Lfast_slow
    tst x3, #15
    b.ne .Lfast_slow
    lsr x3, x3, #4
    adrp x2, lift_fast_tbl_count
    ldr x2, [x2, :lo12:lift_fast_tbl_count]
    cmp x3, x2
    b.hs .Lfast_slow
    adrp x2, lift_fast_tbl
    add x2, x2, :lo12:lift_fast_tbl
    ldr x16, [x2, x3, lsl #3]
    cbz x16, .Lfast_slow
    and x17, x16, #1
    bic x16, x16, #3
    sub sp, sp, #608
    stp x8, x9, [sp]
    stp x10, x11, [sp, #16]
    stp x12, x13, [sp, #32]
    stp x14, x15, [sp, #48]
    stp x29, x30, [sp, #64]
    stp q0, q1, [sp, #80]
    stp q2, q3, [sp, #112]
    stp q4, q5, [sp, #144]
    stp q6, q7, [sp, #176]
    stp q8, q9, [sp, #208]
    stp q10, q11, [sp, #240]
    stp q12, q13, [sp, #272]
    stp q14, q15, [sp, #304]
    stp q16, q17, [sp, #336]
    stp q18, q19, [sp, #368]
    stp q20, q21, [sp, #400]
    stp q22, q23, [sp, #432]
    stp q24, q25, [sp, #464]
    stp q26, q27, [sp, #496]
    stp q28, q29, [sp, #528]
    stp q30, q31, [sp, #560]
    mrs x2, fpcr
    mrs x3, fpsr
    str x2, [sp, #592]
    str x3, [sp, #600]
    orr x29, x1, x17, lsl #63
#ifdef LIFT_CALL_DIAGNOSTICS
    // Opt-in per-call terminal metadata; all guest FP state is already saved.
    sub sp,sp,#16
    str x16,[sp]
    and x0,x29,#0x7fffffffffffffff
    ldr x1,[x28,x26]
    mov x2,x24
    bl lift_terminal_fast_enter
    ldr x16,[sp]
    add sp,sp,#16
#endif
    mov x0, x28
    mov x1, x24
    mov x2, x23
    mov x3, x22
    blr x16
    tbz x29, #63, .Lfast_success
    cmn x0, #1
    b.ne .Lfast_success
    and x1, x29, #0x7fffffffffffffff
    mov x0, xzr
    ldr x2, [sp, #592]
    ldr x3, [sp, #600]
    msr fpcr, x2
    msr fpsr, x3
    ldp q8, q9, [sp, #208]
    ldp q10, q11, [sp, #240]
    ldp q12, q13, [sp, #272]
    ldp q14, q15, [sp, #304]
    ldp q16, q17, [sp, #336]
    ldp q18, q19, [sp, #368]
    ldp q20, q21, [sp, #400]
    ldp q22, q23, [sp, #432]
    ldp q24, q25, [sp, #464]
    ldp q26, q27, [sp, #496]
    ldp q28, q29, [sp, #528]
    ldp q30, q31, [sp, #560]
    ldp q0, q1, [sp, #80]
    ldp q2, q3, [sp, #112]
    ldp q4, q5, [sp, #144]
    ldp q6, q7, [sp, #176]
    ldp x29, x30, [sp, #64]
    ldp x14, x15, [sp, #48]
    ldp x12, x13, [sp, #32]
    ldp x10, x11, [sp, #16]
    ldp x8, x9, [sp]
    add sp, sp, #608
    b .Lfast_slow
.Lfast_success:
    mov x19, x0
#ifdef LIFT_CALL_DIAGNOSTICS
    bl lift_terminal_fast_leave
    bl lift_fast_count_local
#endif
    ldr x2, [sp, #592]
    ldr x3, [sp, #600]
    msr fpcr, x2
    msr fpsr, x3
    ldp q8, q9, [sp, #208]
    ldp q10, q11, [sp, #240]
    ldp q12, q13, [sp, #272]
    ldp q14, q15, [sp, #304]
    ldp q16, q17, [sp, #336]
    ldp q18, q19, [sp, #368]
    ldp q20, q21, [sp, #400]
    ldp q22, q23, [sp, #432]
    ldp q24, q25, [sp, #464]
    ldp q26, q27, [sp, #496]
    ldp q28, q29, [sp, #528]
    ldp q30, q31, [sp, #560]
    ldp q0, q1, [sp, #80]
    ldp q2, q3, [sp, #112]
    ldp q4, q5, [sp, #144]
    ldp q6, q7, [sp, #176]
    ldp x29, x30, [sp, #64]
    ldp x14, x15, [sp, #48]
    ldp x12, x13, [sp, #32]
    ldp x10, x11, [sp, #16]
    ldp x8, x9, [sp]
    add sp, sp, #608
    add x26, x26, #8
    ldr x16, [sp]
    msr nzcv, x16
    add sp, sp, #16
    ret
.Lfast_slow:
    ldr x16, [sp]
    msr nzcv, x16
    add sp, sp, #16
    HLE_SAVE
    ldr x0,[sp,#736]
    ldr x1,[sp,#744]
    mov x2,sp
    bl host_shim_hit
    HLE_RETURN
.global _recomp_dispatch_external
.p2align 2
_recomp_dispatch_external:
    HLE_SAVE
    ldr x0,[sp,#736]
    ldr x1,[sp,#56]
    mov x2,sp
    bl me1_dispatch_external_c
    HLE_RETURN

// C -> guest with the prologue the Orbis crt expects:
//   x0=fn, x1=base, x2=guest sp, x3=FS, x4=RDI (arg block), x5=RSI (argp)
    .globl call_guest_prologue
    .p2align 2
call_guest_prologue:
    stp  x19, x20, [sp, #-176]!
    stp  x21, x22, [sp, #16]
    stp  x23, x24, [sp, #32]
    stp  x25, x26, [sp, #48]
    stp  x27, x28, [sp, #64]
    stp  x29, x30, [sp, #80]
    stp d8,d9,[sp,#96]
    stp d10,d11,[sp,#112]
    stp d12,d13,[sp,#128]
    stp d14,d15,[sp,#144]
    mrs x17,fpcr
    str x17,[sp,#160]
    mrs x17,fpsr
    str x17,[sp,#168]
    mov  x9, x0
    mov  x28, x1
    mov  x26, x2
    mov  x27, x3
    mov  x24, x4
    mov  x23, x5
    mov  x29, xzr
    mov  x19, xzr
    mov  x20, xzr
    mov  x21, xzr
    mov  x22, xzr
    mov  x25, xzr
    stp x16, x30, [sp, #-16]!
    bl _recomp_guest_context_v2
    mov x4, x16
    ldp x16, x30, [sp], #16
    ldr x17, [x4, #0x330]
    msr nzcv, x17
    blr  x9
    mrs x17, nzcv
    stp x16, x30, [sp, #-16]!
    bl _recomp_guest_context_v2
    mov x4, x16
    ldp x16, x30, [sp], #16
    str x17, [x4, #0x330]
    mov  x9, x19
    ldr x17,[sp,#160]
    msr fpcr,x17
    ldr x17,[sp,#168]
    msr fpsr,x17
    ldp d14,d15,[sp,#144]
    ldp d12,d13,[sp,#128]
    ldp d10,d11,[sp,#112]
    ldp d8,d9,[sp,#96]
    ldp  x29, x30, [sp, #80]
    ldp  x27, x28, [sp, #64]
    ldp  x25, x26, [sp, #48]
    ldp  x23, x24, [sp, #32]
    ldp  x21, x22, [sp, #16]
    ldp  x19, x20, [sp], #176
    mov  x0, x9
    ret

// ---- remaining runtime helpers: stubs for now ------------------------------
    .macro RECOMP_STUB name
    .globl \name
    .p2align 2
\name:
    adr x16, 9f
    b lift_stub_common
9: .asciz "\name"
    .endm

    RECOMP_STUB _recomp_enter_guest
    RECOMP_STUB _recomp_guest_setjmp
    RECOMP_STUB _recomp_guest_do_longjmp
    RECOMP_STUB _recomp_save_jmp_record
    RECOMP_STUB _recomp_spin_pause_impl
    RECOMP_STUB _recomp_spin_pause_sleep
    RECOMP_STUB _recomp_vaeskeygenassist
    RECOMP_STUB _recomp_vaeskeygenassist_impl
    RECOMP_STUB _recomp_vpcmpe_stri
    RECOMP_STUB _recomp_vpcmpe_stri_impl
    RECOMP_STUB _recomp_vpcmpistri
    RECOMP_STUB _recomp_vpcmpistri_impl
    RECOMP_STUB _recomp_x87_fcos
    RECOMP_STUB _recomp_x87_fcos_impl

#ifdef LIFT_LIGHT_GNM
.text
.p2align 2
.Lgnm_light_check:
    sub sp,sp,#48
    stp x16,x17,[sp]
    mrs x16,nzcv
    str x16,[sp,#16]
    adrp x16,lift_light_gnm_enabled
    ldr w16,[x16,:lo12:lift_light_gnm_enabled]
    cbz w16,.Lgnm_light_reject
    adrp x16,lift_hle_limit
    ldr w16,[x16,:lo12:lift_hle_limit]
    cbnz w16,.Lgnm_light_reject
    adrp x16,lift_fast_trace_left
    ldr w16,[x16,:lo12:lift_fast_trace_left]
    cbnz w16,.Lgnm_light_reject
    adrp x16,lift_fast_diag_block
    ldr w16,[x16,:lo12:lift_fast_diag_block]
    cbnz w16,.Lgnm_light_reject
    adrp x16,lift_fast_heap_stats_ptr
    ldr x16,[x16,:lo12:lift_fast_heap_stats_ptr]
    cbz x16,1f
    ldr w16,[x16]
    cbnz w16,.Lgnm_light_reject
1:
    adrp x16,lift_fast_plt_base
    ldr x16,[x16,:lo12:lift_fast_plt_base]
    subs x17,x1,x16
    b.lo .Lgnm_light_reject
    tst x17,#15
    b.ne .Lgnm_light_reject
    lsr x17,x17,#4
    adrp x16,lift_fast_tbl_count
    ldr x16,[x16,:lo12:lift_fast_tbl_count]
    cmp x17,x16
    b.hs .Lgnm_light_reject
    adrp x16,lift_light_gnm_tbl
    add x16,x16,:lo12:lift_light_gnm_tbl
    ldr x16,[x16,x17,lsl #3]
    cbz x16,.Lgnm_light_reject
    str x16,[sp,#24]
    ldr x16,[sp,#16]
    msr nzcv,x16
    ldp x16,x17,[sp]
    HLE_SAVE scalar=1
    bl lift_hle_try_enter_scalar
    cbz w0,.Lgnm_light_denied
    ldr x0,[sp,#HLE_BRIDGE_SIZE+24]
    mov x1,sp
    add x2,sp,#HLE_CALL_RET
    bl me1_gnm_packet_dispatch
    str x0,[sp,#856]
    bl lift_hle_leave_scalar
    ldr x0,[sp,#856]
    cbz x0,.Lgnm_light_denied
    HLE_RETURN scalar=1
.Lgnm_light_denied:
    HLE_RETURN scalar=1,consume=0
    b .Lgnm_light_full
.Lgnm_light_reject:
    ldr x16,[sp,#16]
    msr nzcv,x16
    ldp x16,x17,[sp]
    add sp,sp,#48
    b .Lgnm_light_full
#endif
