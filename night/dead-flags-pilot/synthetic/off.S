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

case0:
    // 0x7ccdd: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: ADD EDX, ECX
    adds w22, w22, w21
    cfinv

mov x17,#4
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

mov x17,#260
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case2:
    // 0x7ccdd: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: SUB EDX, ECX
    subs w22, w22, w21

mov x17,#516
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case3:
    // 0x7ccdd: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: SUB ECX, ECX
    subs w21, w21, w21

mov x17,#772
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case4:
    // 0x7ccdd: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: CMP EDX, ECX
    cmp w22, w21

mov x17,#1028
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case5:
    // 0x7ccdd: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: CMP ECX, ECX
    cmp w21, w21

mov x17,#1284
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case6:
    // 0x7ccdd: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: TEST EDX, ECX
    tst w22, w21
    cfinv

mov x17,#1540
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case7:
    // 0x7ccdd: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: TEST ECX, ECX
    tst w21, w21
    cfinv

mov x17,#1796
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case8:
    // 0x7ccdd: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: AND EDX, ECX
    ands w22, w22, w21
    cfinv

mov x17,#2052
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case9:
    // 0x7ccdd: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: AND ECX, ECX
    ands w21, w21, w21
    cfinv

mov x17,#2308
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case10:
    // 0x7ccdd: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: OR EDX, ECX
    orr w22, w22, w21
    tst w22, w22
    cfinv

mov x17,#2564
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case11:
    // 0x7ccdd: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: OR ECX, ECX
    orr w21, w21, w21
    tst w21, w21
    cfinv

mov x17,#2820
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case12:
    // 0x7ccdd: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: XOR EDX, ECX
    eor w22, w22, w21
    tst w22, w22
    cfinv

mov x17,#3076
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case13:
    // 0x7ccdd: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: XOR ECX, ECX
    eor w21, w21, w21
    tst w21, w21
    cfinv

mov x17,#3332
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case14:
    // 0x7ccdd: DEC ECX
    cset w2, cs
    subs w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: ADD EDX, ECX
    adds w22, w22, w21
    cfinv

mov x17,#3588
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case15:
    // 0x7ccdd: DEC ECX
    cset w2, cs
    subs w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: ADD ECX, ECX
    adds w21, w21, w21
    cfinv

mov x17,#3844
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case16:
    // 0x7ccdd: DEC ECX
    cset w2, cs
    subs w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: SUB EDX, ECX
    subs w22, w22, w21

mov x17,#4100
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case17:
    // 0x7ccdd: DEC ECX
    cset w2, cs
    subs w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: SUB ECX, ECX
    subs w21, w21, w21

mov x17,#4356
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case18:
    // 0x7ccdd: DEC ECX
    cset w2, cs
    subs w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: CMP EDX, ECX
    cmp w22, w21

mov x17,#4612
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case19:
    // 0x7ccdd: DEC ECX
    cset w2, cs
    subs w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: CMP ECX, ECX
    cmp w21, w21

mov x17,#4868
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case20:
    // 0x7ccdd: DEC ECX
    cset w2, cs
    subs w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: TEST EDX, ECX
    tst w22, w21
    cfinv

mov x17,#5124
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case21:
    // 0x7ccdd: DEC ECX
    cset w2, cs
    subs w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: TEST ECX, ECX
    tst w21, w21
    cfinv

mov x17,#5380
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case22:
    // 0x7ccdd: DEC ECX
    cset w2, cs
    subs w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: AND EDX, ECX
    ands w22, w22, w21
    cfinv

mov x17,#5636
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case23:
    // 0x7ccdd: DEC ECX
    cset w2, cs
    subs w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: AND ECX, ECX
    ands w21, w21, w21
    cfinv

mov x17,#5892
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case24:
    // 0x7ccdd: DEC ECX
    cset w2, cs
    subs w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: OR EDX, ECX
    orr w22, w22, w21
    tst w22, w22
    cfinv

mov x17,#6148
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case25:
    // 0x7ccdd: DEC ECX
    cset w2, cs
    subs w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: OR ECX, ECX
    orr w21, w21, w21
    tst w21, w21
    cfinv

mov x17,#6404
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case26:
    // 0x7ccdd: DEC ECX
    cset w2, cs
    subs w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: XOR EDX, ECX
    eor w22, w22, w21
    tst w22, w22
    cfinv

mov x17,#6660
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case27:
    // 0x7ccdd: DEC ECX
    cset w2, cs
    subs w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: XOR ECX, ECX
    eor w21, w21, w21
    tst w21, w21
    cfinv

mov x17,#6916
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case28:
    // 0x7d039: INC RCX
    cset w2, cs
    adds x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: ADD RDX, RCX
    adds x22, x22, x21
    cfinv

mov x17,#7174
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case29:
    // 0x7d039: INC RCX
    cset w2, cs
    adds x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: ADD RCX, RCX
    adds x21, x21, x21
    cfinv

mov x17,#7430
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case30:
    // 0x7d039: INC RCX
    cset w2, cs
    adds x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: SUB RDX, RCX
    subs x22, x22, x21

mov x17,#7686
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case31:
    // 0x7d039: INC RCX
    cset w2, cs
    adds x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: SUB RCX, RCX
    subs x21, x21, x21

mov x17,#7942
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case32:
    // 0x7d039: INC RCX
    cset w2, cs
    adds x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: CMP RDX, RCX
    cmp x22, x21

mov x17,#8198
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case33:
    // 0x7d039: INC RCX
    cset w2, cs
    adds x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: CMP RCX, RCX
    cmp x21, x21

mov x17,#8454
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case34:
    // 0x7d039: INC RCX
    cset w2, cs
    adds x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: TEST RDX, RCX
    tst x22, x21
    cfinv

mov x17,#8710
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case35:
    // 0x7d039: INC RCX
    cset w2, cs
    adds x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: TEST RCX, RCX
    tst x21, x21
    cfinv

mov x17,#8966
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case36:
    // 0x7d039: INC RCX
    cset w2, cs
    adds x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: AND RDX, RCX
    ands x22, x22, x21
    cfinv

mov x17,#9222
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case37:
    // 0x7d039: INC RCX
    cset w2, cs
    adds x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: AND RCX, RCX
    ands x21, x21, x21
    cfinv

mov x17,#9478
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case38:
    // 0x7d039: INC RCX
    cset w2, cs
    adds x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: OR RDX, RCX
    orr x22, x22, x21
    tst x22, x22
    cfinv

mov x17,#9734
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case39:
    // 0x7d039: INC RCX
    cset w2, cs
    adds x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: OR RCX, RCX
    orr x21, x21, x21
    tst x21, x21
    cfinv

mov x17,#9990
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case40:
    // 0x7d039: INC RCX
    cset w2, cs
    adds x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: XOR RDX, RCX
    eor x22, x22, x21
    tst x22, x22
    cfinv

mov x17,#10246
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case41:
    // 0x7d039: INC RCX
    cset w2, cs
    adds x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: XOR RCX, RCX
    eor x21, x21, x21
    tst x21, x21
    cfinv

mov x17,#10502
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case42:
    // 0x7d039: DEC RCX
    cset w2, cs
    subs x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: ADD RDX, RCX
    adds x22, x22, x21
    cfinv

mov x17,#10758
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case43:
    // 0x7d039: DEC RCX
    cset w2, cs
    subs x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: ADD RCX, RCX
    adds x21, x21, x21
    cfinv

mov x17,#11014
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case44:
    // 0x7d039: DEC RCX
    cset w2, cs
    subs x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: SUB RDX, RCX
    subs x22, x22, x21

mov x17,#11270
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case45:
    // 0x7d039: DEC RCX
    cset w2, cs
    subs x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: SUB RCX, RCX
    subs x21, x21, x21

mov x17,#11526
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case46:
    // 0x7d039: DEC RCX
    cset w2, cs
    subs x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: CMP RDX, RCX
    cmp x22, x21

mov x17,#11782
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case47:
    // 0x7d039: DEC RCX
    cset w2, cs
    subs x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: CMP RCX, RCX
    cmp x21, x21

mov x17,#12038
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case48:
    // 0x7d039: DEC RCX
    cset w2, cs
    subs x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: TEST RDX, RCX
    tst x22, x21
    cfinv

mov x17,#12294
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case49:
    // 0x7d039: DEC RCX
    cset w2, cs
    subs x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: TEST RCX, RCX
    tst x21, x21
    cfinv

mov x17,#12550
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case50:
    // 0x7d039: DEC RCX
    cset w2, cs
    subs x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: AND RDX, RCX
    ands x22, x22, x21
    cfinv

mov x17,#12806
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case51:
    // 0x7d039: DEC RCX
    cset w2, cs
    subs x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: AND RCX, RCX
    ands x21, x21, x21
    cfinv

mov x17,#13062
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case52:
    // 0x7d039: DEC RCX
    cset w2, cs
    subs x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: OR RDX, RCX
    orr x22, x22, x21
    tst x22, x22
    cfinv

mov x17,#13318
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case53:
    // 0x7d039: DEC RCX
    cset w2, cs
    subs x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: OR RCX, RCX
    orr x21, x21, x21
    tst x21, x21
    cfinv

mov x17,#13574
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case54:
    // 0x7d039: DEC RCX
    cset w2, cs
    subs x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: XOR RDX, RCX
    eor x22, x22, x21
    tst x22, x22
    cfinv

mov x17,#13830
movk x17,#2,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case55:
    // 0x7d039: DEC RCX
    cset w2, cs
    subs x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: XOR RCX, RCX
    eor x21, x21, x21
    tst x21, x21
    cfinv

mov x17,#14086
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
