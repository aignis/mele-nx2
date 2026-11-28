#include "guest_context_asm.h"
// P-D37: native replacement for the guest's OodleLZ_Decompress (_fn_0x43e70).
// tools/patch_hle_fn.py puts "b me1_oodle_hle" as the first instruction of the lifted
// function, so we arrive exactly as a lifted callee does: the caller already pushed the guest
// return address (x26 -= 8) and did "bl", so x30 returns into the lifted caller.
//
// Lifted register map: RAX=x19 RBX=x20 RCX=x21 RDX=x22 RSI=x23 RDI=x24 RBP=x25 RSP=x26
// FS=x27 mem_base=x28, R8..R15=x8..x15. SysV callee-saved R12..R15 (x12..x15) are not
// callee-saved under AAPCS64, so they (and the rest of x8..x18) are saved here.
    .text
    .globl me1_oodle_hle
    .p2align 2
me1_oodle_hle:
    sub sp,sp,#656
    stp x29,x30,[sp]
    mov  x29, sp
    stp  x8,  x9,  [sp, #16]
    stp  x10, x11, [sp, #32]
    stp  x12, x13, [sp, #48]
    stp  x14, x15, [sp, #64]
    stp  x16, x17, [sp, #80]
    str  x18,      [sp, #96]
    mrs x16,nzcv
    mrs x17,fpcr
    str x16,[sp,#624]
    str x17,[sp,#632]
    mrs x16,fpsr
    str x16,[sp,#640]
    stp q0,q1,[sp,#112]
    stp q2,q3,[sp,#144]
    stp q4,q5,[sp,#176]
    stp q6,q7,[sp,#208]
    stp q8,q9,[sp,#240]
    stp q10,q11,[sp,#272]
    stp q12,q13,[sp,#304]
    stp q14,q15,[sp,#336]
    stp q16,q17,[sp,#368]
    stp q18,q19,[sp,#400]
    stp q20,q21,[sp,#432]
    stp q22,q23,[sp,#464]
    stp q24,q25,[sp,#496]
    stp q26,q27,[sp,#528]
    stp q28,q29,[sp,#560]
    stp q30,q31,[sp,#592]
    mov  x0, x24            // compBuf  (guest address)
    mov  x1, x23            // compBufSize
    mov  x2, x22            // rawBuf   (guest address)
    mov  x3, x21            // rawLen
    mov  x4, x28            // guest memory base
    LIFT_BOUNDARY 31
    bl   me1_oodle_decompress_guest
    mov  x19, x0            // RAX = bytes decoded, 0 = OODLELZ_FAILED
    LIFT_REFRESH_CONTEXT
    ldp q0,q1,[sp,#112]
    ldp q2,q3,[sp,#144]
    ldp q4,q5,[sp,#176]
    ldp q6,q7,[sp,#208]
    ldp q8,q9,[sp,#240]
    ldp q10,q11,[sp,#272]
    ldp q12,q13,[sp,#304]
    ldp q14,q15,[sp,#336]
    ldp q16,q17,[sp,#368]
    ldp q18,q19,[sp,#400]
    ldp q20,q21,[sp,#432]
    ldp q22,q23,[sp,#464]
    ldp q24,q25,[sp,#496]
    ldp q26,q27,[sp,#528]
    ldp q28,q29,[sp,#560]
    ldp q30,q31,[sp,#592]
    ldr x16,[sp,#624]
    ldr x17,[sp,#632]
    msr nzcv,x16
    msr fpcr,x17
    ldr x16,[sp,#640]
    msr fpsr,x16
    ldp  x8,  x9,  [sp, #16]
    ldp  x10, x11, [sp, #32]
    ldp  x12, x13, [sp, #48]
    ldp  x14, x15, [sp, #64]
    ldp  x16, x17, [sp, #80]

    ldp x29,x30,[sp]
    add sp,sp,#656
    add  x26, x26, #8       // guest RET: pop the return address pushed by the caller
    ret
