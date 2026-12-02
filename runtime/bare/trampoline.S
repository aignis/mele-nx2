#include "guest_context_asm.h"
// ARM64 bridge between the host runtime and the lifted guest code.
//
// Guest-state contract (PS4Recomp recomp_context.h):
//   x19..x28 = guest GPRs (x28 base, x27 FS, x26 guest RSP), x8-x15 = guest r8-r15,
//   v0-v31 = guest xmm/ymm halves, NZCV = guest flags, x0-x7/x16/x17 scratch.
//
// Two contracts this file must honour (found by Codex):
//   1. SHIM_RETURN: the emitter pushes the guest return address (`sub x26,#8; str`) before
//      CALL, and the *shim* path must pop it (`ctx->rsp += 8`) because no guest RET runs.
//      Both _recomp_call_shim and _recomp_dispatch_external do it exactly once.
//   2. shim_args must have room for the x30 snapshot: 80 bytes (10 quads), not 64. Storing
//      x30 at +64 previously aliased shim_ret and produced LR=0 in every trace line.

    .text

// x0 = shim entry, x1 = its guest address, x30 = guest return address.
    .globl _recomp_call_shim
    .p2align 2
_recomp_call_shim:
    stp  x8,  x9,  [sp, #-112]!
    stp  x10, x11, [sp, #16]
    stp  x12, x13, [sp, #32]
    stp  x14, x15, [sp, #48]
    stp  x0,  x1,  [sp, #64]
    stp  x29, x30, [sp, #80]
    mov  x29, sp
    stp x16, x30, [sp, #-16]!
    bl _recomp_guest_context_v2
    mov x4, x16
    ldp x16, x30, [sp], #16
    mrs x3, nzcv
    str x3, [sp, #96]
    LIFT_MATERIALIZE_GUEST_FLAGS x4, x3
    ldr x3, [x4, #0x98]
    str x3, [sp, #104]
    adrp x2, shim_args
    add  x2, x2, :lo12:shim_args
    stp  x19, x20, [x2, #0]
    stp  x21, x22, [x2, #16]
    stp  x23, x24, [x2, #32]
    stp  x25, x26, [x2, #48]
    str  x30, [x2, #64]
    stp  x8,  x9,  [x2, #80]
    stp  x10, x11, [x2, #96]
    stp  x12, x13, [x2, #112]
    stp  x14, x15, [x2, #128]
    stp  x27, x28, [x2, #144]      // guest FS and base: shim_args[18], [19] (callbacks)
    stp  q0,  q1,  [x2, #176]      // XMM0-7 (float/double arguments), shim_args[22 + 2*i]
    stp  q2,  q3,  [x2, #208]
    stp  q4,  q5,  [x2, #240]
    stp  q6,  q7,  [x2, #272]
    bl   host_shim_hit
    adrp x2, shim_ret
    add  x2, x2, :lo12:shim_ret
    ldr  x19, [x2]                 // guest RAX = value the HLE returned
    adrp x2, shim_fret_set         // float/double result -> XMM0 (P-D36)
    add  x2, x2, :lo12:shim_fret_set
    ldr  x3, [x2]
    cbz  x3, 1f
    str  xzr, [x2]
    ldr  d0, [x2, #8]              // shim_fret_bits follows shim_fret_set
1:
    stp x16, x30, [sp, #-16]!
    bl _recomp_guest_context_v2
    mov x4, x16
    ldp x16, x30, [sp], #16
    ldr x3, [sp, #104]
    str x3, [x4, #0x98]
    ldr x3, [sp, #96]
    LIFT_MATERIALIZE_GUEST_FLAGS x4, x3
    msr nzcv, x3
    ldp  x29, x30, [sp, #80]
    ldp  x0,  x1,  [sp, #64]
    ldp  x14, x15, [sp, #48]
    ldp  x12, x13, [sp, #32]
    ldp  x10, x11, [sp, #16]
    ldp  x8,  x9,  [sp], #112
    add  x26, x26, #8              // SHIM_RETURN: consume the pushed guest return address
    ret

// x0 = guest RIP that the dispatch table did not resolve.
    .globl _recomp_dispatch_external
    .p2align 2
_recomp_dispatch_external:
    sub  sp, sp, #224
    stp  q0,  q1,  [sp, #0]
    stp  q2,  q3,  [sp, #32]
    stp  q4,  q5,  [sp, #64]
    stp  q6,  q7,  [sp, #96]
    stp  x8,  x9,  [sp, #128]
    stp  x10, x11, [sp, #144]
    stp  x12, x13, [sp, #160]
    stp  x14, x15, [sp, #176]
    stp  x29, x30, [sp, #192]
    mov  x29, sp
    stp x16, x30, [sp, #-16]!
    bl _recomp_guest_context_v2
    mov x4, x16
    ldp x16, x30, [sp], #16
    mrs x3, nzcv
    str x3, [sp, #208]
    LIFT_MATERIALIZE_GUEST_FLAGS x4, x3
    ldr x3, [x4, #0x98]
    str x3, [sp, #216]
    mov  x1, x26                   // guest RSP: [x28+x26] = caller return address
    bl   me1_dispatch_external_c
    adrp x2, shim_ret
    add  x2, x2, :lo12:shim_ret
    ldr  x19, [x2]
    stp x16, x30, [sp, #-16]!
    bl _recomp_guest_context_v2
    mov x4, x16
    ldp x16, x30, [sp], #16
    ldr x3, [sp, #216]
    str x3, [x4, #0x98]
    ldr x3, [sp, #208]
    LIFT_MATERIALIZE_GUEST_FLAGS x4, x3
    msr nzcv, x3
    ldp  x29, x30, [sp, #192]
    ldp  x14, x15, [sp, #176]
    ldp  x12, x13, [sp, #160]
    ldp  x10, x11, [sp, #144]
    ldp  x8,  x9,  [sp, #128]
    ldp  q6,  q7,  [sp, #96]
    ldp  q4,  q5,  [sp, #64]
    ldp  q2,  q3,  [sp, #32]
    ldp  q0,  q1,  [sp, #0]
    add  sp, sp, #224
    add  x26, x26, #8              // SHIM_RETURN on the fallback path as well
    ret

// C -> guest with the prologue the Orbis crt expects:
//   x0=fn, x1=base, x2=guest sp, x3=FS, x4=RDI (arg block), x5=RSI (argp)
    .globl call_guest_prologue
    .p2align 2
call_guest_prologue:
    stp  x19, x20, [sp, #-160]!
    stp  x21, x22, [sp, #16]
    stp  x23, x24, [sp, #32]
    stp  x25, x26, [sp, #48]
    stp  x27, x28, [sp, #64]
    stp  x29, x30, [sp, #80]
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
    ldp  x29, x30, [sp, #80]
    ldp  x27, x28, [sp, #64]
    ldp  x25, x26, [sp, #48]
    ldp  x23, x24, [sp, #32]
    ldp  x21, x22, [sp, #16]
    ldp  x19, x20, [sp], #160
    mov  x0, x9
    ret

// ---- remaining runtime helpers: stubs for now ------------------------------
    .macro RECOMP_STUB name
    .globl \name
    .p2align 2
\name:
    ret
    .endm

    RECOMP_STUB _recomp_enter_guest
    RECOMP_STUB _recomp_guest_setjmp
    RECOMP_STUB _recomp_guest_do_longjmp
    RECOMP_STUB _recomp_save_jmp_record
    RECOMP_STUB _recomp_spin_pause
    RECOMP_STUB _recomp_spin_pause_impl
    RECOMP_STUB _recomp_spin_pause_sleep
    RECOMP_STUB _recomp_unsupported_instruction
    RECOMP_STUB _recomp_vaeskeygenassist
    RECOMP_STUB _recomp_vaeskeygenassist_impl
    RECOMP_STUB _recomp_vpcmpe_stri
    RECOMP_STUB _recomp_vpcmpe_stri_impl
    RECOMP_STUB _recomp_vpcmpistri
    RECOMP_STUB _recomp_vpcmpistri_impl
    RECOMP_STUB _recomp_x87_fcos
    RECOMP_STUB _recomp_x87_fcos_impl

    .data
    .globl shim_args
    .p2align 3
shim_args:
    .space 304                     // x19..x26, x30, pad, x8..x15, pad, q0..q7 at +176

    .globl shim_ret
    .p2align 3
shim_ret:
    .quad 0

    .globl shim_fret_set
    .globl shim_fret_bits
    .p2align 3
shim_fret_set:
    .quad 0
shim_fret_bits:
    .quad 0

    .globl _recomp_guest
    .p2align 3
_recomp_guest:
    .quad 0
