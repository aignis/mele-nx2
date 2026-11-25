.text
.global t38_store_q
.type t38_store_q, %function
t38_store_q:
 stp x20,x23,[sp,#-16]!
 stp x24,x25,[sp,#-16]!
 stp x26,x28,[sp,#-16]!
 mov x28,x0
 mov x25,#16
 mov x24,#0
 dup v0.2d,x1
    // 0x110912: Prefix(0xc5) Prefix(0xf8) VMOVUPS [RDI+RBP+0x14], X0
    mov x16, x24
    add x16, x16, x25
    add x16, x16, #20
    dmb ish
    str q0, [x28, x16]
 ldp x26,x28,[sp],#16
 ldp x24,x25,[sp],#16
 ldp x20,x23,[sp],#16
 ret
.size t38_store_q, .-t38_store_q
.global t38_load_q
.type t38_load_q, %function
t38_load_q:
 stp x20,x23,[sp,#-16]!
 stp x24,x25,[sp,#-16]!
 stp x26,x28,[sp,#-16]!
 mov x28,x0
 mov x25,#16
 mov x23,#20
    // 0x14a041: Prefix(0xc5) Prefix(0xf8) VMOVUPS X2, [RSI+RBP]
    mov x16, x23
    add x16, x16, x25
    ldr q2, [x28, x16]
    dmb ishld
    movi v18.16b, #0
 umov x0,v2.d[0]
 umov x1,v2.d[1]
 ldp x26,x28,[sp],#16
 ldp x24,x25,[sp],#16
 ldp x20,x23,[sp],#16
 ret
.size t38_load_q, .-t38_load_q
.global t38_store_byte
.type t38_store_byte, %function
t38_store_byte:
 stp x20,x23,[sp,#-16]!
 stp x24,x25,[sp,#-16]!
 stp x26,x28,[sp,#-16]!
 mov x28,x0
 mov x25,#16
 mov x26,#64
 mov w20,w1
    // 0xb92d5: MOV [RSP+RBP-0x20], BL
    mov x16, x26
    add x16, x16, x25
    sub x16, x16, #32
    dmb ish
    strb w20, [x28, x16]
 ldp x26,x28,[sp],#16
 ldp x24,x25,[sp],#16
 ldp x20,x23,[sp],#16
 ret
.size t38_store_byte, .-t38_store_byte
.section .note.GNU-stack,"",%progbits
