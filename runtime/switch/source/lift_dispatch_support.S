// Common tail for the visible no-op _recomp_* stubs (see Makefile: sw_trampoline.S).
// x16 = NUL-terminated stub name. Preserves every register the lifted code may rely on.
    .text
    .globl lift_stub_common
    .p2align 2
lift_stub_common:
    sub  sp, sp, #336
    stp  x29, x30, [sp, #0]
    stp  x0,  x1,  [sp, #16]
    stp  x2,  x3,  [sp, #32]
    stp  x4,  x5,  [sp, #48]
    stp  x6,  x7,  [sp, #64]
    stp  x8,  x9,  [sp, #80]
    stp  x10, x11, [sp, #96]
    stp  x12, x13, [sp, #112]
    stp  x14, x15, [sp, #128]
    stp  x16, x17, [sp, #144]
    stp  x18, xzr, [sp, #160]
    stp  q0,  q1,  [sp, #176]
    stp  q2,  q3,  [sp, #208]
    stp  q4,  q5,  [sp, #240]
    stp  q6,  q7,  [sp, #272]
    mrs  x2, nzcv
    str  x2,  [sp, #304]
    mov  x0, x16
    bl   lift_stub_hit
    ldr  x2,  [sp, #304]
    msr  nzcv, x2
    ldp  q6,  q7,  [sp, #272]
    ldp  q4,  q5,  [sp, #240]
    ldp  q2,  q3,  [sp, #208]
    ldp  q0,  q1,  [sp, #176]
    ldp  x18, xzr, [sp, #160]
    ldp  x16, x17, [sp, #144]
    ldp  x14, x15, [sp, #128]
    ldp  x12, x13, [sp, #112]
    ldp  x10, x11, [sp, #96]
    ldp  x8,  x9,  [sp, #80]
    ldp  x6,  x7,  [sp, #64]
    ldp  x4,  x5,  [sp, #48]
    ldp  x2,  x3,  [sp, #32]
    ldp  x0,  x1,  [sp, #16]
    ldp  x29, x30, [sp, #0]
    add  sp, sp, #336
    ret
    .data
    .globl _g_dispatch_l1
    .p2align 3
_g_dispatch_l1:
    .xword 0
