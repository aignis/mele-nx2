// Crumb helper called from code instrumented by tools/instrument_crumbs.py.
// Entry: w0 = crumb id; the call site already saved x0/x30 at [sp] (16 bytes).
// Preserves x1-x18, x29, v0-v31, NZCV and FPSR; passes (id, caller sp, x16, x26) to C.
// Frame (688 B): x1..x18 @0..143, x29/x30 @144, nzcv/fpsr @160, q0..q31 @176..687.
    .text
    .globl lift_crumb_asm
    .type  lift_crumb_asm, %function
    .p2align 2
lift_crumb_asm:
    sub  sp, sp, #688
    stp  x1,  x2,  [sp, #0]
    stp  x3,  x4,  [sp, #16]
    stp  x5,  x6,  [sp, #32]
    stp  x7,  x8,  [sp, #48]
    stp  x9,  x10, [sp, #64]
    stp  x11, x12, [sp, #80]
    stp  x13, x14, [sp, #96]
    stp  x15, x16, [sp, #112]
    stp  x17, x18, [sp, #128]
    mrs  x9,  nzcv
    mrs  x10, fpsr
    stp  x9,  x10, [sp, #160]
    stp  q0,  q1,  [sp, #176]
    stp  q2,  q3,  [sp, #208]
    stp  q4,  q5,  [sp, #240]
    stp  q6,  q7,  [sp, #272]
    stp  q8,  q9,  [sp, #304]
    stp  q10, q11, [sp, #336]
    stp  q12, q13, [sp, #368]
    stp  q14, q15, [sp, #400]
    stp  q16, q17, [sp, #432]
    stp  q18, q19, [sp, #464]
    stp  q20, q21, [sp, #496]
    stp  q22, q23, [sp, #528]
    stp  q24, q25, [sp, #560]
    stp  q26, q27, [sp, #592]
    stp  q28, q29, [sp, #624]
    stp  q30, q31, [sp, #656]
    stp  x29, x30, [sp, #144]
    add  x1, sp, #704          // sp of the instrumented code (688 + saved x0/x30)
    mov  x2, x16
    mov  x3, x26
    bl   lift_crumb_c
    ldp  q0,  q1,  [sp, #176]
    ldp  q2,  q3,  [sp, #208]
    ldp  q4,  q5,  [sp, #240]
    ldp  q6,  q7,  [sp, #272]
    ldp  q8,  q9,  [sp, #304]
    ldp  q10, q11, [sp, #336]
    ldp  q12, q13, [sp, #368]
    ldp  q14, q15, [sp, #400]
    ldp  q16, q17, [sp, #432]
    ldp  q18, q19, [sp, #464]
    ldp  q20, q21, [sp, #496]
    ldp  q22, q23, [sp, #528]
    ldp  q24, q25, [sp, #560]
    ldp  q26, q27, [sp, #592]
    ldp  q28, q29, [sp, #624]
    ldp  q30, q31, [sp, #656]
    ldp  x9,  x10, [sp, #160]
    msr  nzcv, x9
    msr  fpsr, x10
    ldp  x1,  x2,  [sp, #0]
    ldp  x3,  x4,  [sp, #16]
    ldp  x5,  x6,  [sp, #32]
    ldp  x7,  x8,  [sp, #48]
    ldp  x9,  x10, [sp, #64]
    ldp  x11, x12, [sp, #80]
    ldp  x13, x14, [sp, #96]
    ldp  x15, x16, [sp, #112]
    ldp  x17, x18, [sp, #128]
    ldp  x29, x30, [sp, #144]
    add  sp, sp, #688
    ret
    .size lift_crumb_asm, . - lift_crumb_asm
