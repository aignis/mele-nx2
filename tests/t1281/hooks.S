.text
.global known_guest
known_guest:
 str x30,[sp,#-16]!
    // PF BEGIN
    stp x29, x30, [sp, #-16]!
    bl pf_bridge
    .word 1, 0
    .quad 291
    ldp x29, x30, [sp], #16
    // PF END
 bl fixture_hold
    // PF BEGIN
    stp x29, x30, [sp, #-16]!
    bl pf_bridge
    .word 2, 0
    .quad 291
    ldp x29, x30, [sp], #16
    // PF END
 ldr x30,[sp],#16
 ret
.global callback_guest
callback_guest:
 str x30,[sp,#-16]!
    // PF BEGIN
    stp x29, x30, [sp, #-16]!
    bl pf_bridge
    .word 1, 0
    .quad 1110
    ldp x29, x30, [sp], #16
    // PF END
 bl callback_hold
    // PF BEGIN
    stp x29, x30, [sp, #-16]!
    bl pf_bridge
    .word 2, 0
    .quad 1110
    ldp x29, x30, [sp], #16
    // PF END
 ldr x30,[sp],#16
 ret
.section .note.GNU-stack,"",%progbits
