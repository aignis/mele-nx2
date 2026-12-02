.text
.global run_case
run_case:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
stp q8,q9,[sp,#-32]!
stp q10,q11,[sp,#-32]!
stp q12,q13,[sp,#-32]!
stp q14,q15,[sp,#-32]!
adrp x16,state
add x16,x16,:lo12:state
ldr x19,[x16,#0]
ldr x21,[x16,#8]
ldr x22,[x16,#16]
ldr x20,[x16,#24]
ldr x26,[x16,#32]
ldr x25,[x16,#40]
ldr x23,[x16,#48]
ldr x24,[x16,#56]
ldr x8,[x16,#64]
ldr x9,[x16,#72]
ldr x10,[x16,#80]
ldr x11,[x16,#88]
ldr x12,[x16,#96]
ldr x13,[x16,#104]
ldr x14,[x16,#112]
ldr x15,[x16,#120]
ldr q0,[x16,#128]
ldr q1,[x16,#144]
ldr q2,[x16,#160]
ldr q3,[x16,#176]
ldr q4,[x16,#192]
ldr q5,[x16,#208]
ldr q6,[x16,#224]
ldr q7,[x16,#240]
ldr q8,[x16,#256]
ldr q9,[x16,#272]
ldr q10,[x16,#288]
ldr q11,[x16,#304]
ldr q12,[x16,#320]
ldr q13,[x16,#336]
ldr q14,[x16,#352]
ldr q15,[x16,#368]
ldr q16,[x16,#384]
ldr q17,[x16,#400]
ldr q18,[x16,#416]
ldr q19,[x16,#432]
ldr q20,[x16,#448]
ldr q21,[x16,#464]
ldr q22,[x16,#480]
ldr q23,[x16,#496]
ldr q24,[x16,#512]
ldr q25,[x16,#528]
ldr q26,[x16,#544]
ldr q27,[x16,#560]
ldr q28,[x16,#576]
ldr q29,[x16,#592]
ldr q30,[x16,#608]
ldr q31,[x16,#624]
ldr x17,[x16,#640]
msr nzcv,x17
adrp x16,which_case
ldr x16,[x16,:lo12:which_case]
adr x17,case_table
ldr x17,[x17,x16,lsl #3]
br x17
.p2align 3
case_table:
.quad case0
.quad case1
.quad case2
.quad case3
.quad case4
.quad case5
.quad case6
.quad case7
.quad case8
.quad case9
.quad case10
.quad case11
.quad case12
.quad case13
.quad case14
.quad case15
.quad case16
.quad case17
.quad case18
.quad case19
.quad case20
.quad case21
.quad case22
.quad case23
.quad case24
.quad case25
.quad case26
.quad case27
.quad case28
.quad case29
.quad case30
.quad case31
.quad case32
.quad case33
.quad case34
.quad case35
.quad case36
.quad case37
.quad case38
.quad case39
.quad case40
.quad case41
.quad case42
.quad case43
.quad case44
.quad case45
.quad case46
.quad case47
.quad case48
.quad case49
.quad case50
.quad case51
.quad case52
.quad case53
.quad case54
.quad case55
.quad case56
.quad case57
.quad case58
.quad case59
.quad case60
.quad case61
.quad case62
.quad case63
.quad case64
.quad case65
.quad case66
.quad case67
.quad case68
.quad case69
.quad case70
.quad case71
.quad case72
.quad case73
.quad case74
.quad case75
.quad case76
.quad case77
.quad case78
.quad case79
.quad case80
.quad case81
.quad case82
.quad case83

case0:
    // 0x7ccdd: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: ADD EDX, ECX
    adds w22, w22, w21
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#9
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case1:
    // 0x7ccdd: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: ADD ECX, ECX
    adds w21, w21, w21
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#265
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case2:
    // 0x7ccdd: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: ADD EDX, 0x7f
    adds w22, w22, #127
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#522
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case3:
    // 0x7ccdd: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: SUB EDX, ECX
    subs w22, w22, w21
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#777
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case4:
    // 0x7ccdd: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: SUB ECX, ECX
    subs w21, w21, w21
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#1033
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case5:
    // 0x7ccdd: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: SUB EDX, 0x7f
    subs w22, w22, #127
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#1290
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case6:
    // 0x7ccdd: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: CMP EDX, ECX
    cmp w22, w21
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#1545
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case7:
    // 0x7ccdd: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: CMP ECX, ECX
    cmp w21, w21
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#1801
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case8:
    // 0x7ccdd: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: CMP EDX, 0x7f
    cmp w22, #127
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#2058
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case9:
    // 0x7ccdd: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: TEST EDX, ECX
    tst w22, w21
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#2313
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case10:
    // 0x7ccdd: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: TEST ECX, ECX
    tst w21, w21
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#2569
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case11:
    // 0x7ccdd: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: TEST EDX, 0x7fffffff
    movz w16, #0xffff
    movk w16, #0x7fff, lsl #16
    tst w22, w16
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#2829
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case12:
    // 0x7ccdd: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: AND EDX, ECX
    ands w22, w22, w21
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#3081
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case13:
    // 0x7ccdd: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: AND ECX, ECX
    ands w21, w21, w21
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#3337
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case14:
    // 0x7ccdd: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: AND EDX, 0x7f
    mov w16, #0x7f
    ands w22, w22, w16
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#3594
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case15:
    // 0x7ccdd: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: OR EDX, ECX
    orr w22, w22, w21
    tst w22, w22
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#3849
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case16:
    // 0x7ccdd: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: OR ECX, ECX
    orr w21, w21, w21
    tst w21, w21
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#4105
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case17:
    // 0x7ccdd: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: OR EDX, 0x7f
    mov w16, #0x7f
    orr w22, w22, w16
    tst w22, w22
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#4362
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case18:
    // 0x7ccdd: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: XOR EDX, ECX
    eor w22, w22, w21
    tst w22, w22
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#4617
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case19:
    // 0x7ccdd: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: XOR ECX, ECX
    eor w21, w21, w21
    tst w21, w21
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#4873
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case20:
    // 0x7ccdd: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: XOR EDX, 0x7f
    mov w16, #0x7f
    eor w22, w22, w16
    tst w22, w22
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#5130
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case21:
    // 0x7ccdd: DEC ECX
    cset w2, cs
    subs w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: ADD EDX, ECX
    adds w22, w22, w21
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#5385
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case22:
    // 0x7ccdd: DEC ECX
    cset w2, cs
    subs w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: ADD ECX, ECX
    adds w21, w21, w21
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#5641
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case23:
    // 0x7ccdd: DEC ECX
    cset w2, cs
    subs w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: ADD EDX, 0x7f
    adds w22, w22, #127
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#5898
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case24:
    // 0x7ccdd: DEC ECX
    cset w2, cs
    subs w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: SUB EDX, ECX
    subs w22, w22, w21
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#6153
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case25:
    // 0x7ccdd: DEC ECX
    cset w2, cs
    subs w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: SUB ECX, ECX
    subs w21, w21, w21
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#6409
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case26:
    // 0x7ccdd: DEC ECX
    cset w2, cs
    subs w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: SUB EDX, 0x7f
    subs w22, w22, #127
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#6666
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case27:
    // 0x7ccdd: DEC ECX
    cset w2, cs
    subs w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: CMP EDX, ECX
    cmp w22, w21
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#6921
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case28:
    // 0x7ccdd: DEC ECX
    cset w2, cs
    subs w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: CMP ECX, ECX
    cmp w21, w21
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#7177
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case29:
    // 0x7ccdd: DEC ECX
    cset w2, cs
    subs w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: CMP EDX, 0x7f
    cmp w22, #127
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#7434
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case30:
    // 0x7ccdd: DEC ECX
    cset w2, cs
    subs w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: TEST EDX, ECX
    tst w22, w21
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#7689
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case31:
    // 0x7ccdd: DEC ECX
    cset w2, cs
    subs w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: TEST ECX, ECX
    tst w21, w21
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#7945
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case32:
    // 0x7ccdd: DEC ECX
    cset w2, cs
    subs w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: TEST EDX, 0x7fffffff
    movz w16, #0xffff
    movk w16, #0x7fff, lsl #16
    tst w22, w16
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#8205
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case33:
    // 0x7ccdd: DEC ECX
    cset w2, cs
    subs w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: AND EDX, ECX
    ands w22, w22, w21
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#8457
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case34:
    // 0x7ccdd: DEC ECX
    cset w2, cs
    subs w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: AND ECX, ECX
    ands w21, w21, w21
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#8713
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case35:
    // 0x7ccdd: DEC ECX
    cset w2, cs
    subs w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: AND EDX, 0x7f
    mov w16, #0x7f
    ands w22, w22, w16
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#8970
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case36:
    // 0x7ccdd: DEC ECX
    cset w2, cs
    subs w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: OR EDX, ECX
    orr w22, w22, w21
    tst w22, w22
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#9225
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case37:
    // 0x7ccdd: DEC ECX
    cset w2, cs
    subs w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: OR ECX, ECX
    orr w21, w21, w21
    tst w21, w21
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#9481
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case38:
    // 0x7ccdd: DEC ECX
    cset w2, cs
    subs w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: OR EDX, 0x7f
    mov w16, #0x7f
    orr w22, w22, w16
    tst w22, w22
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#9738
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case39:
    // 0x7ccdd: DEC ECX
    cset w2, cs
    subs w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: XOR EDX, ECX
    eor w22, w22, w21
    tst w22, w22
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#9993
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case40:
    // 0x7ccdd: DEC ECX
    cset w2, cs
    subs w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: XOR ECX, ECX
    eor w21, w21, w21
    tst w21, w21
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#10249
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case41:
    // 0x7ccdd: DEC ECX
    cset w2, cs
    subs w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: XOR EDX, 0x7f
    mov w16, #0x7f
    eor w22, w22, w16
    tst w22, w22
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#10506
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case42:
    // 0x7d039: INC RCX
    cset w2, cs
    adds x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: ADD RDX, RCX
    adds x22, x22, x21
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#10763
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case43:
    // 0x7d039: INC RCX
    cset w2, cs
    adds x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: ADD RCX, RCX
    adds x21, x21, x21
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#11019
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case44:
    // 0x7d039: INC RCX
    cset w2, cs
    adds x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: ADD RDX, 0x7f
    adds x22, x22, #127
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#11276
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case45:
    // 0x7d039: INC RCX
    cset w2, cs
    adds x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: SUB RDX, RCX
    subs x22, x22, x21
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#11531
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case46:
    // 0x7d039: INC RCX
    cset w2, cs
    adds x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: SUB RCX, RCX
    subs x21, x21, x21
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#11787
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case47:
    // 0x7d039: INC RCX
    cset w2, cs
    adds x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: SUB RDX, 0x7f
    subs x22, x22, #127
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#12044
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case48:
    // 0x7d039: INC RCX
    cset w2, cs
    adds x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: CMP RDX, RCX
    cmp x22, x21
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#12299
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case49:
    // 0x7d039: INC RCX
    cset w2, cs
    adds x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: CMP RCX, RCX
    cmp x21, x21
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#12555
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case50:
    // 0x7d039: INC RCX
    cset w2, cs
    adds x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: CMP RDX, 0x7f
    cmp x22, #127
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#12812
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case51:
    // 0x7d039: INC RCX
    cset w2, cs
    adds x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: TEST RDX, RCX
    tst x22, x21
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#13067
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case52:
    // 0x7d039: INC RCX
    cset w2, cs
    adds x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: TEST RCX, RCX
    tst x21, x21
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#13323
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case53:
    // 0x7d039: INC RCX
    cset w2, cs
    adds x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: TEST RDX, 0x7fffffff
    movz x16, #0xffff, lsl #0
    movk x16, #0x7fff, lsl #16
    tst x22, x16
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#13583
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case54:
    // 0x7d039: INC RCX
    cset w2, cs
    adds x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: AND RDX, RCX
    ands x22, x22, x21
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#13835
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case55:
    // 0x7d039: INC RCX
    cset w2, cs
    adds x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: AND RCX, RCX
    ands x21, x21, x21
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#14091
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case56:
    // 0x7d039: INC RCX
    cset w2, cs
    adds x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: AND RDX, 0x7f
    movz x16, #0x7f
    ands x22, x22, x16
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#14348
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case57:
    // 0x7d039: INC RCX
    cset w2, cs
    adds x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: OR RDX, RCX
    orr x22, x22, x21
    tst x22, x22
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#14603
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case58:
    // 0x7d039: INC RCX
    cset w2, cs
    adds x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: OR RCX, RCX
    orr x21, x21, x21
    tst x21, x21
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#14859
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case59:
    // 0x7d039: INC RCX
    cset w2, cs
    adds x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: OR RDX, 0x7f
    movz x16, #0x7f
    orr x22, x22, x16
    tst x22, x22
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#15116
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case60:
    // 0x7d039: INC RCX
    cset w2, cs
    adds x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: XOR RDX, RCX
    eor x22, x22, x21
    tst x22, x22
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#15371
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case61:
    // 0x7d039: INC RCX
    cset w2, cs
    adds x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: XOR RCX, RCX
    eor x21, x21, x21
    tst x21, x21
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#15627
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case62:
    // 0x7d039: INC RCX
    cset w2, cs
    adds x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: XOR RDX, 0x7f
    movz x16, #0x7f
    eor x22, x22, x16
    tst x22, x22
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#15884
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case63:
    // 0x7d039: DEC RCX
    cset w2, cs
    subs x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: ADD RDX, RCX
    adds x22, x22, x21
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#16139
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case64:
    // 0x7d039: DEC RCX
    cset w2, cs
    subs x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: ADD RCX, RCX
    adds x21, x21, x21
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#16395
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case65:
    // 0x7d039: DEC RCX
    cset w2, cs
    subs x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: ADD RDX, 0x7f
    adds x22, x22, #127
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#16652
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case66:
    // 0x7d039: DEC RCX
    cset w2, cs
    subs x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: SUB RDX, RCX
    subs x22, x22, x21
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#16907
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case67:
    // 0x7d039: DEC RCX
    cset w2, cs
    subs x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: SUB RCX, RCX
    subs x21, x21, x21
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#17163
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case68:
    // 0x7d039: DEC RCX
    cset w2, cs
    subs x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: SUB RDX, 0x7f
    subs x22, x22, #127
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#17420
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case69:
    // 0x7d039: DEC RCX
    cset w2, cs
    subs x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: CMP RDX, RCX
    cmp x22, x21
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#17675
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case70:
    // 0x7d039: DEC RCX
    cset w2, cs
    subs x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: CMP RCX, RCX
    cmp x21, x21
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#17931
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case71:
    // 0x7d039: DEC RCX
    cset w2, cs
    subs x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: CMP RDX, 0x7f
    cmp x22, #127
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#18188
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case72:
    // 0x7d039: DEC RCX
    cset w2, cs
    subs x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: TEST RDX, RCX
    tst x22, x21
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#18443
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case73:
    // 0x7d039: DEC RCX
    cset w2, cs
    subs x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: TEST RCX, RCX
    tst x21, x21
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#18699
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case74:
    // 0x7d039: DEC RCX
    cset w2, cs
    subs x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: TEST RDX, 0x7fffffff
    movz x16, #0xffff, lsl #0
    movk x16, #0x7fff, lsl #16
    tst x22, x16
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#18959
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case75:
    // 0x7d039: DEC RCX
    cset w2, cs
    subs x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: AND RDX, RCX
    ands x22, x22, x21
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#19211
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case76:
    // 0x7d039: DEC RCX
    cset w2, cs
    subs x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: AND RCX, RCX
    ands x21, x21, x21
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#19467
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case77:
    // 0x7d039: DEC RCX
    cset w2, cs
    subs x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: AND RDX, 0x7f
    movz x16, #0x7f
    ands x22, x22, x16
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#19724
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case78:
    // 0x7d039: DEC RCX
    cset w2, cs
    subs x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: OR RDX, RCX
    orr x22, x22, x21
    tst x22, x22
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#19979
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case79:
    // 0x7d039: DEC RCX
    cset w2, cs
    subs x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: OR RCX, RCX
    orr x21, x21, x21
    tst x21, x21
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#20235
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case80:
    // 0x7d039: DEC RCX
    cset w2, cs
    subs x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: OR RDX, 0x7f
    movz x16, #0x7f
    orr x22, x22, x16
    tst x22, x22
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#20492
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case81:
    // 0x7d039: DEC RCX
    cset w2, cs
    subs x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: XOR RDX, RCX
    eor x22, x22, x21
    tst x22, x22
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#20747
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case82:
    // 0x7d039: DEC RCX
    cset w2, cs
    subs x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: XOR RCX, RCX
    eor x21, x21, x21
    tst x21, x21
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#21003
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case83:
    // 0x7d039: DEC RCX
    cset w2, cs
    subs x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: XOR RDX, 0x7f
    movz x16, #0x7f
    eor x22, x22, x16
    tst x22, x22
    cfinv
    movz w19,#0x5678
    movk w19,#0x1234,lsl #16

mov x17,#21260
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
capture_arm:
adrp x16,state
add x16,x16,:lo12:state
str x19,[x16,#0]
str x21,[x16,#8]
str x22,[x16,#16]
str x20,[x16,#24]
str x26,[x16,#32]
str x25,[x16,#40]
str x23,[x16,#48]
str x24,[x16,#56]
str x8,[x16,#64]
str x9,[x16,#72]
str x10,[x16,#80]
str x11,[x16,#88]
str x12,[x16,#96]
str x13,[x16,#104]
str x14,[x16,#112]
str x15,[x16,#120]
str q0,[x16,#128]
str q1,[x16,#144]
str q2,[x16,#160]
str q3,[x16,#176]
str q4,[x16,#192]
str q5,[x16,#208]
str q6,[x16,#224]
str q7,[x16,#240]
str q8,[x16,#256]
str q9,[x16,#272]
str q10,[x16,#288]
str q11,[x16,#304]
str q12,[x16,#320]
str q13,[x16,#336]
str q14,[x16,#352]
str q15,[x16,#368]
str q16,[x16,#384]
str q17,[x16,#400]
str q18,[x16,#416]
str q19,[x16,#432]
str q20,[x16,#448]
str q21,[x16,#464]
str q22,[x16,#480]
str q23,[x16,#496]
str q24,[x16,#512]
str q25,[x16,#528]
str q26,[x16,#544]
str q27,[x16,#560]
str q28,[x16,#576]
str q29,[x16,#592]
str q30,[x16,#608]
str q31,[x16,#624]
mrs x17,nzcv
str x17,[x16,#640]
ldp q14,q15,[sp],#32
ldp q12,q13,[sp],#32
ldp q10,q11,[sp],#32
ldp q8,q9,[sp],#32
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret
.section .note.GNU-stack,"",@progbits
