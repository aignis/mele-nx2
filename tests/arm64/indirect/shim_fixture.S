.text
.globl invoke_shim
invoke_shim:
    stp x19, x20, [sp, #-112]!
    stp x21, x22, [sp, #16]
    stp x23, x24, [sp, #32]
    stp x25, x26, [sp, #48]
    stp x27, x28, [sp, #64]
    stp x29, x30, [sp, #80]
    str x0, [sp, #96]
    adrp x28, guest_stack
    add x28, x28, :lo12:guest_stack
    mov x26, #0x800
    // Model the emitter's guest CALL push before each HLE transfer.
    sub x26, x26, #8
    mov x2, #0x123
    str x2, [x28, x26]
    bl transfer
    adrp x2, observed_rsp
    add x2, x2, :lo12:observed_rsp
    str x26, [x2]
    sub x26, x26, #8
    mov x2, #0x456
    str x2, [x28, x26]
    ldr x0, [sp, #96]
    bl transfer
    adrp x2, observed_rsp
    add x2, x2, :lo12:observed_rsp
    str x26, [x2, #8]
    mov x0, x19
    ldp x29, x30, [sp, #80]
    ldp x27, x28, [sp, #64]
    ldp x25, x26, [sp, #48]
    ldp x23, x24, [sp, #32]
    ldp x21, x22, [sp, #16]
    ldp x19, x20, [sp], #112
    ret
transfer:
    cbnz x0, 1f
    mov x0, #0x100
    mov x1, #0x200
    b _recomp_call_shim
1:
    mov x0, #0x300
    b _recomp_dispatch_external
