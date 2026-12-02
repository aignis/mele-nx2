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
mov x27,#0
mov x28,#0
adrp x16,which_case
ldr x16,[x16,:lo12:which_case]
cbnz x16,case2
b case1
case1:
    // 0x7e578: CMP RBX, 0x5
    cmp x20, #5
    // 0x7e57c: JA .+52
    b.hi L_fn_0x7b330_loc_0x7e5b2

L_fn_0x7b330_loc_0x7e57e:
    // 0x7e57e: LEA EDI, [RCX-0x1]
    mov x16, x21
    sub x16, x16, #1
    mov w24, w16
    // 0x7e581: LEA RDX, [RIP+0x1c86478]
    movz x16, #0x4a00, lsl #0
    movk x16, #0x1d0, lsl #16
    mov x22, x16
    // 0x7e588: MOVSXD R10, EDI
    sxtw x10, w24
    // 0x7e58b: MOVSXD RDI, [RDX+4*RBX]
    mov x16, x22
    add x16, x16, x20, lsl #2
    and x7, x16, #3
    cbz x7, L_t1511_tso_ok_1028
    ldrsw x24, [x28, x16]
    dmb ishld
    b L_t1511_tso_done_1028
L_t1511_tso_ok_1028:
    add x7, x28, x16
    ldapr w24, [x7]
    sxtw x24, w24
L_t1511_tso_done_1028:
    // 0x7e58f: MOV RAX, RDX
    mov x19, x22
    // 0x7e592: ADD RDI, RAX
    adds x24, x24, x19
    // 0x7e595: JMP RDI
    mov x0, x24
    cfinv
    mrs x17, nzcv
    movz x16, #0xb330, lsl #0
    movk x16, #0x7, lsl #16
    cmp x0, x16
    b.lo L_fn_0x7b330_outside_0x7e595
    movz x16, #0x132a, lsl #0
    movk x16, #0x8, lsl #16
    cmp x0, x16
    b.hs L_fn_0x7b330_outside_0x7e595
    msr nzcv, x17
    movz x16, #0xe597, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7e597
    movz x16, #0xe5b9, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7e5b9
    movz x16, #0xe5ca, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7e5ca
    movz x16, #0xe5ea, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7e5ea
    movz x16, #0xe602, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7e602
    movz x16, #0xe61a, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7e61a
    b L_fn_0x7b330_not_local_0x7e595
L_fn_0x7b330_outside_0x7e595:
    msr nzcv, x17
L_fn_0x7b330_not_local_0x7e595:
    ldr x30, [sp], #16
    b _recomp_indirect_jump


L_fn_0x7b330_loc_0x7e597:
movz x17,#58775
movk x17,#7,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
L_fn_0x7b330_loc_0x7e5b9:
movz x17,#58809
movk x17,#7,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
L_fn_0x7b330_loc_0x7e5ca:
movz x17,#58826
movk x17,#7,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
L_fn_0x7b330_loc_0x7e5ea:
movz x17,#58858
movk x17,#7,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
L_fn_0x7b330_loc_0x7e602:
movz x17,#58882
movk x17,#7,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
L_fn_0x7b330_loc_0x7e61a:
movz x17,#58906
movk x17,#7,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
L_fn_0x7b330_loc_0x7e5b2:
movz x17,#58802
movk x17,#7,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
case2:
    // 0x7f07a: CMP RBX, 0x5
    cmp x20, #5
    // 0x7f07e: JA .+54
    b.hi L_fn_0x7b330_loc_0x7f0b6

L_fn_0x7b330_loc_0x7f080:
    // 0x7f080: LEA ESI, [R8-0x1]
    mov x16, x8
    sub x16, x16, #1
    mov w23, w16
    // 0x7f084: LEA R14, [RIP+0x1c859bd]
    movz x16, #0x4a48, lsl #0
    movk x16, #0x1d0, lsl #16
    mov x14, x16
    // 0x7f08b: MOVSXD R9, ESI
    sxtw x9, w23
    // 0x7f08e: MOVSXD RSI, [R14+4*RBX]
    mov x16, x14
    add x16, x16, x20, lsl #2
    and x7, x16, #3
    cbz x7, L_t1511_tso_ok_1332
    ldrsw x23, [x28, x16]
    dmb ishld
    b L_t1511_tso_done_1332
L_t1511_tso_ok_1332:
    add x7, x28, x16
    ldapr w23, [x7]
    sxtw x23, w23
L_t1511_tso_done_1332:
    // 0x7f092: MOV RCX, R14
    mov x21, x14
    // 0x7f095: ADD RSI, RCX
    adds x23, x23, x21
    // 0x7f098: JMP RSI
    mov x0, x23
    cfinv
    mrs x17, nzcv
    movz x16, #0xb330, lsl #0
    movk x16, #0x7, lsl #16
    cmp x0, x16
    b.lo L_fn_0x7b330_outside_0x7f098
    movz x16, #0x132a, lsl #0
    movk x16, #0x8, lsl #16
    cmp x0, x16
    b.hs L_fn_0x7b330_outside_0x7f098
    msr nzcv, x17
    movz x16, #0xf09a, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7f09a
    movz x16, #0xf0bd, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7f0bd
    movz x16, #0xf0ce, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7f0ce
    movz x16, #0xf0ef, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7f0ef
    movz x16, #0xf108, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7f108
    movz x16, #0xf120, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7f120
    b L_fn_0x7b330_not_local_0x7f098
L_fn_0x7b330_outside_0x7f098:
    msr nzcv, x17
L_fn_0x7b330_not_local_0x7f098:
    ldr x30, [sp], #16
    b _recomp_indirect_jump


L_fn_0x7b330_loc_0x7f09a:
movz x17,#61594
movk x17,#7,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
L_fn_0x7b330_loc_0x7f0bd:
movz x17,#61629
movk x17,#7,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
L_fn_0x7b330_loc_0x7f0ce:
movz x17,#61646
movk x17,#7,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
L_fn_0x7b330_loc_0x7f0ef:
movz x17,#61679
movk x17,#7,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
L_fn_0x7b330_loc_0x7f108:
movz x17,#61704
movk x17,#7,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
L_fn_0x7b330_loc_0x7f120:
movz x17,#61728
movk x17,#7,lsl #16
adrp x16,hit_pc
str x17,[x16,:lo12:hit_pc]
b capture_arm
L_fn_0x7b330_loc_0x7f0b6:
movz x17,#61622
movk x17,#7,lsl #16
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
_recomp_indirect_jump:
brk #1
_recomp_guest_context_v2:
adrp x16,context
add x16,x16,:lo12:context
ret
.section .note.GNU-stack,"",@progbits
