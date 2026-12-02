.text
.global pack
pack:
    sub sp,sp,#32
    str x0,[sp,#16]
    mov x16,x1
    cbz x16,9f
    ldr x3,[sp,#16]
    lsr x5,x3,#32
    cbnz x5,9f
    and x5,x16,#3
    cbnz x5,9f
    mov x4,x2
    sub x6,x16,x4
    cbz x6,9f
    lsr x5,x6,#32
    cbnz x5,9f
    orr x6,x3,x6,lsl #32
    eor x5,x3,x3,lsr #12
    and x5,x5,#4095
    adrp x4,recomp_indirect_packed_cache
    add x4,x4,:lo12:recomp_indirect_packed_cache
    add x4,x4,x5,lsl #3
    str w6,[x4]
    mov x0,#1
    add sp,sp,#32
    ret
9:
    mov x0,#0
    add sp,sp,#32
    ret

.global resolve
resolve:
    mov x9,x1
    eor x17,x0,x0,lsr #12
    and x17,x17,#4095
    adrp x1,recomp_indirect_packed_cache
    add x1,x1,:lo12:recomp_indirect_packed_cache
    add x17,x1,x17,lsl #3
    ldr x2,[x17]
    mov w3,w2
    eor x3,x3,x0
    cbnz x3,9f
    lsr x16,x2,#32
    cbz x16,9f
    mov x1,x9
    add x16,x1,x16
    mov x0,x16
    ret
9:
    mov x0,#0
    ret
.bss
.balign 64
.hidden recomp_indirect_packed_cache
recomp_indirect_packed_cache:
.zero 32768
.section .note.GNU-stack,"",%progbits
