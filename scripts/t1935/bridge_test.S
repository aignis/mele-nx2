    .text
    .global test_bridge
    .type test_bridge,%function
test_bridge:
    stp x29,x30,[sp,#-16]!
    mov x29,sp
    cmp xzr,xzr
    mov x16,#0x1234
    mov x17,#0x5678
    movi v0.16b,#0x5a
    movi v31.16b,#0xa5
    bl pf_bridge
    .word 1,0
    .quad 0x80
continuation:
    mrs x9,nzcv
    mov x10,#0x60000000
    cmp x9,x10
    b.ne failed
    mov x10,#0x1234
    cmp x16,x10
    b.ne failed
    mov x10,#0x5678
    cmp x17,x10
    b.ne failed
    cmp sp,x29
    b.ne failed
    adr x10,continuation
    cmp x30,x10
    b.ne failed
    umov x9,v0.d[0]
    ldr x10,=0x5a5a5a5a5a5a5a5a
    cmp x9,x10
    b.ne failed
    umov x9,v31.d[1]
    ldr x10,=0xa5a5a5a5a5a5a5a5
    cmp x9,x10
    b.ne failed
    mov w0,#0
    b done
failed:
    mov w0,#1
done:
    ldp x29,x30,[sp],#16
    ret
    .size test_bridge,.-test_bridge
    .section .note.GNU-stack,"",%progbits
