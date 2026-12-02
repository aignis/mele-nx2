.macro IMMUTABLE_PROBE success, failure
    eor x17,x0,x0,lsr #12
    movz x16,#0x7c15
    movk x16,#0x7f4a,lsl #16
    movk x16,#0x79b9,lsl #32
    movk x16,#0x9e37,lsl #48
    mul x17,x17,x16
    lsr x17,x17,#46
    mov x3,#16
.Limmutable_loop\@:
    adrp x1,recomp_dispatch_index
    add x1,x1,:lo12:recomp_dispatch_index
    ldr w2,[x1,x17,lsl #2]
    cbz w2,\failure
    sub x2,x2,#1
    adrp x1,recomp_dispatch_rows
    add x1,x1,:lo12:recomp_dispatch_rows
    add x16,x1,x2,lsl #4
    ldr x2,[x16]
    eor x2,x2,x0
    cbz x2,.Limmutable_found\@
    add x17,x17,#1
    and x17,x17,#262143
    sub x3,x3,#1
    cbz x3,\failure
    b .Limmutable_loop\@
.Limmutable_found\@:
    ldr x16,[x16,#8]
    nop // mutant: suppress null rejection
    b \success
.endm
.text
.global probe_edge
probe_edge:
 stp x1,x2,[sp,#-32]!
 stp x3,x17,[sp,#16]
 IMMUTABLE_PROBE 1f,2f
1: mov x0,#1
 b 3f
2: mov x0,#0
3: ldp x3,x17,[sp,#16]
 ldp x1,x2,[sp],#32
 ret
