.text
.global context_probe
context_probe:
    str x30, [sp, #-16]!
    mov x4, #11
    mov x5, #22
    mov x16, #33
    msr nzcv, x1
    stp x16, x30, [sp, #-16]!
    bl _recomp_guest_context_v2
    mov x6, x16
    ldp x16, x30, [sp], #16
    mrs x17, nzcv
    stp x4, x5, [x0]
    stp x6, x16, [x0, #16]
    str x17, [x0, #32]
    ldr x30, [sp], #16
    ret
.section .note.GNU-stack,"",%progbits
