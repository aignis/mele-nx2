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
case0:
    // 0x7ccdd: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    bl callback_observer
    // 0x7ccdf: ADD RDX, RDI
    adds x22, x22, x24

cfinv
mov x17,#52450
movk x17,#7,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case1:
    // 0x7d039: INC RCX
    cset w2, cs
    adds x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: ADD RDX, 0x30
    adds x22, x22, #48

cfinv
mov x17,#53312
movk x17,#7,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case2:
    // 0x7d411: INC EBX
    cset w2, cs
    adds w20, w20, #1
    rmif x2, #63, #2
    // 0x7d413: CMP EBX, 0x4
    cmp w20, #4

mov x17,#54294
movk x17,#7,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case3:
    // 0x7d4c4: INC EBX
    cset w2, cs
    adds w20, w20, #1
    rmif x2, #63, #2
    // 0x7d4c6: CMP EBX, 0x4
    cmp w20, #4

mov x17,#54473
movk x17,#7,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case4:
    // 0x7d6e9: INC EBX
    cset w2, cs
    adds w20, w20, #1
    rmif x2, #63, #2
    // 0x7d6eb: CMP EBX, 0x4
    cmp w20, #4

mov x17,#55022
movk x17,#7,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case5:
    // 0x7d7a0: INC EBX
    cset w2, cs
    adds w20, w20, #1
    rmif x2, #63, #2
    // 0x7d7a2: CMP EBX, 0x4
    cmp w20, #4

mov x17,#55205
movk x17,#7,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case6:
    // 0x7dccc: INC R9
    cset w2, cs
    adds x9, x9, #1
    rmif x2, #63, #2
    // 0x7dccf: CMP R9, 0x7
    cmp x9, #7

mov x17,#56531
movk x17,#7,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case7:
    // 0x7de74: INC R9
    cset w2, cs
    adds x9, x9, #1
    rmif x2, #63, #2
    // 0x7de77: CMP R9, 0x7
    cmp x9, #7

mov x17,#56955
movk x17,#7,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case8:
    // 0x7e1fe: INC RDI
    cset w2, cs
    adds x24, x24, #1
    rmif x2, #63, #2
    // 0x7e201: CMP RDI, RDX
    cmp x24, x22

mov x17,#57860
movk x17,#7,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case9:
    // 0x7ea8f: INC R9
    cset w2, cs
    adds x9, x9, #1
    rmif x2, #63, #2
    // 0x7ea92: CMP R9, 0x7
    cmp x9, #7

mov x17,#60054
movk x17,#7,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case10:
    // 0x7f1f3: INC RAX
    cset w2, cs
    adds x19, x19, #1
    rmif x2, #63, #2
    // 0x7f1f6: CMP RAX, RDX
    cmp x19, x22

mov x17,#61945
movk x17,#7,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case11:
    // 0x7fc82: INC R14
    cset w2, cs
    adds x14, x14, #1
    rmif x2, #63, #2
    // 0x7fc85: ADD RBX, 0x30
    adds x20, x20, #48

cfinv
mov x17,#64649
movk x17,#7,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case12:
    // 0x80b5b: INC EBX
    cset w2, cs
    adds w20, w20, #1
    rmif x2, #63, #2
    // 0x80b5d: SUB RSI, RDX
    subs x23, x23, x22

mov x17,#2912
movk x17,#8,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case13:
    // 0x812f2: INC RBX
    cset w2, cs
    adds x20, x20, #1
    rmif x2, #63, #2
    // 0x812f5: CMP RBX, 0x2
    cmp x20, #2

mov x17,#4857
movk x17,#8,lsl #16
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
callback_observer:
    mrs x0,nzcv
    adrp x16,context
    str x0,[x16,:lo12:context]
    ret
.section .note.GNU-stack,"",@progbits
