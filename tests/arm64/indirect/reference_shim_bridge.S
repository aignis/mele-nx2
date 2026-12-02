// Minimal isolated reference, never installed into the runtime.
.text
.globl _recomp_call_shim
_recomp_call_shim:
    stp x29, x30, [sp, #-16]!
    adrp x2, shim_args
    add x2, x2, :lo12:shim_args
    stp x19, x20, [x2]
    stp x21, x22, [x2, #16]
    stp x23, x24, [x2, #32]
    stp x25, x26, [x2, #48]
    str x30, [x2, #64]
    bl host_shim_hit
    b finish
.globl _recomp_dispatch_external
_recomp_dispatch_external:
    stp x29, x30, [sp, #-16]!
    bl me1_dispatch_external_c
finish:
    adrp x2, shim_ret
    add x2, x2, :lo12:shim_ret
    ldr x19, [x2]
    ldp x29, x30, [sp], #16
    add x26, x26, #8
    ret
.data
.p2align 3
.globl shim_args
shim_args: .space 80
.globl shim_ret
shim_ret: .quad 0
