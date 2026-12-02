.text
.global pack
pack:
    sub sp,sp,#32
    str x0,[sp,#16]
    mov x16,x1

    cbz x16,.Wskip
    ldr x3,[sp,#16]
    lsr x5,x3,#32
    cbnz x5,.Wskip
    and x5,x16,#3
    cbnz x5,.Wskip
    mov x4,x2
    sub x6,x16,x4
    cbz x6,.Wskip
    lsr x5,x6,#32
    cbnz x5,.Wskip
    orr x6,x3,x6,lsl #32
    eor x5,x3,x3,lsr #12
    and x5,x5,#2047
    adrp x4,recomp_indirect_packed_cache
    add x4,x4,:lo12:recomp_indirect_packed_cache
    add x4,x4,x5,lsl #3
    ldr x7,[x4]
    eor x5,x7,x6
    cbz x5,.Wskip
    str x7,[x4,#16384]
    str x6,[x4]
    mov x0,#1
    add sp,sp,#32
    ret
.Wskip:
    mov x0,#0
    add sp,sp,#32
    ret

.global resolve
resolve:
    mov x9,x1
    eor x16,x0,x0,lsr #12
    and x16,x16,#2047
    adrp x1,recomp_indirect_packed_cache
    add x1,x1,:lo12:recomp_indirect_packed_cache
    ldr x2,[x1,x16,lsl #3]
    mov w16,w2
    eor x16,x16,x0
    cbnz x16,.Rcache_secondary
    lsr x16,x2,#32
    cbz x16,.Rcache_secondary
.Rcache_decode:
    mov x1,x9
    add x16,x1,x16
    mov x0,x16
    ret
.Rcache_secondary:
    eor x16,x0,x0,lsr #12
    and x16,x16,#2047
    add x1,x1,#4,lsl #12
    ldr x2,[x1,x16,lsl #3]
    mov w16,w2
    eor x16,x16,x0
    cbnz x16,.Rcache_miss
    lsr x16,x2,#32
    cbz x16,.Rcache_miss
    b .Rcache_decode
.Rcache_miss:
    mov x0,#0
    ret
.global peek
peek:
 eor x16,x0,x0,lsr #12
 and x16,x16,#2047
 adrp x2,recomp_indirect_packed_cache
 add x2,x2,:lo12:recomp_indirect_packed_cache
 add x2,x2,x1,lsl #14
 ldr x0,[x2,x16,lsl #3]
 ret
.bss
.balign 64
.hidden recomp_indirect_packed_cache
recomp_indirect_packed_cache:
.zero 32768
.section .note.GNU-stack,"",%progbits
