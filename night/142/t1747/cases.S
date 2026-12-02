.arch armv8.4-a
.text
.global Control_0
Control_0:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI]
    mov x16, x24
    ldrb w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_0
Candidate_0:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI]
    mov x16, x24
    add x7, x28, x16
    ldaprb w19, [x7]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_1
Control_1:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0x1]
    mov x16, x24
    add x16, x16, #1
    ldrb w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_1
Candidate_1:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0x1]
    mov x16, x24
    add x16, x16, #1
    add x7, x28, x16
    ldaprb w19, [x7]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_2
Control_2:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0x2]
    mov x16, x24
    add x16, x16, #2
    ldrb w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_2
Candidate_2:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0x2]
    mov x16, x24
    add x16, x16, #2
    add x7, x28, x16
    ldaprb w19, [x7]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_3
Control_3:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0x3]
    mov x16, x24
    add x16, x16, #3
    ldrb w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_3
Candidate_3:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0x3]
    mov x16, x24
    add x16, x16, #3
    add x7, x28, x16
    ldaprb w19, [x7]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_4
Control_4:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0x4]
    mov x16, x24
    add x16, x16, #4
    ldrb w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_4
Candidate_4:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0x4]
    mov x16, x24
    add x16, x16, #4
    add x7, x28, x16
    ldaprb w19, [x7]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_5
Control_5:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0x5]
    mov x16, x24
    add x16, x16, #5
    ldrb w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_5
Candidate_5:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0x5]
    mov x16, x24
    add x16, x16, #5
    add x7, x28, x16
    ldaprb w19, [x7]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_6
Control_6:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0x6]
    mov x16, x24
    add x16, x16, #6
    ldrb w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_6
Candidate_6:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0x6]
    mov x16, x24
    add x16, x16, #6
    add x7, x28, x16
    ldaprb w19, [x7]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_7
Control_7:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0x7]
    mov x16, x24
    add x16, x16, #7
    ldrb w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_7
Candidate_7:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0x7]
    mov x16, x24
    add x16, x16, #7
    add x7, x28, x16
    ldaprb w19, [x7]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_8
Control_8:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0x8]
    mov x16, x24
    add x16, x16, #8
    ldrb w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_8
Candidate_8:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0x8]
    mov x16, x24
    add x16, x16, #8
    add x7, x28, x16
    ldaprb w19, [x7]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_9
Control_9:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0x9]
    mov x16, x24
    add x16, x16, #9
    ldrb w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_9
Candidate_9:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0x9]
    mov x16, x24
    add x16, x16, #9
    add x7, x28, x16
    ldaprb w19, [x7]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_10
Control_10:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0xa]
    mov x16, x24
    add x16, x16, #10
    ldrb w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_10
Candidate_10:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0xa]
    mov x16, x24
    add x16, x16, #10
    add x7, x28, x16
    ldaprb w19, [x7]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_11
Control_11:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0xb]
    mov x16, x24
    add x16, x16, #11
    ldrb w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_11
Candidate_11:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0xb]
    mov x16, x24
    add x16, x16, #11
    add x7, x28, x16
    ldaprb w19, [x7]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_12
Control_12:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0xc]
    mov x16, x24
    add x16, x16, #12
    ldrb w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_12
Candidate_12:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0xc]
    mov x16, x24
    add x16, x16, #12
    add x7, x28, x16
    ldaprb w19, [x7]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_13
Control_13:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0xd]
    mov x16, x24
    add x16, x16, #13
    ldrb w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_13
Candidate_13:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0xd]
    mov x16, x24
    add x16, x16, #13
    add x7, x28, x16
    ldaprb w19, [x7]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_14
Control_14:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0xe]
    mov x16, x24
    add x16, x16, #14
    ldrb w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_14
Candidate_14:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0xe]
    mov x16, x24
    add x16, x16, #14
    add x7, x28, x16
    ldaprb w19, [x7]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_15
Control_15:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0xf]
    mov x16, x24
    add x16, x16, #15
    ldrb w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_15
Candidate_15:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0xf]
    mov x16, x24
    add x16, x16, #15
    add x7, x28, x16
    ldaprb w19, [x7]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_16
Control_16:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI]
    mov x16, x24
    ldrh w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_16
Candidate_16:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI]
    mov x16, x24
    and x7, x16, #1
    cbz x7, L_tso_ok_1_Candidate_16
    ldrh w19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_16
L_tso_ok_1_Candidate_16:
    add x7, x28, x16
    ldaprh w19, [x7]
L_tso_done_1_Candidate_16:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_17
Control_17:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0x1]
    mov x16, x24
    add x16, x16, #1
    ldrh w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_17
Candidate_17:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0x1]
    mov x16, x24
    add x16, x16, #1
    and x7, x16, #1
    cbz x7, L_tso_ok_1_Candidate_17
    ldrh w19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_17
L_tso_ok_1_Candidate_17:
    add x7, x28, x16
    ldaprh w19, [x7]
L_tso_done_1_Candidate_17:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_18
Control_18:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0x2]
    mov x16, x24
    add x16, x16, #2
    ldrh w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_18
Candidate_18:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0x2]
    mov x16, x24
    add x16, x16, #2
    and x7, x16, #1
    cbz x7, L_tso_ok_1_Candidate_18
    ldrh w19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_18
L_tso_ok_1_Candidate_18:
    add x7, x28, x16
    ldaprh w19, [x7]
L_tso_done_1_Candidate_18:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_19
Control_19:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0x3]
    mov x16, x24
    add x16, x16, #3
    ldrh w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_19
Candidate_19:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0x3]
    mov x16, x24
    add x16, x16, #3
    and x7, x16, #1
    cbz x7, L_tso_ok_1_Candidate_19
    ldrh w19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_19
L_tso_ok_1_Candidate_19:
    add x7, x28, x16
    ldaprh w19, [x7]
L_tso_done_1_Candidate_19:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_20
Control_20:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0x4]
    mov x16, x24
    add x16, x16, #4
    ldrh w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_20
Candidate_20:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0x4]
    mov x16, x24
    add x16, x16, #4
    and x7, x16, #1
    cbz x7, L_tso_ok_1_Candidate_20
    ldrh w19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_20
L_tso_ok_1_Candidate_20:
    add x7, x28, x16
    ldaprh w19, [x7]
L_tso_done_1_Candidate_20:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_21
Control_21:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0x5]
    mov x16, x24
    add x16, x16, #5
    ldrh w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_21
Candidate_21:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0x5]
    mov x16, x24
    add x16, x16, #5
    and x7, x16, #1
    cbz x7, L_tso_ok_1_Candidate_21
    ldrh w19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_21
L_tso_ok_1_Candidate_21:
    add x7, x28, x16
    ldaprh w19, [x7]
L_tso_done_1_Candidate_21:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_22
Control_22:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0x6]
    mov x16, x24
    add x16, x16, #6
    ldrh w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_22
Candidate_22:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0x6]
    mov x16, x24
    add x16, x16, #6
    and x7, x16, #1
    cbz x7, L_tso_ok_1_Candidate_22
    ldrh w19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_22
L_tso_ok_1_Candidate_22:
    add x7, x28, x16
    ldaprh w19, [x7]
L_tso_done_1_Candidate_22:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_23
Control_23:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0x7]
    mov x16, x24
    add x16, x16, #7
    ldrh w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_23
Candidate_23:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0x7]
    mov x16, x24
    add x16, x16, #7
    and x7, x16, #1
    cbz x7, L_tso_ok_1_Candidate_23
    ldrh w19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_23
L_tso_ok_1_Candidate_23:
    add x7, x28, x16
    ldaprh w19, [x7]
L_tso_done_1_Candidate_23:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_24
Control_24:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0x8]
    mov x16, x24
    add x16, x16, #8
    ldrh w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_24
Candidate_24:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0x8]
    mov x16, x24
    add x16, x16, #8
    and x7, x16, #1
    cbz x7, L_tso_ok_1_Candidate_24
    ldrh w19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_24
L_tso_ok_1_Candidate_24:
    add x7, x28, x16
    ldaprh w19, [x7]
L_tso_done_1_Candidate_24:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_25
Control_25:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0x9]
    mov x16, x24
    add x16, x16, #9
    ldrh w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_25
Candidate_25:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0x9]
    mov x16, x24
    add x16, x16, #9
    and x7, x16, #1
    cbz x7, L_tso_ok_1_Candidate_25
    ldrh w19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_25
L_tso_ok_1_Candidate_25:
    add x7, x28, x16
    ldaprh w19, [x7]
L_tso_done_1_Candidate_25:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_26
Control_26:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0xa]
    mov x16, x24
    add x16, x16, #10
    ldrh w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_26
Candidate_26:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0xa]
    mov x16, x24
    add x16, x16, #10
    and x7, x16, #1
    cbz x7, L_tso_ok_1_Candidate_26
    ldrh w19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_26
L_tso_ok_1_Candidate_26:
    add x7, x28, x16
    ldaprh w19, [x7]
L_tso_done_1_Candidate_26:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_27
Control_27:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0xb]
    mov x16, x24
    add x16, x16, #11
    ldrh w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_27
Candidate_27:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0xb]
    mov x16, x24
    add x16, x16, #11
    and x7, x16, #1
    cbz x7, L_tso_ok_1_Candidate_27
    ldrh w19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_27
L_tso_ok_1_Candidate_27:
    add x7, x28, x16
    ldaprh w19, [x7]
L_tso_done_1_Candidate_27:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_28
Control_28:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0xc]
    mov x16, x24
    add x16, x16, #12
    ldrh w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_28
Candidate_28:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0xc]
    mov x16, x24
    add x16, x16, #12
    and x7, x16, #1
    cbz x7, L_tso_ok_1_Candidate_28
    ldrh w19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_28
L_tso_ok_1_Candidate_28:
    add x7, x28, x16
    ldaprh w19, [x7]
L_tso_done_1_Candidate_28:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_29
Control_29:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0xd]
    mov x16, x24
    add x16, x16, #13
    ldrh w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_29
Candidate_29:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0xd]
    mov x16, x24
    add x16, x16, #13
    and x7, x16, #1
    cbz x7, L_tso_ok_1_Candidate_29
    ldrh w19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_29
L_tso_ok_1_Candidate_29:
    add x7, x28, x16
    ldaprh w19, [x7]
L_tso_done_1_Candidate_29:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_30
Control_30:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0xe]
    mov x16, x24
    add x16, x16, #14
    ldrh w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_30
Candidate_30:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0xe]
    mov x16, x24
    add x16, x16, #14
    and x7, x16, #1
    cbz x7, L_tso_ok_1_Candidate_30
    ldrh w19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_30
L_tso_ok_1_Candidate_30:
    add x7, x28, x16
    ldaprh w19, [x7]
L_tso_done_1_Candidate_30:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_31
Control_31:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0xf]
    mov x16, x24
    add x16, x16, #15
    ldrh w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_31
Candidate_31:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVZX EAX, [RDI+0xf]
    mov x16, x24
    add x16, x16, #15
    and x7, x16, #1
    cbz x7, L_tso_ok_1_Candidate_31
    ldrh w19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_31
L_tso_ok_1_Candidate_31:
    add x7, x28, x16
    ldaprh w19, [x7]
L_tso_done_1_Candidate_31:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_32
Control_32:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV EAX, [RDI]
    mov x16, x24
    ldr w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_32
Candidate_32:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV EAX, [RDI]
    mov x16, x24
    and x7, x16, #3
    cbz x7, L_tso_ok_1_Candidate_32
    ldr w19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_32
L_tso_ok_1_Candidate_32:
    add x7, x28, x16
    ldapr w19, [x7]
L_tso_done_1_Candidate_32:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_33
Control_33:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV EAX, [RDI+0x1]
    mov x16, x24
    add x16, x16, #1
    ldr w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_33
Candidate_33:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV EAX, [RDI+0x1]
    mov x16, x24
    add x16, x16, #1
    and x7, x16, #3
    cbz x7, L_tso_ok_1_Candidate_33
    ldr w19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_33
L_tso_ok_1_Candidate_33:
    add x7, x28, x16
    ldapr w19, [x7]
L_tso_done_1_Candidate_33:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_34
Control_34:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV EAX, [RDI+0x2]
    mov x16, x24
    add x16, x16, #2
    ldr w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_34
Candidate_34:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV EAX, [RDI+0x2]
    mov x16, x24
    add x16, x16, #2
    and x7, x16, #3
    cbz x7, L_tso_ok_1_Candidate_34
    ldr w19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_34
L_tso_ok_1_Candidate_34:
    add x7, x28, x16
    ldapr w19, [x7]
L_tso_done_1_Candidate_34:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_35
Control_35:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV EAX, [RDI+0x3]
    mov x16, x24
    add x16, x16, #3
    ldr w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_35
Candidate_35:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV EAX, [RDI+0x3]
    mov x16, x24
    add x16, x16, #3
    and x7, x16, #3
    cbz x7, L_tso_ok_1_Candidate_35
    ldr w19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_35
L_tso_ok_1_Candidate_35:
    add x7, x28, x16
    ldapr w19, [x7]
L_tso_done_1_Candidate_35:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_36
Control_36:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV EAX, [RDI+0x4]
    mov x16, x24
    add x16, x16, #4
    ldr w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_36
Candidate_36:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV EAX, [RDI+0x4]
    mov x16, x24
    add x16, x16, #4
    and x7, x16, #3
    cbz x7, L_tso_ok_1_Candidate_36
    ldr w19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_36
L_tso_ok_1_Candidate_36:
    add x7, x28, x16
    ldapr w19, [x7]
L_tso_done_1_Candidate_36:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_37
Control_37:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV EAX, [RDI+0x5]
    mov x16, x24
    add x16, x16, #5
    ldr w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_37
Candidate_37:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV EAX, [RDI+0x5]
    mov x16, x24
    add x16, x16, #5
    and x7, x16, #3
    cbz x7, L_tso_ok_1_Candidate_37
    ldr w19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_37
L_tso_ok_1_Candidate_37:
    add x7, x28, x16
    ldapr w19, [x7]
L_tso_done_1_Candidate_37:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_38
Control_38:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV EAX, [RDI+0x6]
    mov x16, x24
    add x16, x16, #6
    ldr w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_38
Candidate_38:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV EAX, [RDI+0x6]
    mov x16, x24
    add x16, x16, #6
    and x7, x16, #3
    cbz x7, L_tso_ok_1_Candidate_38
    ldr w19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_38
L_tso_ok_1_Candidate_38:
    add x7, x28, x16
    ldapr w19, [x7]
L_tso_done_1_Candidate_38:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_39
Control_39:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV EAX, [RDI+0x7]
    mov x16, x24
    add x16, x16, #7
    ldr w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_39
Candidate_39:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV EAX, [RDI+0x7]
    mov x16, x24
    add x16, x16, #7
    and x7, x16, #3
    cbz x7, L_tso_ok_1_Candidate_39
    ldr w19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_39
L_tso_ok_1_Candidate_39:
    add x7, x28, x16
    ldapr w19, [x7]
L_tso_done_1_Candidate_39:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_40
Control_40:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV EAX, [RDI+0x8]
    mov x16, x24
    add x16, x16, #8
    ldr w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_40
Candidate_40:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV EAX, [RDI+0x8]
    mov x16, x24
    add x16, x16, #8
    and x7, x16, #3
    cbz x7, L_tso_ok_1_Candidate_40
    ldr w19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_40
L_tso_ok_1_Candidate_40:
    add x7, x28, x16
    ldapr w19, [x7]
L_tso_done_1_Candidate_40:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_41
Control_41:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV EAX, [RDI+0x9]
    mov x16, x24
    add x16, x16, #9
    ldr w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_41
Candidate_41:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV EAX, [RDI+0x9]
    mov x16, x24
    add x16, x16, #9
    and x7, x16, #3
    cbz x7, L_tso_ok_1_Candidate_41
    ldr w19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_41
L_tso_ok_1_Candidate_41:
    add x7, x28, x16
    ldapr w19, [x7]
L_tso_done_1_Candidate_41:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_42
Control_42:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV EAX, [RDI+0xa]
    mov x16, x24
    add x16, x16, #10
    ldr w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_42
Candidate_42:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV EAX, [RDI+0xa]
    mov x16, x24
    add x16, x16, #10
    and x7, x16, #3
    cbz x7, L_tso_ok_1_Candidate_42
    ldr w19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_42
L_tso_ok_1_Candidate_42:
    add x7, x28, x16
    ldapr w19, [x7]
L_tso_done_1_Candidate_42:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_43
Control_43:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV EAX, [RDI+0xb]
    mov x16, x24
    add x16, x16, #11
    ldr w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_43
Candidate_43:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV EAX, [RDI+0xb]
    mov x16, x24
    add x16, x16, #11
    and x7, x16, #3
    cbz x7, L_tso_ok_1_Candidate_43
    ldr w19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_43
L_tso_ok_1_Candidate_43:
    add x7, x28, x16
    ldapr w19, [x7]
L_tso_done_1_Candidate_43:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_44
Control_44:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV EAX, [RDI+0xc]
    mov x16, x24
    add x16, x16, #12
    ldr w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_44
Candidate_44:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV EAX, [RDI+0xc]
    mov x16, x24
    add x16, x16, #12
    and x7, x16, #3
    cbz x7, L_tso_ok_1_Candidate_44
    ldr w19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_44
L_tso_ok_1_Candidate_44:
    add x7, x28, x16
    ldapr w19, [x7]
L_tso_done_1_Candidate_44:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_45
Control_45:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV EAX, [RDI+0xd]
    mov x16, x24
    add x16, x16, #13
    ldr w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_45
Candidate_45:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV EAX, [RDI+0xd]
    mov x16, x24
    add x16, x16, #13
    and x7, x16, #3
    cbz x7, L_tso_ok_1_Candidate_45
    ldr w19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_45
L_tso_ok_1_Candidate_45:
    add x7, x28, x16
    ldapr w19, [x7]
L_tso_done_1_Candidate_45:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_46
Control_46:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV EAX, [RDI+0xe]
    mov x16, x24
    add x16, x16, #14
    ldr w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_46
Candidate_46:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV EAX, [RDI+0xe]
    mov x16, x24
    add x16, x16, #14
    and x7, x16, #3
    cbz x7, L_tso_ok_1_Candidate_46
    ldr w19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_46
L_tso_ok_1_Candidate_46:
    add x7, x28, x16
    ldapr w19, [x7]
L_tso_done_1_Candidate_46:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_47
Control_47:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV EAX, [RDI+0xf]
    mov x16, x24
    add x16, x16, #15
    ldr w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_47
Candidate_47:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV EAX, [RDI+0xf]
    mov x16, x24
    add x16, x16, #15
    and x7, x16, #3
    cbz x7, L_tso_ok_1_Candidate_47
    ldr w19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_47
L_tso_ok_1_Candidate_47:
    add x7, x28, x16
    ldapr w19, [x7]
L_tso_done_1_Candidate_47:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_48
Control_48:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV RAX, [RDI]
    mov x16, x24
    ldr x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_48
Candidate_48:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV RAX, [RDI]
    mov x16, x24
    and x7, x16, #7
    cbz x7, L_tso_ok_1_Candidate_48
    ldr x19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_48
L_tso_ok_1_Candidate_48:
    add x7, x28, x16
    ldapr x19, [x7]
L_tso_done_1_Candidate_48:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_49
Control_49:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV RAX, [RDI+0x1]
    mov x16, x24
    add x16, x16, #1
    ldr x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_49
Candidate_49:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV RAX, [RDI+0x1]
    mov x16, x24
    add x16, x16, #1
    and x7, x16, #7
    cbz x7, L_tso_ok_1_Candidate_49
    ldr x19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_49
L_tso_ok_1_Candidate_49:
    add x7, x28, x16
    ldapr x19, [x7]
L_tso_done_1_Candidate_49:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_50
Control_50:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV RAX, [RDI+0x2]
    mov x16, x24
    add x16, x16, #2
    ldr x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_50
Candidate_50:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV RAX, [RDI+0x2]
    mov x16, x24
    add x16, x16, #2
    and x7, x16, #7
    cbz x7, L_tso_ok_1_Candidate_50
    ldr x19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_50
L_tso_ok_1_Candidate_50:
    add x7, x28, x16
    ldapr x19, [x7]
L_tso_done_1_Candidate_50:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_51
Control_51:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV RAX, [RDI+0x3]
    mov x16, x24
    add x16, x16, #3
    ldr x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_51
Candidate_51:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV RAX, [RDI+0x3]
    mov x16, x24
    add x16, x16, #3
    and x7, x16, #7
    cbz x7, L_tso_ok_1_Candidate_51
    ldr x19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_51
L_tso_ok_1_Candidate_51:
    add x7, x28, x16
    ldapr x19, [x7]
L_tso_done_1_Candidate_51:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_52
Control_52:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV RAX, [RDI+0x4]
    mov x16, x24
    add x16, x16, #4
    ldr x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_52
Candidate_52:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV RAX, [RDI+0x4]
    mov x16, x24
    add x16, x16, #4
    and x7, x16, #7
    cbz x7, L_tso_ok_1_Candidate_52
    ldr x19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_52
L_tso_ok_1_Candidate_52:
    add x7, x28, x16
    ldapr x19, [x7]
L_tso_done_1_Candidate_52:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_53
Control_53:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV RAX, [RDI+0x5]
    mov x16, x24
    add x16, x16, #5
    ldr x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_53
Candidate_53:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV RAX, [RDI+0x5]
    mov x16, x24
    add x16, x16, #5
    and x7, x16, #7
    cbz x7, L_tso_ok_1_Candidate_53
    ldr x19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_53
L_tso_ok_1_Candidate_53:
    add x7, x28, x16
    ldapr x19, [x7]
L_tso_done_1_Candidate_53:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_54
Control_54:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV RAX, [RDI+0x6]
    mov x16, x24
    add x16, x16, #6
    ldr x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_54
Candidate_54:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV RAX, [RDI+0x6]
    mov x16, x24
    add x16, x16, #6
    and x7, x16, #7
    cbz x7, L_tso_ok_1_Candidate_54
    ldr x19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_54
L_tso_ok_1_Candidate_54:
    add x7, x28, x16
    ldapr x19, [x7]
L_tso_done_1_Candidate_54:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_55
Control_55:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV RAX, [RDI+0x7]
    mov x16, x24
    add x16, x16, #7
    ldr x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_55
Candidate_55:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV RAX, [RDI+0x7]
    mov x16, x24
    add x16, x16, #7
    and x7, x16, #7
    cbz x7, L_tso_ok_1_Candidate_55
    ldr x19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_55
L_tso_ok_1_Candidate_55:
    add x7, x28, x16
    ldapr x19, [x7]
L_tso_done_1_Candidate_55:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_56
Control_56:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV RAX, [RDI+0x8]
    mov x16, x24
    add x16, x16, #8
    ldr x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_56
Candidate_56:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV RAX, [RDI+0x8]
    mov x16, x24
    add x16, x16, #8
    and x7, x16, #7
    cbz x7, L_tso_ok_1_Candidate_56
    ldr x19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_56
L_tso_ok_1_Candidate_56:
    add x7, x28, x16
    ldapr x19, [x7]
L_tso_done_1_Candidate_56:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_57
Control_57:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV RAX, [RDI+0x9]
    mov x16, x24
    add x16, x16, #9
    ldr x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_57
Candidate_57:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV RAX, [RDI+0x9]
    mov x16, x24
    add x16, x16, #9
    and x7, x16, #7
    cbz x7, L_tso_ok_1_Candidate_57
    ldr x19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_57
L_tso_ok_1_Candidate_57:
    add x7, x28, x16
    ldapr x19, [x7]
L_tso_done_1_Candidate_57:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_58
Control_58:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV RAX, [RDI+0xa]
    mov x16, x24
    add x16, x16, #10
    ldr x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_58
Candidate_58:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV RAX, [RDI+0xa]
    mov x16, x24
    add x16, x16, #10
    and x7, x16, #7
    cbz x7, L_tso_ok_1_Candidate_58
    ldr x19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_58
L_tso_ok_1_Candidate_58:
    add x7, x28, x16
    ldapr x19, [x7]
L_tso_done_1_Candidate_58:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_59
Control_59:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV RAX, [RDI+0xb]
    mov x16, x24
    add x16, x16, #11
    ldr x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_59
Candidate_59:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV RAX, [RDI+0xb]
    mov x16, x24
    add x16, x16, #11
    and x7, x16, #7
    cbz x7, L_tso_ok_1_Candidate_59
    ldr x19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_59
L_tso_ok_1_Candidate_59:
    add x7, x28, x16
    ldapr x19, [x7]
L_tso_done_1_Candidate_59:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_60
Control_60:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV RAX, [RDI+0xc]
    mov x16, x24
    add x16, x16, #12
    ldr x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_60
Candidate_60:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV RAX, [RDI+0xc]
    mov x16, x24
    add x16, x16, #12
    and x7, x16, #7
    cbz x7, L_tso_ok_1_Candidate_60
    ldr x19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_60
L_tso_ok_1_Candidate_60:
    add x7, x28, x16
    ldapr x19, [x7]
L_tso_done_1_Candidate_60:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_61
Control_61:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV RAX, [RDI+0xd]
    mov x16, x24
    add x16, x16, #13
    ldr x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_61
Candidate_61:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV RAX, [RDI+0xd]
    mov x16, x24
    add x16, x16, #13
    and x7, x16, #7
    cbz x7, L_tso_ok_1_Candidate_61
    ldr x19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_61
L_tso_ok_1_Candidate_61:
    add x7, x28, x16
    ldapr x19, [x7]
L_tso_done_1_Candidate_61:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_62
Control_62:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV RAX, [RDI+0xe]
    mov x16, x24
    add x16, x16, #14
    ldr x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_62
Candidate_62:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV RAX, [RDI+0xe]
    mov x16, x24
    add x16, x16, #14
    and x7, x16, #7
    cbz x7, L_tso_ok_1_Candidate_62
    ldr x19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_62
L_tso_ok_1_Candidate_62:
    add x7, x28, x16
    ldapr x19, [x7]
L_tso_done_1_Candidate_62:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_63
Control_63:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV RAX, [RDI+0xf]
    mov x16, x24
    add x16, x16, #15
    ldr x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_63
Candidate_63:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV RAX, [RDI+0xf]
    mov x16, x24
    add x16, x16, #15
    and x7, x16, #7
    cbz x7, L_tso_ok_1_Candidate_63
    ldr x19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_63
L_tso_ok_1_Candidate_63:
    add x7, x28, x16
    ldapr x19, [x7]
L_tso_done_1_Candidate_63:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_64
Control_64:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVSX RAX, [RDI]
    mov x16, x24
    ldrsb x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_64
Candidate_64:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVSX RAX, [RDI]
    mov x16, x24
    add x7, x28, x16
    ldaprb w19, [x7]
    sxtb x19, w19
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_65
Control_65:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVSX RAX, [RDI+0x1]
    mov x16, x24
    add x16, x16, #1
    ldrsb x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_65
Candidate_65:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVSX RAX, [RDI+0x1]
    mov x16, x24
    add x16, x16, #1
    add x7, x28, x16
    ldaprb w19, [x7]
    sxtb x19, w19
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_66
Control_66:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVSX RAX, [RDI+0x2]
    mov x16, x24
    add x16, x16, #2
    ldrsb x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_66
Candidate_66:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVSX RAX, [RDI+0x2]
    mov x16, x24
    add x16, x16, #2
    add x7, x28, x16
    ldaprb w19, [x7]
    sxtb x19, w19
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_67
Control_67:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVSX RAX, [RDI+0x3]
    mov x16, x24
    add x16, x16, #3
    ldrsb x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_67
Candidate_67:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVSX RAX, [RDI+0x3]
    mov x16, x24
    add x16, x16, #3
    add x7, x28, x16
    ldaprb w19, [x7]
    sxtb x19, w19
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_68
Control_68:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVSX RAX, [RDI+0x4]
    mov x16, x24
    add x16, x16, #4
    ldrsb x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_68
Candidate_68:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVSX RAX, [RDI+0x4]
    mov x16, x24
    add x16, x16, #4
    add x7, x28, x16
    ldaprb w19, [x7]
    sxtb x19, w19
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_69
Control_69:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVSX RAX, [RDI+0x5]
    mov x16, x24
    add x16, x16, #5
    ldrsb x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_69
Candidate_69:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVSX RAX, [RDI+0x5]
    mov x16, x24
    add x16, x16, #5
    add x7, x28, x16
    ldaprb w19, [x7]
    sxtb x19, w19
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_70
Control_70:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVSX RAX, [RDI+0x6]
    mov x16, x24
    add x16, x16, #6
    ldrsb x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_70
Candidate_70:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVSX RAX, [RDI+0x6]
    mov x16, x24
    add x16, x16, #6
    add x7, x28, x16
    ldaprb w19, [x7]
    sxtb x19, w19
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_71
Control_71:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVSX RAX, [RDI+0x7]
    mov x16, x24
    add x16, x16, #7
    ldrsb x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_71
Candidate_71:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVSX RAX, [RDI+0x7]
    mov x16, x24
    add x16, x16, #7
    add x7, x28, x16
    ldaprb w19, [x7]
    sxtb x19, w19
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_72
Control_72:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVSX RAX, [RDI+0x8]
    mov x16, x24
    add x16, x16, #8
    ldrsb x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_72
Candidate_72:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVSX RAX, [RDI+0x8]
    mov x16, x24
    add x16, x16, #8
    add x7, x28, x16
    ldaprb w19, [x7]
    sxtb x19, w19
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_73
Control_73:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVSX RAX, [RDI+0x9]
    mov x16, x24
    add x16, x16, #9
    ldrsb x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_73
Candidate_73:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVSX RAX, [RDI+0x9]
    mov x16, x24
    add x16, x16, #9
    add x7, x28, x16
    ldaprb w19, [x7]
    sxtb x19, w19
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_74
Control_74:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVSX RAX, [RDI+0xa]
    mov x16, x24
    add x16, x16, #10
    ldrsb x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_74
Candidate_74:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVSX RAX, [RDI+0xa]
    mov x16, x24
    add x16, x16, #10
    add x7, x28, x16
    ldaprb w19, [x7]
    sxtb x19, w19
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_75
Control_75:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVSX RAX, [RDI+0xb]
    mov x16, x24
    add x16, x16, #11
    ldrsb x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_75
Candidate_75:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVSX RAX, [RDI+0xb]
    mov x16, x24
    add x16, x16, #11
    add x7, x28, x16
    ldaprb w19, [x7]
    sxtb x19, w19
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_76
Control_76:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVSX RAX, [RDI+0xc]
    mov x16, x24
    add x16, x16, #12
    ldrsb x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_76
Candidate_76:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVSX RAX, [RDI+0xc]
    mov x16, x24
    add x16, x16, #12
    add x7, x28, x16
    ldaprb w19, [x7]
    sxtb x19, w19
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_77
Control_77:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVSX RAX, [RDI+0xd]
    mov x16, x24
    add x16, x16, #13
    ldrsb x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_77
Candidate_77:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVSX RAX, [RDI+0xd]
    mov x16, x24
    add x16, x16, #13
    add x7, x28, x16
    ldaprb w19, [x7]
    sxtb x19, w19
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_78
Control_78:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVSX RAX, [RDI+0xe]
    mov x16, x24
    add x16, x16, #14
    ldrsb x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_78
Candidate_78:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVSX RAX, [RDI+0xe]
    mov x16, x24
    add x16, x16, #14
    add x7, x28, x16
    ldaprb w19, [x7]
    sxtb x19, w19
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_79
Control_79:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVSX RAX, [RDI+0xf]
    mov x16, x24
    add x16, x16, #15
    ldrsb x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_79
Candidate_79:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOVSX RAX, [RDI+0xf]
    mov x16, x24
    add x16, x16, #15
    add x7, x28, x16
    ldaprb w19, [x7]
    sxtb x19, w19
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_80
Control_80:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI], EAX
    mov x16, x24
    str w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_80
Candidate_80:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI], EAX
    mov x16, x24
    and x7, x16, #3
    cbz x7, L_tso_ok_1_Candidate_80
    dmb ish
    str w19, [x28, x16]
    b L_tso_done_1_Candidate_80
L_tso_ok_1_Candidate_80:
    add x7, x28, x16
    stlr w19, [x7]
L_tso_done_1_Candidate_80:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_81
Control_81:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0x1], EAX
    mov x16, x24
    add x16, x16, #1
    str w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_81
Candidate_81:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0x1], EAX
    mov x16, x24
    add x16, x16, #1
    and x7, x16, #3
    cbz x7, L_tso_ok_1_Candidate_81
    dmb ish
    str w19, [x28, x16]
    b L_tso_done_1_Candidate_81
L_tso_ok_1_Candidate_81:
    add x7, x28, x16
    stlr w19, [x7]
L_tso_done_1_Candidate_81:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_82
Control_82:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0x2], EAX
    mov x16, x24
    add x16, x16, #2
    str w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_82
Candidate_82:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0x2], EAX
    mov x16, x24
    add x16, x16, #2
    and x7, x16, #3
    cbz x7, L_tso_ok_1_Candidate_82
    dmb ish
    str w19, [x28, x16]
    b L_tso_done_1_Candidate_82
L_tso_ok_1_Candidate_82:
    add x7, x28, x16
    stlr w19, [x7]
L_tso_done_1_Candidate_82:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_83
Control_83:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0x3], EAX
    mov x16, x24
    add x16, x16, #3
    str w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_83
Candidate_83:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0x3], EAX
    mov x16, x24
    add x16, x16, #3
    and x7, x16, #3
    cbz x7, L_tso_ok_1_Candidate_83
    dmb ish
    str w19, [x28, x16]
    b L_tso_done_1_Candidate_83
L_tso_ok_1_Candidate_83:
    add x7, x28, x16
    stlr w19, [x7]
L_tso_done_1_Candidate_83:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_84
Control_84:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0x4], EAX
    mov x16, x24
    add x16, x16, #4
    str w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_84
Candidate_84:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0x4], EAX
    mov x16, x24
    add x16, x16, #4
    and x7, x16, #3
    cbz x7, L_tso_ok_1_Candidate_84
    dmb ish
    str w19, [x28, x16]
    b L_tso_done_1_Candidate_84
L_tso_ok_1_Candidate_84:
    add x7, x28, x16
    stlr w19, [x7]
L_tso_done_1_Candidate_84:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_85
Control_85:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0x5], EAX
    mov x16, x24
    add x16, x16, #5
    str w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_85
Candidate_85:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0x5], EAX
    mov x16, x24
    add x16, x16, #5
    and x7, x16, #3
    cbz x7, L_tso_ok_1_Candidate_85
    dmb ish
    str w19, [x28, x16]
    b L_tso_done_1_Candidate_85
L_tso_ok_1_Candidate_85:
    add x7, x28, x16
    stlr w19, [x7]
L_tso_done_1_Candidate_85:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_86
Control_86:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0x6], EAX
    mov x16, x24
    add x16, x16, #6
    str w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_86
Candidate_86:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0x6], EAX
    mov x16, x24
    add x16, x16, #6
    and x7, x16, #3
    cbz x7, L_tso_ok_1_Candidate_86
    dmb ish
    str w19, [x28, x16]
    b L_tso_done_1_Candidate_86
L_tso_ok_1_Candidate_86:
    add x7, x28, x16
    stlr w19, [x7]
L_tso_done_1_Candidate_86:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_87
Control_87:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0x7], EAX
    mov x16, x24
    add x16, x16, #7
    str w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_87
Candidate_87:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0x7], EAX
    mov x16, x24
    add x16, x16, #7
    and x7, x16, #3
    cbz x7, L_tso_ok_1_Candidate_87
    dmb ish
    str w19, [x28, x16]
    b L_tso_done_1_Candidate_87
L_tso_ok_1_Candidate_87:
    add x7, x28, x16
    stlr w19, [x7]
L_tso_done_1_Candidate_87:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_88
Control_88:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0x8], EAX
    mov x16, x24
    add x16, x16, #8
    str w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_88
Candidate_88:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0x8], EAX
    mov x16, x24
    add x16, x16, #8
    and x7, x16, #3
    cbz x7, L_tso_ok_1_Candidate_88
    dmb ish
    str w19, [x28, x16]
    b L_tso_done_1_Candidate_88
L_tso_ok_1_Candidate_88:
    add x7, x28, x16
    stlr w19, [x7]
L_tso_done_1_Candidate_88:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_89
Control_89:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0x9], EAX
    mov x16, x24
    add x16, x16, #9
    str w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_89
Candidate_89:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0x9], EAX
    mov x16, x24
    add x16, x16, #9
    and x7, x16, #3
    cbz x7, L_tso_ok_1_Candidate_89
    dmb ish
    str w19, [x28, x16]
    b L_tso_done_1_Candidate_89
L_tso_ok_1_Candidate_89:
    add x7, x28, x16
    stlr w19, [x7]
L_tso_done_1_Candidate_89:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_90
Control_90:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0xa], EAX
    mov x16, x24
    add x16, x16, #10
    str w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_90
Candidate_90:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0xa], EAX
    mov x16, x24
    add x16, x16, #10
    and x7, x16, #3
    cbz x7, L_tso_ok_1_Candidate_90
    dmb ish
    str w19, [x28, x16]
    b L_tso_done_1_Candidate_90
L_tso_ok_1_Candidate_90:
    add x7, x28, x16
    stlr w19, [x7]
L_tso_done_1_Candidate_90:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_91
Control_91:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0xb], EAX
    mov x16, x24
    add x16, x16, #11
    str w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_91
Candidate_91:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0xb], EAX
    mov x16, x24
    add x16, x16, #11
    and x7, x16, #3
    cbz x7, L_tso_ok_1_Candidate_91
    dmb ish
    str w19, [x28, x16]
    b L_tso_done_1_Candidate_91
L_tso_ok_1_Candidate_91:
    add x7, x28, x16
    stlr w19, [x7]
L_tso_done_1_Candidate_91:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_92
Control_92:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0xc], EAX
    mov x16, x24
    add x16, x16, #12
    str w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_92
Candidate_92:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0xc], EAX
    mov x16, x24
    add x16, x16, #12
    and x7, x16, #3
    cbz x7, L_tso_ok_1_Candidate_92
    dmb ish
    str w19, [x28, x16]
    b L_tso_done_1_Candidate_92
L_tso_ok_1_Candidate_92:
    add x7, x28, x16
    stlr w19, [x7]
L_tso_done_1_Candidate_92:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_93
Control_93:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0xd], EAX
    mov x16, x24
    add x16, x16, #13
    str w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_93
Candidate_93:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0xd], EAX
    mov x16, x24
    add x16, x16, #13
    and x7, x16, #3
    cbz x7, L_tso_ok_1_Candidate_93
    dmb ish
    str w19, [x28, x16]
    b L_tso_done_1_Candidate_93
L_tso_ok_1_Candidate_93:
    add x7, x28, x16
    stlr w19, [x7]
L_tso_done_1_Candidate_93:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_94
Control_94:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0xe], EAX
    mov x16, x24
    add x16, x16, #14
    str w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_94
Candidate_94:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0xe], EAX
    mov x16, x24
    add x16, x16, #14
    and x7, x16, #3
    cbz x7, L_tso_ok_1_Candidate_94
    dmb ish
    str w19, [x28, x16]
    b L_tso_done_1_Candidate_94
L_tso_ok_1_Candidate_94:
    add x7, x28, x16
    stlr w19, [x7]
L_tso_done_1_Candidate_94:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_95
Control_95:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0xf], EAX
    mov x16, x24
    add x16, x16, #15
    str w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_95
Candidate_95:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0xf], EAX
    mov x16, x24
    add x16, x16, #15
    and x7, x16, #3
    cbz x7, L_tso_ok_1_Candidate_95
    dmb ish
    str w19, [x28, x16]
    b L_tso_done_1_Candidate_95
L_tso_ok_1_Candidate_95:
    add x7, x28, x16
    stlr w19, [x7]
L_tso_done_1_Candidate_95:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_96
Control_96:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI], RAX
    mov x16, x24
    str x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_96
Candidate_96:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI], RAX
    mov x16, x24
    and x7, x16, #7
    cbz x7, L_tso_ok_1_Candidate_96
    dmb ish
    str x19, [x28, x16]
    b L_tso_done_1_Candidate_96
L_tso_ok_1_Candidate_96:
    add x7, x28, x16
    stlr x19, [x7]
L_tso_done_1_Candidate_96:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_97
Control_97:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0x1], RAX
    mov x16, x24
    add x16, x16, #1
    str x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_97
Candidate_97:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0x1], RAX
    mov x16, x24
    add x16, x16, #1
    and x7, x16, #7
    cbz x7, L_tso_ok_1_Candidate_97
    dmb ish
    str x19, [x28, x16]
    b L_tso_done_1_Candidate_97
L_tso_ok_1_Candidate_97:
    add x7, x28, x16
    stlr x19, [x7]
L_tso_done_1_Candidate_97:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_98
Control_98:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0x2], RAX
    mov x16, x24
    add x16, x16, #2
    str x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_98
Candidate_98:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0x2], RAX
    mov x16, x24
    add x16, x16, #2
    and x7, x16, #7
    cbz x7, L_tso_ok_1_Candidate_98
    dmb ish
    str x19, [x28, x16]
    b L_tso_done_1_Candidate_98
L_tso_ok_1_Candidate_98:
    add x7, x28, x16
    stlr x19, [x7]
L_tso_done_1_Candidate_98:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_99
Control_99:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0x3], RAX
    mov x16, x24
    add x16, x16, #3
    str x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_99
Candidate_99:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0x3], RAX
    mov x16, x24
    add x16, x16, #3
    and x7, x16, #7
    cbz x7, L_tso_ok_1_Candidate_99
    dmb ish
    str x19, [x28, x16]
    b L_tso_done_1_Candidate_99
L_tso_ok_1_Candidate_99:
    add x7, x28, x16
    stlr x19, [x7]
L_tso_done_1_Candidate_99:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_100
Control_100:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0x4], RAX
    mov x16, x24
    add x16, x16, #4
    str x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_100
Candidate_100:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0x4], RAX
    mov x16, x24
    add x16, x16, #4
    and x7, x16, #7
    cbz x7, L_tso_ok_1_Candidate_100
    dmb ish
    str x19, [x28, x16]
    b L_tso_done_1_Candidate_100
L_tso_ok_1_Candidate_100:
    add x7, x28, x16
    stlr x19, [x7]
L_tso_done_1_Candidate_100:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_101
Control_101:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0x5], RAX
    mov x16, x24
    add x16, x16, #5
    str x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_101
Candidate_101:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0x5], RAX
    mov x16, x24
    add x16, x16, #5
    and x7, x16, #7
    cbz x7, L_tso_ok_1_Candidate_101
    dmb ish
    str x19, [x28, x16]
    b L_tso_done_1_Candidate_101
L_tso_ok_1_Candidate_101:
    add x7, x28, x16
    stlr x19, [x7]
L_tso_done_1_Candidate_101:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_102
Control_102:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0x6], RAX
    mov x16, x24
    add x16, x16, #6
    str x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_102
Candidate_102:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0x6], RAX
    mov x16, x24
    add x16, x16, #6
    and x7, x16, #7
    cbz x7, L_tso_ok_1_Candidate_102
    dmb ish
    str x19, [x28, x16]
    b L_tso_done_1_Candidate_102
L_tso_ok_1_Candidate_102:
    add x7, x28, x16
    stlr x19, [x7]
L_tso_done_1_Candidate_102:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_103
Control_103:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0x7], RAX
    mov x16, x24
    add x16, x16, #7
    str x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_103
Candidate_103:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0x7], RAX
    mov x16, x24
    add x16, x16, #7
    and x7, x16, #7
    cbz x7, L_tso_ok_1_Candidate_103
    dmb ish
    str x19, [x28, x16]
    b L_tso_done_1_Candidate_103
L_tso_ok_1_Candidate_103:
    add x7, x28, x16
    stlr x19, [x7]
L_tso_done_1_Candidate_103:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_104
Control_104:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0x8], RAX
    mov x16, x24
    add x16, x16, #8
    str x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_104
Candidate_104:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0x8], RAX
    mov x16, x24
    add x16, x16, #8
    and x7, x16, #7
    cbz x7, L_tso_ok_1_Candidate_104
    dmb ish
    str x19, [x28, x16]
    b L_tso_done_1_Candidate_104
L_tso_ok_1_Candidate_104:
    add x7, x28, x16
    stlr x19, [x7]
L_tso_done_1_Candidate_104:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_105
Control_105:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0x9], RAX
    mov x16, x24
    add x16, x16, #9
    str x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_105
Candidate_105:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0x9], RAX
    mov x16, x24
    add x16, x16, #9
    and x7, x16, #7
    cbz x7, L_tso_ok_1_Candidate_105
    dmb ish
    str x19, [x28, x16]
    b L_tso_done_1_Candidate_105
L_tso_ok_1_Candidate_105:
    add x7, x28, x16
    stlr x19, [x7]
L_tso_done_1_Candidate_105:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_106
Control_106:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0xa], RAX
    mov x16, x24
    add x16, x16, #10
    str x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_106
Candidate_106:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0xa], RAX
    mov x16, x24
    add x16, x16, #10
    and x7, x16, #7
    cbz x7, L_tso_ok_1_Candidate_106
    dmb ish
    str x19, [x28, x16]
    b L_tso_done_1_Candidate_106
L_tso_ok_1_Candidate_106:
    add x7, x28, x16
    stlr x19, [x7]
L_tso_done_1_Candidate_106:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_107
Control_107:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0xb], RAX
    mov x16, x24
    add x16, x16, #11
    str x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_107
Candidate_107:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0xb], RAX
    mov x16, x24
    add x16, x16, #11
    and x7, x16, #7
    cbz x7, L_tso_ok_1_Candidate_107
    dmb ish
    str x19, [x28, x16]
    b L_tso_done_1_Candidate_107
L_tso_ok_1_Candidate_107:
    add x7, x28, x16
    stlr x19, [x7]
L_tso_done_1_Candidate_107:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_108
Control_108:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0xc], RAX
    mov x16, x24
    add x16, x16, #12
    str x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_108
Candidate_108:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0xc], RAX
    mov x16, x24
    add x16, x16, #12
    and x7, x16, #7
    cbz x7, L_tso_ok_1_Candidate_108
    dmb ish
    str x19, [x28, x16]
    b L_tso_done_1_Candidate_108
L_tso_ok_1_Candidate_108:
    add x7, x28, x16
    stlr x19, [x7]
L_tso_done_1_Candidate_108:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_109
Control_109:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0xd], RAX
    mov x16, x24
    add x16, x16, #13
    str x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_109
Candidate_109:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0xd], RAX
    mov x16, x24
    add x16, x16, #13
    and x7, x16, #7
    cbz x7, L_tso_ok_1_Candidate_109
    dmb ish
    str x19, [x28, x16]
    b L_tso_done_1_Candidate_109
L_tso_ok_1_Candidate_109:
    add x7, x28, x16
    stlr x19, [x7]
L_tso_done_1_Candidate_109:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_110
Control_110:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0xe], RAX
    mov x16, x24
    add x16, x16, #14
    str x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_110
Candidate_110:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0xe], RAX
    mov x16, x24
    add x16, x16, #14
    and x7, x16, #7
    cbz x7, L_tso_ok_1_Candidate_110
    dmb ish
    str x19, [x28, x16]
    b L_tso_done_1_Candidate_110
L_tso_ok_1_Candidate_110:
    add x7, x28, x16
    stlr x19, [x7]
L_tso_done_1_Candidate_110:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_111
Control_111:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0xf], RAX
    mov x16, x24
    add x16, x16, #15
    str x19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_111
Candidate_111:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV [RDI+0xf], RAX
    mov x16, x24
    add x16, x16, #15
    and x7, x16, #7
    cbz x7, L_tso_ok_1_Candidate_111
    dmb ish
    str x19, [x28, x16]
    b L_tso_done_1_Candidate_111
L_tso_ok_1_Candidate_111:
    add x7, x28, x16
    stlr x19, [x7]
L_tso_done_1_Candidate_111:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Control_112
Control_112:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV EAX, [RSP+Reg(0)+0x8]
    mov x16, x26
    add x16, x16, #8
    ldr w19, [x28, x16]
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.global Candidate_112
Candidate_112:
stp x19,x20,[sp,#-16]!
stp x21,x22,[sp,#-16]!
stp x23,x24,[sp,#-16]!
stp x25,x26,[sp,#-16]!
stp x27,x28,[sp,#-16]!
stp x29,x30,[sp,#-16]!
str x1,[sp,#-16]!
mov x28,x0
mov x8,x2
mov x9,x2
mov x10,x2
mov x11,x2
mov x12,x2
mov x13,x2
mov x14,x2
mov x15,x2
mov x19,x2
mov x20,x2
mov x21,x2
mov x22,x2
mov x23,x2
mov x24,x2
mov x25,x2
mov x26,x2
mov x27,x2
mov x24,#0
mov x26,#0
lsl x3,x2,#28
msr nzcv,x3
    // 0x1000: MOV EAX, [RSP+Reg(0)+0x8]
    mov x16, x26
    add x16, x16, #8
    and x7, x16, #3
    cbz x7, L_tso_ok_1_Candidate_112
    ldr w19, [x28, x16]
    dmb ishld
    b L_tso_done_1_Candidate_112
L_tso_ok_1_Candidate_112:
    add x7, x28, x16
    ldapr w19, [x7]
L_tso_done_1_Candidate_112:
ldr x0,[sp],#16
str x8,[x0,#0]
str x9,[x0,#8]
str x10,[x0,#16]
str x11,[x0,#24]
str x12,[x0,#32]
str x13,[x0,#40]
str x14,[x0,#48]
str x15,[x0,#56]
str x19,[x0,#64]
str x20,[x0,#72]
str x21,[x0,#80]
str x22,[x0,#88]
str x23,[x0,#96]
str x24,[x0,#104]
str x25,[x0,#112]
str x26,[x0,#120]
str x27,[x0,#128]
mrs x1,nzcv
str x1,[x0,#136]
ldp x29,x30,[sp],#16
ldp x27,x28,[sp],#16
ldp x25,x26,[sp],#16
ldp x23,x24,[sp],#16
ldp x21,x22,[sp],#16
ldp x19,x20,[sp],#16
ret

.section .note.GNU-stack,"",%progbits