 .text
.globl _fn_0x1000
_fn_0x1000:
    str x30, [sp, #-16]!
L_fn_0x1000_loc_0x1000:
    // 0x1000: MOV RAX, 0x1010
    mov x0, #0x1010
    // 0x1008: JMP RAX
    ldr x30, [sp], #16
    b _recomp_indirect_jump
L_fn_0x1000_loc_0x1010:
    // 0x1010: CMP RAX, RAX
    subs x3, x19, x19
    mov w4, #1
    mov w5, #0
    stp x16,x30,[sp,#-16]!
    bl _recomp_guest_context_v2
    mov x6,x16
    ldp x16,x30,[sp],#16
    strb w4,[x6,#0x9c]
    strb w5,[x6,#0x9d]
    // 0x1013: MOV RAX, 0x55
    mov x19,#0x55
    // 0x1018: RET
    ldr x30,[sp],#16
    ret
