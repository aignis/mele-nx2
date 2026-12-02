// Chunk 0 (1 functions)
.section __TEXT,__recomp_guest,regular,pure_instructions
.p2align 2

.globl _fn_0x7b330
_fn_0x7b330:
    str x30, [sp, #-16]!

L_fn_0x7b330_loc_0x7b330:
    // 0x7b330: PUSH RBP
    sub x26, x26, #8
    str x25, [x28, x26]
    // 0x7b331: MOV RBP, RSP
    mov x25, x26
    // 0x7b334: PUSH R15
    sub x26, x26, #8
    str x15, [x28, x26]
    // 0x7b336: PUSH R14
    sub x26, x26, #8
    str x14, [x28, x26]
    // 0x7b338: PUSH R13
    sub x26, x26, #8
    str x13, [x28, x26]
    // 0x7b33a: PUSH R12
    sub x26, x26, #8
    str x12, [x28, x26]
    // 0x7b33c: PUSH RBX
    sub x26, x26, #8
    str x20, [x28, x26]
    // 0x7b33d: SUB RSP, 0x6b8
    subs x26, x26, #1720
    // 0x7b344: MOV R13, [RBP+0x20]
    mov x16, x25
    add x16, x16, #32
    ldr x13, [x28, x16]
    // 0x7b348: MOV R14, RSI
    mov x14, x23
    // 0x7b34b: MOV RBX, RDI
    mov x20, x24
    // 0x7b34e: LEA RDI, [RIP+0x1c89c56]
    movz x16, #0x4fab, lsl #0
    movk x16, #0x1d0, lsl #16
    mov x24, x16
    // 0x7b355: XOR ESI, ESI
    eor w23, w23, w23
    tst w23, w23
    // 0x7b357: MOV [RBP+0xfffffde8], R9
    mov x16, x25
    sub x16, x16, #536
    str x9, [x28, x16]
    // 0x7b35e: MOV R15L, R8L
    mov w15, w8
    // 0x7b361: MOV R12, RCX
    mov x12, x21
    // 0x7b364: MOV [RBP+0xfffffde0], RDX
    mov x16, x25
    sub x16, x16, #544
    str x22, [x28, x16]
    // 0x7b36b: CALL .-96992
    sub x26, x26, #8
    movz x16, #0xb370, lsl #0
    movk x16, #0x7, lsl #16
    str x16, [x28, x26]
    bl _fn_0x63890
    // 0x7b370: CMP R15L, 0x80
    cmp w15, #128
    // 0x7b377: MOV [R13], 0x0
    mov w17, #0x0
    mov x16, x13
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_1
    dmb ish
    str w17, [x28, x16]
    b L_tso_done_1
L_tso_ok_1:
    add x7, x28, x16
    stlr w17, [x7]
L_tso_done_1:
    // 0x7b37f: JG .+8
    b.gt L_fn_0x7b330_loc_0x7b389

L_fn_0x7b330_loc_0x7b381:
    // 0x7b381: MOVSXD RBX, R15L
    sxtw x20, w15
    // 0x7b384: JMP .+24452
    b L_fn_0x7b330_loc_0x8130d

L_fn_0x7b330_loc_0x7b389:
    // 0x7b389: MOV ECX, [RBX+0x4]
    mov x16, x20
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_2
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_2
L_tso_ok_2:
    add x7, x28, x16
    ldapr w21, [x7]
L_tso_done_2:
    // 0x7b38c: MOV RSI, [RBX+0x10]
    mov x16, x20
    add x16, x16, #16
    add x7, x16, #7
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_3
    ldr x23, [x28, x16]
    dmb ishld
    b L_tso_done_3
L_tso_ok_3:
    add x7, x28, x16
    ldapr x23, [x7]
L_tso_done_3:
    // 0x7b390: XOR R13L, R13L
    eor w13, w13, w13
    tst w13, w13
    // 0x7b393: MOV [RBP+0xfffffb80], RAX
    mov x16, x25
    sub x16, x16, #1152
    str x19, [x28, x16]
    // 0x7b39a: MOV EDX, 0x40000000
    movz w22, #0x0
    movk w22, #0x4000, lsl #16
    // 0x7b39f: MOV [RBP+0xffffff70], R12
    mov x16, x25
    sub x16, x16, #144
    str x12, [x28, x16]
    // 0x7b3a6: MOV [RBP+0xfffffeb8], RBX
    mov x16, x25
    sub x16, x16, #328
    str x20, [x28, x16]
    // 0x7b3ad: MOV R12, [R14]
    mov x16, x14
    add x7, x16, #7
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_4
    ldr x12, [x28, x16]
    dmb ishld
    b L_tso_done_4
L_tso_ok_4:
    add x7, x28, x16
    ldapr x12, [x7]
L_tso_done_4:
    // 0x7b3b0: MOV EBX, R15L
    mov w20, w15
    // 0x7b3b3: LEA RDI, [R14+0x68]
    mov x16, x14
    add x16, x16, #104
    mov x24, x16
    // 0x7b3b7: CMP ECX, 0x7
    cmp w21, #7
    // 0x7b3ba: MOV [RBP-0x74], ECX
    mov x16, x25
    sub x16, x16, #116
    str w21, [x28, x16]
    // 0x7b3bd: MOV [RBP+0xfffffe08], RSI
    mov x16, x25
    sub x16, x16, #504
    str x23, [x28, x16]
    // 0x7b3c4: SETG R13B
    cset w16, gt
    bfi x13, x16, #0, #8
    // 0x7b3c8: XOR EAX, EAX
    eor w19, w19, w19
    tst w19, w19
    // 0x7b3ca: CMP ECX, 0x5
    cmp w21, #5
    // 0x7b3cd: SETG AL
    cset w16, gt
    bfi x19, x16, #0, #8
    // 0x7b3d0: INC R13L
    cset w2, cs
    adds w13, w13, #1
    rmif x2, #63, #2
    // 0x7b3d3: MOV [RBP-0x38], RAX
    mov x16, x25
    sub x16, x16, #56
    str x19, [x28, x16]
    // 0x7b3d7: MOV EAX, [RSI+0x14]
    mov x16, x23
    add x16, x16, #20
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_5
    ldr w19, [x28, x16]
    dmb ishld
    b L_tso_done_5
L_tso_ok_5:
    add x7, x28, x16
    ldapr w19, [x7]
L_tso_done_5:
    // 0x7b3da: LEA ECX, [RAX-0x1]
    mov x16, x19
    sub x16, x16, #1
    mov w21, w16
    // 0x7b3dd: CMP ECX, 0x3fffffff
    movz w16, #0xffff
    movk w16, #0x3fff, lsl #16
    cmp w21, w16
    // 0x7b3e3: CMOVBE EDX, EAX
    csel w22, w19, w22, ls
    // 0x7b3e6: SHR EBX, 0x1
    mov w4, w20
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w20, w0
    // 0x7b3e8: MOV [RBP+0xfffffd64], EDX
    mov x16, x25
    sub x16, x16, #668
    str w22, [x28, x16]
    // 0x7b3ee: MOV RDX, [R14+0x140]
    mov x16, x14
    add x16, x16, #320
    add x7, x16, #7
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_6
    ldr x22, [x28, x16]
    dmb ishld
    b L_tso_done_6
L_tso_ok_6:
    add x7, x28, x16
    ldapr x22, [x7]
L_tso_done_6:
    // 0x7b3f5: ADD RBX, 0x8
    adds x20, x20, #8
    // 0x7b3f9: MOV [RBP+0xfffffdb0], 0x0
    mov x17, #0
    mov x16, x25
    sub x16, x16, #592
    str x17, [x28, x16]
    // 0x7b404: MOV RCX, RBX
    mov x21, x20
    // 0x7b407: SHL RCX, 0x4
    lsl x0, x21, #4
    ubfx x2, x21, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x21, x0
    // 0x7b40b: LEA RSI, [RCX+0x10080]
    mov x16, x21
    movz x7, #0x80, lsl #0
    movk x7, #0x1, lsl #16
    add x16, x16, x7
    mov x23, x16
    // 0x7b412: MOV [RBP-0x48], RCX
    mov x16, x25
    sub x16, x16, #72
    str x21, [x28, x16]
    // 0x7b416: MOV [RBP+0xfffffdd0], RDX
    mov x16, x25
    sub x16, x16, #560
    str x22, [x28, x16]
    // 0x7b41d: MOV RDX, R12
    mov x22, x12
    // 0x7b420: CALL .-80597
    sub x26, x26, #8
    movz x16, #0xb425, lsl #0
    movk x16, #0x7, lsl #16
    str x16, [x28, x26]
    bl _fn_0x67950
    // 0x7b425: MOV RAX, [R14+0x68]
    mov x16, x14
    add x16, x16, #104
    add x7, x16, #7
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_7
    ldr x19, [x28, x16]
    dmb ishld
    b L_tso_done_7
L_tso_ok_7:
    add x7, x28, x16
    ldapr x19, [x7]
L_tso_done_7:
    // 0x7b429: LEA RDI, [R14+0x38]
    mov x16, x14
    add x16, x16, #56
    mov x24, x16
    // 0x7b42d: MOV RDX, R12
    mov x22, x12
    // 0x7b430: MOV [RBP+0xfffffda0], RAX
    mov x16, x25
    sub x16, x16, #608
    str x19, [x28, x16]
    // 0x7b437: MOV [RBP+0xfffffe68], RAX
    mov x16, x25
    sub x16, x16, #408
    str x19, [x28, x16]
    // 0x7b43e: MOV EAX, R15L
    mov w19, w15
    // 0x7b441: MOV [RBP+0xfffffda8], RBX
    mov x16, x25
    sub x16, x16, #600
    str x20, [x28, x16]
    // 0x7b448: SHR EAX, 0x4
    mov w4, w19
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w19, w0
    // 0x7b44b: LEA EAX, [R15+RAX+0x100]
    mov x16, x15
    add x16, x16, x19
    add x16, x16, #256
    mov w19, w16
    // 0x7b453: MOVSXD RSI, EAX
    sxtw x23, w19
    // 0x7b456: CALL .-80651
    sub x26, x26, #8
    movz x16, #0xb45b, lsl #0
    movk x16, #0x7, lsl #16
    str x16, [x28, x26]
    bl _fn_0x67950
    // 0x7b45b: XOR EAX, EAX
    eor w19, w19, w19
    tst w19, w19
    // 0x7b45d: CMP [RBP+0x18], 0x0
    mov x16, x25
    add x16, x16, #24
    ldr x17, [x28, x16]
    cmp x17, #0
    // 0x7b462: LEA RDI, [R14+0xf8]
    mov x16, x14
    add x16, x16, #248
    mov x24, x16
    // 0x7b469: MOV ESI, 0x1a818
    movz w23, #0xa818
    movk w23, #0x1, lsl #16
    // 0x7b46e: MOV RDX, R12
    mov x22, x12
    // 0x7b471: SETE AL
    cset w16, eq
    bfi x19, x16, #0, #8
    // 0x7b474: MOV [RBP+0xfffffe38], RAX
    mov x16, x25
    sub x16, x16, #456
    str x19, [x28, x16]
    // 0x7b47b: CALL .-80688
    sub x26, x26, #8
    movz x16, #0xb480, lsl #0
    movk x16, #0x7, lsl #16
    str x16, [x28, x26]
    bl _fn_0x67950
    // 0x7b480: MOV RAX, [R14+0xf8]
    mov x16, x14
    add x16, x16, #248
    add x7, x16, #7
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_8
    ldr x19, [x28, x16]
    dmb ishld
    b L_tso_done_8
L_tso_ok_8:
    add x7, x28, x16
    ldapr x19, [x7]
L_tso_done_8:
    // 0x7b487: LEA ECX, [R15+0x1]
    mov x16, x15
    add x16, x16, #1
    mov w21, w16
    // 0x7b48b: LEA RDI, [R14+0xc8]
    mov x16, x14
    add x16, x16, #200
    mov x24, x16
    // 0x7b492: MOV RDX, R12
    mov x22, x12
    // 0x7b495: MOV [RBP-0x58], R13
    mov x16, x25
    sub x16, x16, #88
    str x13, [x28, x16]
    // 0x7b499: MOVSXD RBX, ECX
    sxtw x20, w21
    // 0x7b49c: MOV [RBP-0x30], RAX
    mov x16, x25
    sub x16, x16, #48
    str x19, [x28, x16]
    // 0x7b4a0: MOV EAX, R13L
    mov w19, w13
    // 0x7b4a3: SHL EAX, 0x4
    mov w4, w19
    lsl x0, x4, #4
    ubfx x2, x0, #32, #1
    eor x3, x0, x0, lsr #1
    ubfx x3, x3, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w19, w0
    // 0x7b4a6: LEA ESI, [RAX+2*RAX]
    mov x16, x19
    add x16, x16, x19, lsl #1
    mov w23, w16
    // 0x7b4a9: IMUL RSI, RBX
    mul x0, x23, x20
    smulh x2, x23, x20
    cmp x2, x0, asr #63
    cset w2, ne
    mov x23, x0
    orr w2, w2, w2, lsl #1
    rmif x2, #0, #3
    // 0x7b4ad: CALL .-80738
    sub x26, x26, #8
    movz x16, #0xb4b2, lsl #0
    movk x16, #0x7, lsl #16
    str x16, [x28, x26]
    bl _fn_0x67950
    // 0x7b4b2: MOV RAX, [RBP+0xfffffe08]
    mov x16, x25
    sub x16, x16, #504
    ldr x19, [x28, x16]
    // 0x7b4b9: MOV RSI, [R14+0xc8]
    mov x16, x14
    add x16, x16, #200
    add x7, x16, #7
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_9
    ldr x23, [x28, x16]
    dmb ishld
    b L_tso_done_9
L_tso_ok_9:
    add x7, x28, x16
    ldapr x23, [x7]
L_tso_done_9:
    // 0x7b4c0: MOV EDX, 0x4
    mov w22, #0x4
    // 0x7b4c5: MOV RCX, R15
    mov x21, x15
    // 0x7b4c8: MOV R13, R14
    mov x13, x14
    // 0x7b4cb: MOV [RBP+0xfffffd40], R12
    mov x16, x25
    sub x16, x16, #704
    str x12, [x28, x16]
    // 0x7b4d2: MOV [RBP+0xfffffea8], RCX
    mov x16, x25
    sub x16, x16, #344
    str x21, [x28, x16]
    // 0x7b4d9: MOV EAX, [RAX+0x4]
    mov x16, x19
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_10
    ldr w19, [x28, x16]
    dmb ishld
    b L_tso_done_10
L_tso_ok_10:
    add x7, x28, x16
    ldapr w19, [x7]
L_tso_done_10:
    // 0x7b4dc: MOV [RBP+0xfffffdf0], 0x4e800000
    movz w17, #0x0
    movk w17, #0x4e80, lsl #16
    mov x16, x25
    sub x16, x16, #528
    str w17, [x28, x16]
    // 0x7b4e6: MOV [RBP+0xfffffe80], 0x0
    mov w17, #0x0
    mov x16, x25
    sub x16, x16, #384
    str w17, [x28, x16]
    // 0x7b4f0: MOV R15, RSI
    mov x15, x23
    // 0x7b4f3: MOV RDI, [R14+0xd0]
    mov x16, x14
    add x16, x16, #208
    add x7, x16, #7
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_11
    ldr x24, [x28, x16]
    dmb ishld
    b L_tso_done_11
L_tso_ok_11:
    add x7, x28, x16
    ldapr x24, [x7]
L_tso_done_11:
    // 0x7b4fa: CMP EAX, 0x3
    cmp w19, #3
    // 0x7b4fd: CMOVG EDX, EAX
    csel w22, w19, w22, gt
    // 0x7b500: MOV RAX, [RBP-0x38]
    mov x16, x25
    sub x16, x16, #56
    ldr x19, [x28, x16]
    // 0x7b504: ADD RDI, RSI
    adds x24, x24, x23
    // 0x7b507: CMP [RBP-0x74], 0x7
    mov x16, x25
    sub x16, x16, #116
    ldr w17, [x28, x16]
    cmp w17, #7
    // 0x7b50b: MOV [RBP+0xfffffee8], RDX
    mov x16, x25
    sub x16, x16, #280
    str x22, [x28, x16]
    // 0x7b512: MOV EDX, 0x8
    mov w22, #0x8
    // 0x7b517: MOV [RBP+0xfffffd88], RDI
    mov x16, x25
    sub x16, x16, #632
    str x24, [x28, x16]
    // 0x7b51e: LEA EAX, [RAX+RAX+0x1]
    mov x16, x19
    add x16, x16, x19
    add x16, x16, #1
    mov w19, w16
    // 0x7b522: CMOVLE EDX, EAX
    csel w22, w19, w22, le
    // 0x7b525: MOVSXD RAX, ECX
    sxtw x19, w21
    // 0x7b528: MOV [RBP+0xfffffe40], EDX
    mov x16, x25
    sub x16, x16, #448
    str w22, [x28, x16]
    // 0x7b52e: MOV [RBP+0xfffffe60], RAX
    mov x16, x25
    sub x16, x16, #416
    str x19, [x28, x16]
    // 0x7b535: JLE .+31
    b.le L_fn_0x7b330_loc_0x7b556

L_fn_0x7b330_loc_0x7b537:
    // 0x7b537: SHL RBX, 0x2
    lsl x0, x20, #2
    ubfx x2, x20, #62, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x20, x0
    // 0x7b53b: LEA RDI, [R13+0x128]
    mov x16, x13
    add x16, x16, #296
    mov x24, x16
    // 0x7b542: MOV RDX, R12
    mov x22, x12
    // 0x7b545: MOV RSI, RBX
    mov x23, x20
    // 0x7b548: CALL .-80893
    sub x26, x26, #8
    movz x16, #0xb54d, lsl #0
    movk x16, #0x7, lsl #16
    str x16, [x28, x26]
    bl _fn_0x67950
    // 0x7b54d: MOV RAX, [R13+0x128]
    mov x16, x13
    add x16, x16, #296
    add x7, x16, #7
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_12
    ldr x19, [x28, x16]
    dmb ishld
    b L_tso_done_12
L_tso_ok_12:
    add x7, x28, x16
    ldapr x19, [x7]
L_tso_done_12:
    // 0x7b554: JMP .+6
    b L_fn_0x7b330_loc_0x7b55c

L_fn_0x7b330_loc_0x7b556:
    // 0x7b556: SHL RBX, 0x2
    lsl x0, x20, #2
    ubfx x2, x20, #62, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x20, x0
    // 0x7b55a: XOR EAX, EAX
    eor w19, w19, w19
    tst w19, w19
    cfinv

L_fn_0x7b330_loc_0x7b55c:
    // 0x7b55c: MOV [RBP+0xfffffef0], RAX
    mov x16, x25
    sub x16, x16, #272
    str x19, [x28, x16]
    // 0x7b563: MOV RAX, [RBP+0xfffffe38]
    mov x16, x25
    sub x16, x16, #456
    ldr x19, [x28, x16]
    // 0x7b56a: MOV RDX, [RBP+0xffffff70]
    mov x16, x25
    sub x16, x16, #144
    ldr x22, [x28, x16]
    // 0x7b571: MOV RCX, [RBP+0xfffffe60]
    mov x16, x25
    sub x16, x16, #416
    ldr x21, [x28, x16]
    // 0x7b578: MOV R10, [RBP+0xfffffeb8]
    mov x16, x25
    sub x16, x16, #328
    ldr x10, [x28, x16]
    // 0x7b57f: MOV R14, R15
    mov x14, x15
    // 0x7b582: MOV [RBP+0xfffffb78], RBX
    mov x16, x25
    sub x16, x16, #1160
    str x20, [x28, x16]
    // 0x7b589: SHL EAX, 0x3
    mov w4, w19
    lsl x0, x4, #3
    ubfx x2, x0, #32, #1
    eor x3, x0, x0, lsr #1
    ubfx x3, x3, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w19, w0
    // 0x7b58c: MOV [RBP+0xfffffe38], RAX
    mov x16, x25
    sub x16, x16, #456
    str x19, [x28, x16]
    // 0x7b593: LEA RAX, [RDX+RCX-0x8]
    mov x16, x22
    add x16, x16, x21
    sub x16, x16, #8
    mov x19, x16
    // 0x7b598: MOV ECX, [R10+0x4]
    mov x16, x10
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_13
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_13
L_tso_ok_13:
    add x7, x28, x16
    ldapr w21, [x7]
L_tso_done_13:
    // 0x7b59c: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x7b5a0: MOV [RBP+0xfffffed8], RAX
    mov x16, x25
    sub x16, x16, #296
    str x19, [x28, x16]
    // 0x7b5a7: CMP ECX, 0x8
    cmp w21, #8
    // 0x7b5aa: JL .+2
    b.lt L_fn_0x7b330_loc_0x7b5ae

L_fn_0x7b330_loc_0x7b5ac:
    // 0x7b5ac: MOV CL, 0x8
    mov w16, #0x8
    bfi x21, x16, #0, #8

L_fn_0x7b330_loc_0x7b5ae:
    // 0x7b5ae: MOV ESI, 0x1
    mov w23, #0x1
    // 0x7b5b3: XOR EDI, EDI
    eor w24, w24, w24
    tst w24, w24
    // 0x7b5b5: XOR EAX, EAX
    eor w19, w19, w19
    tst w19, w19
    // 0x7b5b7: MOV RBX, [RBP-0x48]
    mov x16, x25
    sub x16, x16, #72
    ldr x20, [x28, x16]
    // 0x7b5bb: LEA R15, [R13+0x110]
    mov x16, x13
    add x16, x16, #272
    mov x15, x16
    // 0x7b5c2: MOV R9, [RBP+0xfffffea8]
    mov x16, x25
    sub x16, x16, #344
    ldr x9, [x28, x16]
    // 0x7b5c9: LEA R12, [RDX+0xd40c]
    mov x16, x22
    movz x7, #0xd40c
    add x16, x16, x7
    mov x12, x16
    // 0x7b5d0: MOV [RBP+0xfffffd90], R13
    mov x16, x25
    sub x16, x16, #624
    str x13, [x28, x16]
    // 0x7b5d7: MOV [RBP+0xffffff58], R14
    mov x16, x25
    sub x16, x16, #168
    str x14, [x28, x16]
    // 0x7b5de: SHL ESI, CL
    and w1, w21, #31
    mov w4, w23
    lsl x0, x4, x1
    cbz w1, L_shift_0x7b5de_13
    ubfx x2, x0, #32, #1
    eor x3, x0, x0, lsr #1
    ubfx x3, x3, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
L_shift_0x7b5de_13:
    mov w23, w0
    // 0x7b5e0: MOV [RBP+0xfffffb70], R15
    mov x16, x25
    sub x16, x16, #1168
    str x15, [x28, x16]
    // 0x7b5e7: MOV R15, [RBP+0xfffffed8]
    mov x16, x25
    sub x16, x16, #296
    ldr x15, [x28, x16]
    // 0x7b5ee: MOV [RBP+0xfffffd48], R12
    mov x16, x25
    sub x16, x16, #696
    str x12, [x28, x16]
    // 0x7b5f5: MOV R12, [RBP+0xffffff70]
    mov x16, x25
    sub x16, x16, #144
    ldr x12, [x28, x16]
    // 0x7b5fc: CMP ESI, 0x3
    cmp w23, #3
    // 0x7b5ff: LEA ECX, [RSI-0x3]
    mov x16, x23
    sub x16, x16, #3
    mov w21, w16
    // 0x7b602: MOV [RBP+0xfffffba8], RSI
    mov x16, x25
    sub x16, x16, #1112
    str x23, [x28, x16]
    // 0x7b609: CMOVLE ECX, EDI
    csel w21, w24, w21, le
    // 0x7b60c: SETG AL
    cset w16, gt
    bfi x19, x16, #0, #8
    // 0x7b60f: MOV [RBP+0xfffffd50], ECX
    mov x16, x25
    sub x16, x16, #688
    str w21, [x28, x16]
    // 0x7b615: MOV RCX, [RBP+0xfffffee8]
    mov x16, x25
    sub x16, x16, #280
    ldr x21, [x28, x16]
    // 0x7b61c: LEA EAX, [RAX+2*RAX]
    mov x16, x19
    add x16, x16, x19, lsl #1
    mov w19, w16
    // 0x7b61f: MOV [RBP+0xfffffd54], EAX
    mov x16, x25
    sub x16, x16, #684
    str w19, [x28, x16]
    // 0x7b625: LEA ECX, [RCX+0x1]
    mov x16, x21
    add x16, x16, #1
    mov w21, w16
    // 0x7b628: SUB ESI, ECX
    subs w23, w23, w21
    // 0x7b62a: CMOVLE ESI, EDI
    csel w23, w24, w23, le
    // 0x7b62d: CMOVLE ECX, EDI
    csel w21, w24, w21, le
    // 0x7b630: MOV RDI, [RBP+0xfffffe68]
    mov x16, x25
    sub x16, x16, #408
    ldr x24, [x28, x16]
    // 0x7b637: MOV [RBP+0xfffffd5c], ESI
    mov x16, x25
    sub x16, x16, #676
    str w23, [x28, x16]
    // 0x7b63d: MOV RSI, [RBP-0x58]
    mov x16, x25
    sub x16, x16, #88
    ldr x23, [x28, x16]
    // 0x7b641: MOV [RBP+0xfffffd58], ECX
    mov x16, x25
    sub x16, x16, #680
    str w21, [x28, x16]
    // 0x7b647: LEA RCX, [RDI+RBX]
    mov x16, x24
    add x16, x16, x20
    mov x21, x16
    // 0x7b64b: MOV [RBP+0xfffffec8], RCX
    mov x16, x25
    sub x16, x16, #312
    str x21, [x28, x16]
    // 0x7b652: MOV ECX, ESI
    mov w21, w23
    // 0x7b654: MOV R8L, ESI
    mov w8, w23
    // 0x7b657: LEA R11L, [RSI+0x1]
    mov x16, x23
    add x16, x16, #1
    mov w11, w16
    // 0x7b65b: IMUL ECX, [RBP+0xfffffe38]
    mov x16, x25
    sub x16, x16, #456
    ldr w1, [x28, x16]
    smull x0, w21, w1
    cmp x0, w0, sxtw
    cset w2, ne
    mov w21, w0
    orr w2, w2, w2, lsl #1
    rmif x2, #0, #3
    // 0x7b662: IMUL R8L, R9L
    smull x0, w8, w9
    cmp x0, w0, sxtw
    cset w2, ne
    mov w8, w0
    orr w2, w2, w2, lsl #1
    rmif x2, #0, #3
    // 0x7b666: MOV [RBP+0xfffffe68], R11L
    mov x16, x25
    sub x16, x16, #408
    str w11, [x28, x16]
    // 0x7b66d: MOV [RBP+0xfffffe8c], R8L
    mov x16, x25
    sub x16, x16, #372
    str w8, [x28, x16]
    // 0x7b674: LEA RAX, [RCX+2*RCX]
    mov x16, x21
    add x16, x16, x21, lsl #1
    mov x19, x16
    // 0x7b678: LEA RCX, [RDI+RBX+0x10]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #16
    mov x21, x16
    // 0x7b67d: LEA EDI, [R9-0x15]
    mov x16, x9
    sub x16, x16, #21
    mov w24, w16
    // 0x7b681: XOR EBX, EBX
    eor w20, w20, w20
    tst w20, w20
    // 0x7b683: MOV [RBP+0xfffffdf4], EDI
    mov x16, x25
    sub x16, x16, #524
    str w24, [x28, x16]
    // 0x7b689: LEA RDI, [R10+0x60]
    mov x16, x10
    add x16, x16, #96
    mov x24, x16
    // 0x7b68d: SHL RAX, 0x4
    lsl x0, x19, #4
    ubfx x2, x19, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x19, x0
    // 0x7b691: MOV [RBP+0xfffffb48], RCX
    mov x16, x25
    sub x16, x16, #1208
    str x21, [x28, x16]
    // 0x7b698: MOV [RBP+0xfffffd98], RDI
    mov x16, x25
    sub x16, x16, #616
    str x24, [x28, x16]
    // 0x7b69f: LEA RDI, [R12+Reg(0)+0x3]
    mov x16, x12
    add x16, x16, #3
    mov x24, x16
    // 0x7b6a4: LEA RCX, [R14+RAX]
    mov x16, x14
    add x16, x16, x19
    mov x21, x16
    // 0x7b6a8: LEA RAX, [R14+RAX+0x4]
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #4
    mov x19, x16
    // 0x7b6ad: MOV [RBP+0xfffffb90], RDI
    mov x16, x25
    sub x16, x16, #1136
    str x24, [x28, x16]
    // 0x7b6b4: LEA RDI, [RDX+0x404]
    mov x16, x22
    add x16, x16, #1028
    mov x24, x16
    // 0x7b6bb: MOV [RBP+0xfffff9d0], RDI
    mov x16, x25
    sub x16, x16, #1584
    str x24, [x28, x16]
    // 0x7b6c2: LEA RDI, [RDX+0xc04]
    mov x16, x22
    add x16, x16, #3076
    mov x24, x16
    // 0x7b6c9: MOV [RBP+0xfffffb60], RCX
    mov x16, x25
    sub x16, x16, #1184
    str x21, [x28, x16]
    // 0x7b6d0: LEA ECX, [R9-0x10]
    mov x16, x9
    sub x16, x16, #16
    mov w21, w16
    // 0x7b6d4: MOV [RBP+0xfffffb68], RAX
    mov x16, x25
    sub x16, x16, #1176
    str x19, [x28, x16]
    // 0x7b6db: LEA EAX, [RSI-0x1]
    mov x16, x23
    sub x16, x16, #1
    mov w19, w16
    // 0x7b6de: MOV [RBP+0xfffff9e0], RDI
    mov x16, x25
    sub x16, x16, #1568
    str x24, [x28, x16]
    // 0x7b6e5: LEA RDI, [RDX+0x1404]
    mov x16, x22
    movz x7, #0x1404
    add x16, x16, x7
    mov x24, x16
    // 0x7b6ec: MOV [RBP+0xfffffe90], RAX
    mov x16, x25
    sub x16, x16, #368
    str x19, [x28, x16]
    // 0x7b6f3: LEA RAX, [R15-0x8]
    mov x16, x15
    sub x16, x16, #8
    mov x19, x16
    // 0x7b6f7: LEA R15, [RDX+0x4]
    mov x16, x22
    add x16, x16, #4
    mov x15, x16
    // 0x7b6fb: MOV [RBP+0xfffff9f0], RDI
    mov x16, x25
    sub x16, x16, #1552
    str x24, [x28, x16]
    // 0x7b702: LEA RDI, [RDX+0x1c04]
    mov x16, x22
    movz x7, #0x1c04
    add x16, x16, x7
    mov x24, x16
    // 0x7b709: MOV [RBP+0xfffffeb0], RAX
    mov x16, x25
    sub x16, x16, #336
    str x19, [x28, x16]
    // 0x7b710: MOV EAX, ESI
    mov w19, w23
    // 0x7b712: MOV [RBP+0xfffff9c8], R15
    mov x16, x25
    sub x16, x16, #1592
    str x15, [x28, x16]
    // 0x7b719: LEA R15, [RDX+0x804]
    mov x16, x22
    add x16, x16, #2052
    mov x15, x16
    // 0x7b720: MOV [RBP+0xfffffa00], RDI
    mov x16, x25
    sub x16, x16, #1536
    str x24, [x28, x16]
    // 0x7b727: LEA RDI, [RDX+0x2404]
    mov x16, x22
    movz x7, #0x2404
    add x16, x16, x7
    mov x24, x16
    // 0x7b72e: LEA RSI, [R14+0x4]
    mov x16, x14
    add x16, x16, #4
    mov x23, x16
    // 0x7b732: MOV [RBP-0x38], RAX
    mov x16, x25
    sub x16, x16, #56
    str x19, [x28, x16]
    // 0x7b736: MOV EAX, 0x8
    mov w19, #0x8
    // 0x7b73b: MOV [RBP+0xfffff9d8], R15
    mov x16, x25
    sub x16, x16, #1576
    str x15, [x28, x16]
    // 0x7b742: LEA R15, [RDX+0x1004]
    mov x16, x22
    movz x7, #0x1004
    add x16, x16, x7
    mov x15, x16
    // 0x7b749: MOV [RBP+0xfffffa10], RDI
    mov x16, x25
    sub x16, x16, #1520
    str x24, [x28, x16]
    // 0x7b750: LEA RDI, [RDX+0x2c04]
    mov x16, x22
    movz x7, #0x2c04
    add x16, x16, x7
    mov x24, x16
    // 0x7b757: MOV [RBP+0xfffffb58], RSI
    mov x16, x25
    sub x16, x16, #1192
    str x23, [x28, x16]
    // 0x7b75e: MOV [RBP+0xfffffe10], RAX
    mov x16, x25
    sub x16, x16, #496
    str x19, [x28, x16]
    // 0x7b765: MOV EAX, 0x7fffffff
    movz w19, #0xffff
    movk w19, #0x7fff, lsl #16
    // 0x7b76a: MOV [RBP+0xfffff9e8], R15
    mov x16, x25
    sub x16, x16, #1560
    str x15, [x28, x16]
    // 0x7b771: LEA R15, [RDX+0x1804]
    mov x16, x22
    movz x7, #0x1804
    add x16, x16, x7
    mov x15, x16
    // 0x7b778: MOV [RBP+0xfffffa20], RDI
    mov x16, x25
    sub x16, x16, #1504
    str x24, [x28, x16]
    // 0x7b77f: LEA RDI, [RDX+0x3404]
    mov x16, x22
    movz x7, #0x3404
    add x16, x16, x7
    mov x24, x16
    // 0x7b786: MOV [RBP+0xfffffe20], RAX
    mov x16, x25
    sub x16, x16, #480
    str x19, [x28, x16]
    // 0x7b78d: MOV EAX, 0xc
    mov w19, #0xc
    // 0x7b792: MOV [RBP+0xfffff9f8], R15
    mov x16, x25
    sub x16, x16, #1544
    str x15, [x28, x16]
    // 0x7b799: LEA R15, [RDX+0x2004]
    mov x16, x22
    movz x7, #0x2004
    add x16, x16, x7
    mov x15, x16
    // 0x7b7a0: MOV [RBP+0xfffffa30], RDI
    mov x16, x25
    sub x16, x16, #1488
    str x24, [x28, x16]
    // 0x7b7a7: LEA RDI, [RDX+0x3c04]
    mov x16, x22
    movz x7, #0x3c04
    add x16, x16, x7
    mov x24, x16
    // 0x7b7ae: MOV [RBP+0xfffffbb8], RAX
    mov x16, x25
    sub x16, x16, #1096
    str x19, [x28, x16]
    // 0x7b7b5: MOV EAX, 0x40c
    mov w19, #0x40c
    // 0x7b7ba: MOV [RBP+0xfffffa08], R15
    mov x16, x25
    sub x16, x16, #1528
    str x15, [x28, x16]
    // 0x7b7c1: LEA R15, [RDX+0x2804]
    mov x16, x22
    movz x7, #0x2804
    add x16, x16, x7
    mov x15, x16
    // 0x7b7c8: MOV [RBP+0xfffffa40], RDI
    mov x16, x25
    sub x16, x16, #1472
    str x24, [x28, x16]
    // 0x7b7cf: LEA RDI, [RDX+0x4404]
    mov x16, x22
    movz x7, #0x4404
    add x16, x16, x7
    mov x24, x16
    // 0x7b7d6: MOV [RBP+0xfffffbc0], RAX
    mov x16, x25
    sub x16, x16, #1088
    str x19, [x28, x16]
    // 0x7b7dd: MOV EAX, 0x80c
    mov w19, #0x80c
    // 0x7b7e2: MOV [RBP+0xfffffa18], R15
    mov x16, x25
    sub x16, x16, #1512
    str x15, [x28, x16]
    // 0x7b7e9: LEA R15, [RDX+0x3004]
    mov x16, x22
    movz x7, #0x3004
    add x16, x16, x7
    mov x15, x16
    // 0x7b7f0: MOV [RBP+0xfffffa50], RDI
    mov x16, x25
    sub x16, x16, #1456
    str x24, [x28, x16]
    // 0x7b7f7: LEA RDI, [RDX+0x4c04]
    mov x16, x22
    movz x7, #0x4c04
    add x16, x16, x7
    mov x24, x16
    // 0x7b7fe: MOV [RBP+0xfffffbc8], RAX
    mov x16, x25
    sub x16, x16, #1080
    str x19, [x28, x16]
    // 0x7b805: MOV EAX, 0xc0c
    mov w19, #0xc0c
    // 0x7b80a: MOV [RBP+0xfffffa28], R15
    mov x16, x25
    sub x16, x16, #1496
    str x15, [x28, x16]
    // 0x7b811: LEA R15, [RDX+0x3804]
    mov x16, x22
    movz x7, #0x3804
    add x16, x16, x7
    mov x15, x16
    // 0x7b818: MOV [RBP+0xfffffa60], RDI
    mov x16, x25
    sub x16, x16, #1440
    str x24, [x28, x16]
    // 0x7b81f: LEA RDI, [RDX+0x5404]
    mov x16, x22
    movz x7, #0x5404
    add x16, x16, x7
    mov x24, x16
    // 0x7b826: MOV [RBP+0xfffffbd0], RAX
    mov x16, x25
    sub x16, x16, #1072
    str x19, [x28, x16]
    // 0x7b82d: MOV EAX, 0x100c
    mov w19, #0x100c
    // 0x7b832: MOV [RBP+0xfffffa38], R15
    mov x16, x25
    sub x16, x16, #1480
    str x15, [x28, x16]
    // 0x7b839: LEA R15, [RDX+0x4004]
    mov x16, x22
    movz x7, #0x4004
    add x16, x16, x7
    mov x15, x16
    // 0x7b840: MOV [RBP+0xfffffa70], RDI
    mov x16, x25
    sub x16, x16, #1424
    str x24, [x28, x16]
    // 0x7b847: LEA RDI, [RDX+0x5c04]
    mov x16, x22
    movz x7, #0x5c04
    add x16, x16, x7
    mov x24, x16
    // 0x7b84e: MOV [RBP+0xfffffbd8], RAX
    mov x16, x25
    sub x16, x16, #1064
    str x19, [x28, x16]
    // 0x7b855: MOV EAX, 0x140c
    mov w19, #0x140c
    // 0x7b85a: MOV [RBP+0xfffffa48], R15
    mov x16, x25
    sub x16, x16, #1464
    str x15, [x28, x16]
    // 0x7b861: LEA R15, [RDX+0x4804]
    mov x16, x22
    movz x7, #0x4804
    add x16, x16, x7
    mov x15, x16
    // 0x7b868: MOV [RBP+0xfffffa80], RDI
    mov x16, x25
    sub x16, x16, #1408
    str x24, [x28, x16]
    // 0x7b86f: LEA RDI, [RDX+0x6404]
    mov x16, x22
    movz x7, #0x6404
    add x16, x16, x7
    mov x24, x16
    // 0x7b876: MOV [RBP+0xfffffbe0], RAX
    mov x16, x25
    sub x16, x16, #1056
    str x19, [x28, x16]
    // 0x7b87d: MOV EAX, 0x180c
    mov w19, #0x180c
    // 0x7b882: MOV [RBP+0xfffffa58], R15
    mov x16, x25
    sub x16, x16, #1448
    str x15, [x28, x16]
    // 0x7b889: LEA R15, [RDX+0x5004]
    mov x16, x22
    movz x7, #0x5004
    add x16, x16, x7
    mov x15, x16
    // 0x7b890: MOV [RBP+0xfffffa90], RDI
    mov x16, x25
    sub x16, x16, #1392
    str x24, [x28, x16]
    // 0x7b897: LEA RDI, [RDX+0x6c04]
    mov x16, x22
    movz x7, #0x6c04
    add x16, x16, x7
    mov x24, x16
    // 0x7b89e: MOV [RBP+0xfffffbe8], RAX
    mov x16, x25
    sub x16, x16, #1048
    str x19, [x28, x16]
    // 0x7b8a5: MOV EAX, 0x1c0c
    mov w19, #0x1c0c
    // 0x7b8aa: MOV [RBP+0xfffffa68], R15
    mov x16, x25
    sub x16, x16, #1432
    str x15, [x28, x16]
    // 0x7b8b1: LEA R15, [RDX+0x5804]
    mov x16, x22
    movz x7, #0x5804
    add x16, x16, x7
    mov x15, x16
    // 0x7b8b8: MOV [RBP+0xfffffaa0], RDI
    mov x16, x25
    sub x16, x16, #1376
    str x24, [x28, x16]
    // 0x7b8bf: LEA RDI, [RDX+0x7404]
    mov x16, x22
    movz x7, #0x7404
    add x16, x16, x7
    mov x24, x16
    // 0x7b8c6: MOV [RBP+0xfffffbf0], RAX
    mov x16, x25
    sub x16, x16, #1040
    str x19, [x28, x16]
    // 0x7b8cd: MOV EAX, 0x200c
    mov w19, #0x200c
    // 0x7b8d2: MOV [RBP+0xfffffa78], R15
    mov x16, x25
    sub x16, x16, #1416
    str x15, [x28, x16]
    // 0x7b8d9: LEA R15, [RDX+0x6004]
    mov x16, x22
    movz x7, #0x6004
    add x16, x16, x7
    mov x15, x16
    // 0x7b8e0: MOV [RBP+0xfffffab0], RDI
    mov x16, x25
    sub x16, x16, #1360
    str x24, [x28, x16]
    // 0x7b8e7: LEA RDI, [RDX+0x7c04]
    mov x16, x22
    movz x7, #0x7c04
    add x16, x16, x7
    mov x24, x16
    // 0x7b8ee: MOV [RBP+0xfffffbf8], RAX
    mov x16, x25
    sub x16, x16, #1032
    str x19, [x28, x16]
    // 0x7b8f5: MOV EAX, 0x240c
    mov w19, #0x240c
    // 0x7b8fa: MOV [RBP+0xfffffa88], R15
    mov x16, x25
    sub x16, x16, #1400
    str x15, [x28, x16]
    // 0x7b901: LEA R15, [RDX+0x6804]
    mov x16, x22
    movz x7, #0x6804
    add x16, x16, x7
    mov x15, x16
    // 0x7b908: MOV [RBP+0xfffffac0], RDI
    mov x16, x25
    sub x16, x16, #1344
    str x24, [x28, x16]
    // 0x7b90f: LEA RDI, [RDX+0x8404]
    mov x16, x22
    movz x7, #0x8404
    add x16, x16, x7
    mov x24, x16
    // 0x7b916: MOV [RBP+0xfffffc00], RAX
    mov x16, x25
    sub x16, x16, #1024
    str x19, [x28, x16]
    // 0x7b91d: MOV EAX, 0x280c
    mov w19, #0x280c
    // 0x7b922: MOV [RBP+0xfffffa98], R15
    mov x16, x25
    sub x16, x16, #1384
    str x15, [x28, x16]
    // 0x7b929: LEA R15, [RDX+0x7004]
    mov x16, x22
    movz x7, #0x7004
    add x16, x16, x7
    mov x15, x16
    // 0x7b930: MOV [RBP+0xfffffad0], RDI
    mov x16, x25
    sub x16, x16, #1328
    str x24, [x28, x16]
    // 0x7b937: LEA RDI, [RDX+0x8c04]
    mov x16, x22
    movz x7, #0x8c04
    add x16, x16, x7
    mov x24, x16
    // 0x7b93e: MOV [RBP+0xfffffc08], RAX
    mov x16, x25
    sub x16, x16, #1016
    str x19, [x28, x16]
    // 0x7b945: MOV EAX, 0x2c0c
    mov w19, #0x2c0c
    // 0x7b94a: MOV [RBP+0xfffffaa8], R15
    mov x16, x25
    sub x16, x16, #1368
    str x15, [x28, x16]
    // 0x7b951: LEA R15, [RDX+0x7804]
    mov x16, x22
    movz x7, #0x7804
    add x16, x16, x7
    mov x15, x16
    // 0x7b958: MOV [RBP+0xfffffae0], RDI
    mov x16, x25
    sub x16, x16, #1312
    str x24, [x28, x16]
    // 0x7b95f: LEA RDI, [RDX+0x9404]
    mov x16, x22
    movz x7, #0x9404
    add x16, x16, x7
    mov x24, x16
    // 0x7b966: MOV [RBP+0xfffffc10], RAX
    mov x16, x25
    sub x16, x16, #1008
    str x19, [x28, x16]
    // 0x7b96d: MOV EAX, 0x300c
    mov w19, #0x300c
    // 0x7b972: MOV [RBP+0xfffffab8], R15
    mov x16, x25
    sub x16, x16, #1352
    str x15, [x28, x16]
    // 0x7b979: LEA R15, [RDX+0x8004]
    mov x16, x22
    movz x7, #0x8004
    add x16, x16, x7
    mov x15, x16
    // 0x7b980: MOV [RBP+0xfffffaf0], RDI
    mov x16, x25
    sub x16, x16, #1296
    str x24, [x28, x16]
    // 0x7b987: LEA RDI, [RDX+0x9c04]
    mov x16, x22
    movz x7, #0x9c04
    add x16, x16, x7
    mov x24, x16
    // 0x7b98e: MOV [RBP+0xfffffc18], RAX
    mov x16, x25
    sub x16, x16, #1000
    str x19, [x28, x16]
    // 0x7b995: MOV EAX, 0x340c
    mov w19, #0x340c
    // 0x7b99a: MOV [RBP+0xfffffac8], R15
    mov x16, x25
    sub x16, x16, #1336
    str x15, [x28, x16]
    // 0x7b9a1: LEA R15, [RDX+0x8804]
    mov x16, x22
    movz x7, #0x8804
    add x16, x16, x7
    mov x15, x16
    // 0x7b9a8: MOV [RBP+0xfffffb00], RDI
    mov x16, x25
    sub x16, x16, #1280
    str x24, [x28, x16]
    // 0x7b9af: LEA RDI, [RDX+0xd00c]
    mov x16, x22
    movz x7, #0xd00c
    add x16, x16, x7
    mov x24, x16
    // 0x7b9b6: MOV [RBP+0xfffffc20], RAX
    mov x16, x25
    sub x16, x16, #992
    str x19, [x28, x16]
    // 0x7b9bd: MOV EAX, 0x380c
    mov w19, #0x380c
    // 0x7b9c2: MOV [RBP+0xfffffad8], R15
    mov x16, x25
    sub x16, x16, #1320
    str x15, [x28, x16]
    // 0x7b9c9: LEA R15, [RDX+0x9004]
    mov x16, x22
    movz x7, #0x9004
    add x16, x16, x7
    mov x15, x16
    // 0x7b9d0: MOV [RBP+0xfffffb50], RDI
    mov x16, x25
    sub x16, x16, #1200
    str x24, [x28, x16]
    // 0x7b9d7: LEA RDI, [RDX+0xa404]
    mov x16, x22
    movz x7, #0xa404
    add x16, x16, x7
    mov x24, x16
    // 0x7b9de: MOV [RBP+0xfffffc28], RAX
    mov x16, x25
    sub x16, x16, #984
    str x19, [x28, x16]
    // 0x7b9e5: MOV EAX, 0x3c0c
    mov w19, #0x3c0c
    // 0x7b9ea: MOV [RBP+0xfffffae8], R15
    mov x16, x25
    sub x16, x16, #1304
    str x15, [x28, x16]
    // 0x7b9f1: LEA R15, [RDX+0x9804]
    mov x16, x22
    movz x7, #0x9804
    add x16, x16, x7
    mov x15, x16
    // 0x7b9f8: MOV [RBP+0xfffffb18], RDI
    mov x16, x25
    sub x16, x16, #1256
    str x24, [x28, x16]
    // 0x7b9ff: LEA RDI, [RDX+0xac04]
    mov x16, x22
    movz x7, #0xac04
    add x16, x16, x7
    mov x24, x16
    // 0x7ba06: MOV [RBP+0xfffffc30], RAX
    mov x16, x25
    sub x16, x16, #976
    str x19, [x28, x16]
    // 0x7ba0d: MOV EAX, 0x400c
    mov w19, #0x400c
    // 0x7ba12: MOV [RBP+0xfffffaf8], R15
    mov x16, x25
    sub x16, x16, #1288
    str x15, [x28, x16]
    // 0x7ba19: LEA R15, [RDX+0xcc0c]
    mov x16, x22
    movz x7, #0xcc0c
    add x16, x16, x7
    mov x15, x16
    // 0x7ba20: MOV [RBP+0xfffffb28], RDI
    mov x16, x25
    sub x16, x16, #1240
    str x24, [x28, x16]
    // 0x7ba27: LEA RDI, [RDX+0xc408]
    mov x16, x22
    movz x7, #0xc408
    add x16, x16, x7
    mov x24, x16
    // 0x7ba2e: MOV [RBP+0xfffffc38], RAX
    mov x16, x25
    sub x16, x16, #968
    str x19, [x28, x16]
    // 0x7ba35: MOV EAX, 0x440c
    mov w19, #0x440c
    // 0x7ba3a: MOV [RBP+0xfffffb08], R15
    mov x16, x25
    sub x16, x16, #1272
    str x15, [x28, x16]
    // 0x7ba41: LEA R15, [RDX+0xa004]
    mov x16, x22
    movz x7, #0xa004
    add x16, x16, x7
    mov x15, x16
    // 0x7ba48: MOV [RBP+0xfffffb38], RDI
    mov x16, x25
    sub x16, x16, #1224
    str x24, [x28, x16]
    // 0x7ba4f: LEA RDI, [R12+Reg(0)+0xb]
    mov x16, x12
    add x16, x16, #11
    mov x24, x16
    // 0x7ba54: MOV [RBP+0xfffffc40], RAX
    mov x16, x25
    sub x16, x16, #960
    str x19, [x28, x16]
    // 0x7ba5b: MOV EAX, 0x480c
    mov w19, #0x480c
    // 0x7ba60: MOV [RBP+0xfffffb10], R15
    mov x16, x25
    sub x16, x16, #1264
    str x15, [x28, x16]
    // 0x7ba67: LEA R15, [RDX+0xa804]
    mov x16, x22
    movz x7, #0xa804
    add x16, x16, x7
    mov x15, x16
    // 0x7ba6e: MOV [RBP+0xfffffba0], RDI
    mov x16, x25
    sub x16, x16, #1120
    str x24, [x28, x16]
    // 0x7ba75: MOV EDI, R9L
    mov w24, w9
    // 0x7ba78: MOV [RBP+0xfffffc48], RAX
    mov x16, x25
    sub x16, x16, #952
    str x19, [x28, x16]
    // 0x7ba7f: MOV EAX, 0x4c0c
    mov w19, #0x4c0c
    // 0x7ba84: MOV [RBP+0xfffffb20], R15
    mov x16, x25
    sub x16, x16, #1248
    str x15, [x28, x16]
    // 0x7ba8b: LEA R15, [RDX+0xb004]
    mov x16, x22
    movz x7, #0xb004
    add x16, x16, x7
    mov x15, x16
    // 0x7ba92: MOV [RBP+0xfffffe18], RDI
    mov x16, x25
    sub x16, x16, #488
    str x24, [x28, x16]
    // 0x7ba99: MOV [RBP+0xfffffc50], RAX
    mov x16, x25
    sub x16, x16, #944
    str x19, [x28, x16]
    // 0x7baa0: MOV EAX, 0x500c
    mov w19, #0x500c
    // 0x7baa5: MOV [RBP+0xfffffb30], R15
    mov x16, x25
    sub x16, x16, #1232
    str x15, [x28, x16]
    // 0x7baac: LEA R15, [RDX+0xc808]
    mov x16, x22
    movz x7, #0xc808
    add x16, x16, x7
    mov x15, x16
    // 0x7bab3: MOV [RBP+0xfffffc58], RAX
    mov x16, x25
    sub x16, x16, #936
    str x19, [x28, x16]
    // 0x7baba: MOV EAX, 0x540c
    mov w19, #0x540c
    // 0x7babf: MOV [RBP+0xfffffb40], R15
    mov x16, x25
    sub x16, x16, #1216
    str x15, [x28, x16]
    // 0x7bac6: MOV [RBP+0xfffffc60], RAX
    mov x16, x25
    sub x16, x16, #928
    str x19, [x28, x16]
    // 0x7bacd: MOV EAX, 0x580c
    mov w19, #0x580c
    // 0x7bad2: MOV [RBP+0xfffffc68], RAX
    mov x16, x25
    sub x16, x16, #920
    str x19, [x28, x16]
    // 0x7bad9: MOV EAX, 0x5c0c
    mov w19, #0x5c0c
    // 0x7bade: MOV [RBP+0xfffffc70], RAX
    mov x16, x25
    sub x16, x16, #912
    str x19, [x28, x16]
    // 0x7bae5: MOV EAX, 0x600c
    mov w19, #0x600c
    // 0x7baea: MOV [RBP+0xfffffc78], RAX
    mov x16, x25
    sub x16, x16, #904
    str x19, [x28, x16]
    // 0x7baf1: MOV EAX, 0x640c
    mov w19, #0x640c
    // 0x7baf6: MOV [RBP+0xfffffc80], RAX
    mov x16, x25
    sub x16, x16, #896
    str x19, [x28, x16]
    // 0x7bafd: MOV EAX, 0x680c
    mov w19, #0x680c
    // 0x7bb02: MOV [RBP+0xfffffc88], RAX
    mov x16, x25
    sub x16, x16, #888
    str x19, [x28, x16]
    // 0x7bb09: MOV EAX, 0x6c0c
    mov w19, #0x6c0c
    // 0x7bb0e: MOV [RBP+0xfffffc90], RAX
    mov x16, x25
    sub x16, x16, #880
    str x19, [x28, x16]
    // 0x7bb15: MOV EAX, 0x700c
    mov w19, #0x700c
    // 0x7bb1a: MOV [RBP+0xfffffc98], RAX
    mov x16, x25
    sub x16, x16, #872
    str x19, [x28, x16]
    // 0x7bb21: MOV EAX, 0x740c
    mov w19, #0x740c
    // 0x7bb26: MOV [RBP+0xfffffca0], RAX
    mov x16, x25
    sub x16, x16, #864
    str x19, [x28, x16]
    // 0x7bb2d: MOV EAX, 0x780c
    mov w19, #0x780c
    // 0x7bb32: MOV [RBP+0xfffffca8], RAX
    mov x16, x25
    sub x16, x16, #856
    str x19, [x28, x16]
    // 0x7bb39: MOV EAX, 0x7c0c
    mov w19, #0x7c0c
    // 0x7bb3e: MOV [RBP+0xfffffcb0], RAX
    mov x16, x25
    sub x16, x16, #848
    str x19, [x28, x16]
    // 0x7bb45: MOV EAX, 0x800c
    mov w19, #0x800c
    // 0x7bb4a: MOV [RBP+0xfffffcb8], RAX
    mov x16, x25
    sub x16, x16, #840
    str x19, [x28, x16]
    // 0x7bb51: MOV EAX, 0x840c
    mov w19, #0x840c
    // 0x7bb56: MOV [RBP+0xfffffcc0], RAX
    mov x16, x25
    sub x16, x16, #832
    str x19, [x28, x16]
    // 0x7bb5d: MOV EAX, 0x880c
    mov w19, #0x880c
    // 0x7bb62: MOV [RBP+0xfffffcc8], RAX
    mov x16, x25
    sub x16, x16, #824
    str x19, [x28, x16]
    // 0x7bb69: MOV EAX, 0x8c0c
    mov w19, #0x8c0c
    // 0x7bb6e: MOV [RBP+0xfffffcd0], RAX
    mov x16, x25
    sub x16, x16, #816
    str x19, [x28, x16]
    // 0x7bb75: MOV EAX, 0x900c
    mov w19, #0x900c
    // 0x7bb7a: MOV [RBP+0xfffffcd8], RAX
    mov x16, x25
    sub x16, x16, #808
    str x19, [x28, x16]
    // 0x7bb81: MOV EAX, 0x940c
    mov w19, #0x940c
    // 0x7bb86: MOV [RBP+0xfffffce0], RAX
    mov x16, x25
    sub x16, x16, #800
    str x19, [x28, x16]
    // 0x7bb8d: MOV EAX, 0x980c
    mov w19, #0x980c
    // 0x7bb92: MOV [RBP+0xfffffce8], RAX
    mov x16, x25
    sub x16, x16, #792
    str x19, [x28, x16]
    // 0x7bb99: MOV EAX, 0x9c0c
    mov w19, #0x9c0c
    // 0x7bb9e: MOV [RBP+0xfffffcf0], RAX
    mov x16, x25
    sub x16, x16, #784
    str x19, [x28, x16]
    // 0x7bba5: MOV EAX, 0xa00c
    mov w19, #0xa00c
    // 0x7bbaa: MOV [RBP+0xfffffcf8], RAX
    mov x16, x25
    sub x16, x16, #776
    str x19, [x28, x16]
    // 0x7bbb1: MOV EAX, 0xa40c
    mov w19, #0xa40c
    // 0x7bbb6: MOV [RBP+0xfffffd00], RAX
    mov x16, x25
    sub x16, x16, #768
    str x19, [x28, x16]
    // 0x7bbbd: MOV EAX, 0xa80c
    mov w19, #0xa80c
    // 0x7bbc2: MOV [RBP+0xfffffd08], RAX
    mov x16, x25
    sub x16, x16, #760
    str x19, [x28, x16]
    // 0x7bbc9: MOV EAX, 0xac0c
    mov w19, #0xac0c
    // 0x7bbce: MOV [RBP+0xfffffd10], RAX
    mov x16, x25
    sub x16, x16, #752
    str x19, [x28, x16]
    // 0x7bbd5: MOV EAX, 0xb00c
    mov w19, #0xb00c
    // 0x7bbda: MOV [RBP+0xfffffd18], RAX
    mov x16, x25
    sub x16, x16, #744
    str x19, [x28, x16]
    // 0x7bbe1: MOV EAX, 0xc410
    mov w19, #0xc410
    // 0x7bbe6: MOV [RBP+0xfffffd20], RAX
    mov x16, x25
    sub x16, x16, #736
    str x19, [x28, x16]
    // 0x7bbed: MOV EAX, 0xc810
    mov w19, #0xc810
    // 0x7bbf2: MOV [RBP+0xfffffd28], RAX
    mov x16, x25
    sub x16, x16, #728
    str x19, [x28, x16]
    // 0x7bbf9: MOV EAX, 0xcc14
    mov w19, #0xcc14
    // 0x7bbfe: MOV [RBP+0xfffffd30], RAX
    mov x16, x25
    sub x16, x16, #720
    str x19, [x28, x16]
    // 0x7bc05: MOV EAX, 0xd014
    mov w19, #0xd014
    // 0x7bc0a: MOV [RBP+0xfffffd38], RAX
    mov x16, x25
    sub x16, x16, #712
    str x19, [x28, x16]
    // 0x7bc11: JMP .+218
    cfinv
    b L_fn_0x7b330_loc_0x7bcf0

L_fn_0x7b330_loc_0x7bc16:
    // 0x7bc16: MOV EBX, [RBP+0xfffffe8c]
    mov x16, x25
    sub x16, x16, #372
    ldr w20, [x28, x16]
    // 0x7bc1c: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x7bc23: DATA16 DATA16 DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7bc30:
    // 0x7bc30: MOV ECX, [R8+RAX+0xd00c]
    mov x16, x8
    add x16, x16, x19
    movz x7, #0xd00c
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_15
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_15
L_tso_ok_15:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_15:
    // 0x7bc38: ADD ECX, 0x5
    adds w21, w21, #5
    // 0x7bc3b: SHR ECX, 0x3
    mov w4, w21
    lsr x0, x4, #3
    ubfx x2, x4, #2, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x7bc3e: MOV [R8+RAX+0xd00c], ECX
    mov x16, x8
    add x16, x16, x19
    movz x7, #0xd00c
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_16
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_16
L_tso_ok_16:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_16:
    // 0x7bc46: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x7bc4a: JNE .-28
    cfinv
    b.ne L_fn_0x7b330_loc_0x7bc30

L_fn_0x7b330_loc_0x7bc4c:
    // 0x7bc4c: CMP EDX, 0x2
    cmp w22, #2
    // 0x7bc4f: JL .+3735
    b.lt L_fn_0x7b330_loc_0x7caec

L_fn_0x7b330_loc_0x7bc55:
    // 0x7bc55: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x7bc5c: NOP [RAX]
    nop

L_fn_0x7b330_loc_0x7bc60:
    // 0x7bc60: MOV ECX, [R8+RAX+0xd40c]
    mov x16, x8
    add x16, x16, x19
    movz x7, #0xd40c
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_17
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_17
L_tso_ok_17:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_17:
    // 0x7bc68: ADD ECX, 0x5
    adds w21, w21, #5
    // 0x7bc6b: SHR ECX, 0x3
    mov w4, w21
    lsr x0, x4, #3
    ubfx x2, x4, #2, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x7bc6e: MOV [R8+RAX+0xd40c], ECX
    mov x16, x8
    add x16, x16, x19
    movz x7, #0xd40c
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_18
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_18
L_tso_ok_18:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_18:
    // 0x7bc76: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x7bc7a: JNE .-28
    cfinv
    b.ne L_fn_0x7b330_loc_0x7bc60

L_fn_0x7b330_loc_0x7bc7c:
    // 0x7bc7c: JMP .+3691
    b L_fn_0x7b330_loc_0x7caec

L_fn_0x7b330_loc_0x7bc81:
    // 0x7bc81: MOV RAX, [RBP+0xfffffeb8]
    mov x16, x25
    sub x16, x16, #328
    ldr x19, [x28, x16]
    // 0x7bc88: MOV R13, [RBP-0x58]
    mov x16, x25
    sub x16, x16, #88
    ldr x13, [x28, x16]
    // 0x7bc8c: CMP [RAX+0x4], 0x6
    mov x16, x19
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_19
    ldr w17, [x28, x16]
    dmb ishld
    b L_tso_done_19
L_tso_ok_19:
    add x7, x28, x16
    ldapr w17, [x7]
L_tso_done_19:
    cmp w17, #6
    // 0x7bc90: JG .+29
    b.gt L_fn_0x7b330_loc_0x7bcaf

L_fn_0x7b330_loc_0x7bc92:
    // 0x7bc92: JMP .+21521
    b L_fn_0x7b330_loc_0x810a8

L_fn_0x7b330_loc_0x7bc97:
    // 0x7bc97: MOV R13, [RBP-0x58]
    mov x16, x25
    sub x16, x16, #88
    ldr x13, [x28, x16]

L_fn_0x7b330_loc_0x7bc9b:
    // 0x7bc9b: MOV RAX, [RBP+0xfffffeb8]
    mov x16, x25
    sub x16, x16, #328
    ldr x19, [x28, x16]
    // 0x7bca2: MOV R14, R15
    mov x14, x15
    // 0x7bca5: CMP [RAX+0x4], 0x6
    mov x16, x19
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_20
    ldr w17, [x28, x16]
    dmb ishld
    b L_tso_done_20
L_tso_ok_20:
    add x7, x28, x16
    ldapr w17, [x7]
L_tso_done_20:
    cmp w17, #6
    // 0x7bca9: JLE .+21497
    b.gt L_fn_0x7b330_skip_20
    b L_fn_0x7b330_loc_0x810a8
L_fn_0x7b330_skip_20:

L_fn_0x7b330_loc_0x7bcaf:
    // 0x7bcaf: MOV RAX, [RBP+0xfffffe08]
    mov x16, x25
    sub x16, x16, #504
    ldr x19, [x28, x16]
    // 0x7bcb6: MOV ECX, 0x3
    mov w21, #0x3
    // 0x7bcbb: MOV R15, R14
    mov x15, x14
    // 0x7bcbe: CMP [RAX+0x4], 0x4
    mov x16, x19
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_22
    ldr w17, [x28, x16]
    dmb ishld
    b L_tso_done_22
L_tso_ok_22:
    add x7, x28, x16
    ldapr w17, [x7]
L_tso_done_22:
    cmp w17, #4
    // 0x7bcc2: MOV RAX, [RBP+0xfffffee8]
    mov x16, x25
    sub x16, x16, #280
    ldr x19, [x28, x16]
    // 0x7bcc9: CMOVL EAX, ECX
    csel w19, w21, w19, lt
    // 0x7bccc: MOV [RBP+0xfffffee8], RAX
    mov x16, x25
    sub x16, x16, #280
    str x19, [x28, x16]
    // 0x7bcd3: CMP [RBP-0x74], 0x8
    mov x16, x25
    sub x16, x16, #116
    ldr w17, [x28, x16]
    cmp w17, #8
    // 0x7bcd7: JL .+300
    b.lt L_fn_0x7b330_loc_0x7be09

L_fn_0x7b330_loc_0x7bcdd:
    // 0x7bcdd: JMP .+260
    b L_fn_0x7b330_loc_0x7bde6

L_fn_0x7b330_loc_0x7bcf0:
    // 0x7bcf0: TEST RBX, RBX
    tst x20, x20
    // 0x7bcf3: MOV [RBP+0xfffffd80], RBX
    mov x16, x25
    sub x16, x16, #640
    str x20, [x28, x16]
    // 0x7bcfa: MOV [RBP+0xfffffea0], RCX
    mov x16, x25
    sub x16, x16, #352
    str x21, [x28, x16]
    // 0x7bd01: JE .+21017
    cfinv
    b.ne L_fn_0x7b330_skip_22
    b L_fn_0x7b330_loc_0x80f20
L_fn_0x7b330_skip_22:

L_fn_0x7b330_loc_0x7bd07:
    // 0x7bd07: CMP [R10+0x4], 0x9
    mov x16, x10
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_24
    ldr w17, [x28, x16]
    dmb ishld
    b L_tso_done_24
L_tso_ok_24:
    add x7, x28, x16
    ldapr w17, [x7]
L_tso_done_24:
    cmp w17, #9
    // 0x7bd0c: JL .+21997
    b.ge L_fn_0x7b330_skip_24
    b L_fn_0x7b330_loc_0x812ff
L_fn_0x7b330_skip_24:

L_fn_0x7b330_loc_0x7bd12:
    // 0x7bd12: MOV [RBP+0xffffff08], 0x4e800000
    movz w17, #0x0
    movk w17, #0x4e80, lsl #16
    mov x16, x25
    sub x16, x16, #248
    str w17, [x28, x16]
    // 0x7bd1c: SUB RSP, 0x8
    subs x26, x26, #8
    // 0x7bd20: MOV R8, [RBP+0xfffffd88]
    mov x16, x25
    sub x16, x16, #632
    ldr x8, [x28, x16]
    // 0x7bd27: MOV R15, R14
    mov x15, x14
    // 0x7bd2a: LEA RAX, [RBP+0xfffffda0]
    mov x16, x25
    sub x16, x16, #608
    mov x19, x16
    // 0x7bd31: MOV R9L, 0x3
    mov w9, #0x3
    // 0x7bd37: LEA RDI, [RBP+0xffffff08]
    mov x16, x25
    sub x16, x16, #248
    mov x24, x16
    // 0x7bd3e: LEA RSI, [RBP+0xfffff950]
    mov x16, x25
    sub x16, x16, #1712
    mov x23, x16
    // 0x7bd45: MOV RCX, R14
    mov x21, x14
    // 0x7bd48: PUSH RAX
    sub x26, x26, #8
    str x19, [x28, x26]
    // 0x7bd49: PUSH R13
    sub x26, x26, #8
    str x13, [x28, x26]
    // 0x7bd4b: PUSH [RBP+0xfffffde0]
    mov x16, x25
    sub x16, x16, #544
    ldr x16, [x28, x16]
    sub x26, x26, #8
    str x16, [x28, x26]
    // 0x7bd51: PUSH [RBP+0x18]
    mov x16, x25
    add x16, x16, #24
    ldr x16, [x28, x16]
    sub x26, x26, #8
    str x16, [x28, x26]
    // 0x7bd54: PUSH [RBP+0xfffffea8]
    mov x16, x25
    sub x16, x16, #344
    ldr x16, [x28, x16]
    sub x26, x26, #8
    str x16, [x28, x26]
    // 0x7bd5a: PUSH R12
    sub x26, x26, #8
    str x12, [x28, x26]
    // 0x7bd5c: PUSH [RBP+0xfffffdd0]
    mov x16, x25
    sub x16, x16, #560
    ldr x16, [x28, x16]
    sub x26, x26, #8
    str x16, [x28, x26]
    // 0x7bd62: PUSH R10
    sub x26, x26, #8
    str x10, [x28, x26]
    // 0x7bd64: PUSH 0x1
    sub x26, x26, #8
    movz x16, #0x1
    str x16, [x28, x26]
    // 0x7bd66: CALL .+57573
    sub x26, x26, #8
    movz x16, #0xbd6b, lsl #0
    movk x16, #0x7, lsl #16
    str x16, [x28, x26]
    bl _fn_0x89e50
    // 0x7bd6b: ADD RSP, 0x50
    adds x26, x26, #80
    // 0x7bd6f: CMP RAX, [RBP+0xfffffe60]
    mov x16, x25
    sub x16, x16, #416
    ldr x16, [x28, x16]
    cmp x19, x16
    // 0x7bd76: JGE .+21891
    b.lt L_fn_0x7b330_skip_25
    b L_fn_0x7b330_loc_0x812ff
L_fn_0x7b330_skip_25:

L_fn_0x7b330_loc_0x7bd7c:
    // 0x7bd7c: MOV RCX, [RBP+0x28]
    mov x16, x25
    add x16, x16, #40
    ldr x21, [x28, x16]
    // 0x7bd80: Prefix(0xc5) Prefix(0xfa) VMOVSS X0, [RBP-0xf8]
    mov x16, x25
    sub x16, x16, #248
    movi v0.16b, #0
    ldr s0, [x28, x16]
    movi v16.16b, #0
    // 0x7bd88: MOV EBX, [RBP+0xfffff950]
    mov x16, x25
    sub x16, x16, #1712
    ldr w20, [x28, x16]
    // 0x7bd8e: MOV R14, RAX
    mov x14, x19
    // 0x7bd91: Prefix(0xc5) Prefix(0xf8) VUCOMISS X0, [RCX]
    str q16, [sp, #-16]!
    mov x16, x21
    ldr s16, [x28, x16]
    fcmp s0, s16
    cset w2, vs
    axflag
    rmif x2, #0, #1
    ldr q16, [sp], #16
    // 0x7bd95: JAE .+39
    b.cs L_fn_0x7b330_loc_0x7bdbe

L_fn_0x7b330_loc_0x7bd97:
    // 0x7bd97: MOV RAX, [RBP+0x20]
    mov x16, x25
    add x16, x16, #32
    ldr x19, [x28, x16]
    // 0x7bd9b: MOV RCX, [RBP+0x28]
    mov x16, x25
    add x16, x16, #40
    ldr x21, [x28, x16]
    // 0x7bd9f: MOV RDI, [RBP+0xfffffde8]
    mov x16, x25
    sub x16, x16, #536
    ldr x24, [x28, x16]
    // 0x7bda6: MOV RSI, R15
    mov x23, x15
    // 0x7bda9: MOV RDX, R14
    mov x22, x14
    // 0x7bdac: MOV [RAX], EBX
    mov x16, x19
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_27
    dmb ish
    str w20, [x28, x16]
    b L_tso_done_27
L_tso_ok_27:
    add x7, x28, x16
    stlr w20, [x7]
L_tso_done_27:
    // 0x7bdae: Prefix(0xc5) Prefix(0xfa) VMOVSS [RCX], X0
    mov x16, x21
    str s0, [x28, x16]
    // 0x7bdb2: CALL .+29862217
    sub x26, x26, #8
    movz x16, #0xbdb7, lsl #0
    movk x16, #0x7, lsl #16
    str x16, [x28, x26]
    bl _fn_0x1cf6700
    // 0x7bdb7: MOV [RBP+0xfffffe20], R14
    mov x16, x25
    sub x16, x16, #480
    str x14, [x28, x16]

L_fn_0x7b330_loc_0x7bdbe:
    // 0x7bdbe: MOV R13, [RBP-0x58]
    mov x16, x25
    sub x16, x16, #88
    ldr x13, [x28, x16]
    // 0x7bdc2: MOV EAX, 0x3
    mov w19, #0x3
    // 0x7bdc7: MOV [RBP+0xfffffe80], EBX
    mov x16, x25
    sub x16, x16, #384
    str w20, [x28, x16]
    // 0x7bdcd: MOV [RBP+0xfffffee8], RAX
    mov x16, x25
    sub x16, x16, #280
    str x19, [x28, x16]
    // 0x7bdd4: MOV EAX, 0x1
    mov w19, #0x1
    // 0x7bdd9: MOV [RBP+0xfffffe10], RAX
    mov x16, x25
    sub x16, x16, #496
    str x19, [x28, x16]
    // 0x7bde0: CMP [RBP-0x74], 0x8
    mov x16, x25
    sub x16, x16, #116
    ldr w17, [x28, x16]
    cmp w17, #8
    // 0x7bde4: JL .+35
    b.lt L_fn_0x7b330_loc_0x7be09

L_fn_0x7b330_loc_0x7bde6:
    // 0x7bde6: MOV RDI, [RBP+0xfffffef0]
    mov x16, x25
    sub x16, x16, #272
    ldr x24, [x28, x16]
    // 0x7bded: MOV RDX, [RBP+0xfffffb78]
    mov x16, x25
    sub x16, x16, #1160
    ldr x22, [x28, x16]
    // 0x7bdf4: XOR ESI, ESI
    eor w23, w23, w23
    tst w23, w23
    // 0x7bdf6: CALL .+29862165
    sub x26, x26, #8
    movz x16, #0xbdfb, lsl #0
    movk x16, #0x7, lsl #16
    str x16, [x28, x26]
    bl _fn_0x1cf6710
    // 0x7bdfb: MOV RAX, [RBP+0xfffffe90]
    mov x16, x25
    sub x16, x16, #368
    ldr x19, [x28, x16]
    // 0x7be02: MOV [RBP+0xfffffe18], RAX
    mov x16, x25
    sub x16, x16, #488
    str x19, [x28, x16]

L_fn_0x7b330_loc_0x7be09:
    // 0x7be09: MOV R14, [RBP+0xfffffb70]
    mov x16, x25
    sub x16, x16, #1168
    ldr x14, [x28, x16]
    // 0x7be10: MOV RDX, [RBP+0xfffffd40]
    mov x16, x25
    sub x16, x16, #704
    ldr x22, [x28, x16]
    // 0x7be17: MOV ESI, 0x700c
    mov w23, #0x700c
    // 0x7be1c: MOV RDI, R14
    mov x24, x14
    // 0x7be1f: CALL .-83156
    sub x26, x26, #8
    movz x16, #0xbe24, lsl #0
    movk x16, #0x7, lsl #16
    str x16, [x28, x26]
    bl _fn_0x67950
    // 0x7be24: MOV R10, [R14]
    mov x16, x14
    add x7, x16, #7
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_28
    ldr x10, [x28, x16]
    dmb ishld
    b L_tso_done_28
L_tso_ok_28:
    add x7, x28, x16
    ldapr x10, [x7]
L_tso_done_28:
    // 0x7be27: MOV RAX, [RBP+0xfffffeb8]
    mov x16, x25
    sub x16, x16, #328
    ldr x19, [x28, x16]
    // 0x7be2e: MOV [R10], EBX
    mov x16, x10
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_29
    dmb ish
    str w20, [x28, x16]
    b L_tso_done_29
L_tso_ok_29:
    add x7, x28, x16
    stlr w20, [x7]
L_tso_done_29:
    // 0x7be31: MOV [RBP-0x48], R10
    mov x16, x25
    sub x16, x16, #72
    str x10, [x28, x16]
    // 0x7be35: CMP [RAX+0x68], 0x0
    mov x16, x19
    add x16, x16, #104
    add x7, x16, #7
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_30
    ldr x17, [x28, x16]
    dmb ishld
    b L_tso_done_30
L_tso_ok_30:
    add x7, x28, x16
    ldapr x17, [x7]
L_tso_done_30:
    cmp x17, #0
    // 0x7be3a: JLE .+3216
    b.le L_fn_0x7b330_loc_0x7cad0

L_fn_0x7b330_loc_0x7be40:
    // 0x7be40: MOV RAX, [RBP+0xfffffd98]
    mov x16, x25
    sub x16, x16, #616
    ldr x19, [x28, x16]
    // 0x7be47: MOV RCX, [RBP+0xfffffd80]
    mov x16, x25
    sub x16, x16, #640
    ldr x21, [x28, x16]
    // 0x7be4e: MOV RAX, [RAX]
    mov x16, x19
    add x7, x16, #7
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_31
    ldr x19, [x28, x16]
    dmb ishld
    b L_tso_done_31
L_tso_ok_31:
    add x7, x28, x16
    ldapr x19, [x7]
L_tso_done_31:
    // 0x7be51: CMP [RAX+4*RCX], -0x1
    mov x16, x19
    add x16, x16, x21, lsl #2
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_32
    ldr w17, [x28, x16]
    dmb ishld
    b L_tso_done_32
L_tso_ok_32:
    add x7, x28, x16
    ldapr w17, [x7]
L_tso_done_32:
    movz w0, #0xffff
    movk w0, #0xffff, lsl #16
    cmp w17, w0
    // 0x7be55: JE .+3189
    b.eq L_fn_0x7b330_loc_0x7cad0

L_fn_0x7b330_loc_0x7be5b:
    // 0x7be5b: MOV RDX, [RBP+0xfffffbb8]
    mov x16, x25
    sub x16, x16, #1096
    ldr x22, [x28, x16]
    // 0x7be62: MOV R8, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x8, [x28, x16]
    // 0x7be66: LEA R9, [RAX+0x8]
    mov x16, x19
    add x16, x16, #8
    mov x9, x16
    // 0x7be6a: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7be71: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7be75: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7be80:
    // 0x7be80: MOV EDI, [R8+4*RSI+0x404]
    mov x16, x8
    add x16, x16, x23, lsl #2
    add x16, x16, #1028
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_33
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_33
L_tso_ok_33:
    add x7, x28, x16
    ldapr w24, [x7]
L_tso_done_33:
    // 0x7be88: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_34
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_34
L_tso_ok_34:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_34:
    // 0x7be8f: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7be93: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7be96: MOV [R8+4*RSI+0x404], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    add x16, x16, #1028
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_35
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_35
L_tso_ok_35:
    add x7, x28, x16
    stlr w24, [x7]
L_tso_done_35:
    // 0x7be9e: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7bea1: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7be80

L_fn_0x7b330_loc_0x7bea3:
    // 0x7bea3: MOV RDX, [RBP+0xfffffbc0]
    mov x16, x25
    sub x16, x16, #1088
    ldr x22, [x28, x16]
    // 0x7beaa: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7beb1: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7beb5: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7bec0:
    // 0x7bec0: MOV EDI, [R8+4*RSI+0x804]
    mov x16, x8
    add x16, x16, x23, lsl #2
    add x16, x16, #2052
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_36
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_36
L_tso_ok_36:
    add x7, x28, x16
    ldapr w24, [x7]
L_tso_done_36:
    // 0x7bec8: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_37
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_37
L_tso_ok_37:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_37:
    // 0x7becf: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7bed3: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7bed6: MOV [R8+4*RSI+0x804], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    add x16, x16, #2052
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_38
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_38
L_tso_ok_38:
    add x7, x28, x16
    stlr w24, [x7]
L_tso_done_38:
    // 0x7bede: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7bee1: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7bec0

L_fn_0x7b330_loc_0x7bee3:
    // 0x7bee3: MOV RDX, [RBP+0xfffffbc8]
    mov x16, x25
    sub x16, x16, #1080
    ldr x22, [x28, x16]
    // 0x7beea: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7bef1: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7bef5: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7bf00:
    // 0x7bf00: MOV EDI, [R8+4*RSI+0xc04]
    mov x16, x8
    add x16, x16, x23, lsl #2
    add x16, x16, #3076
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_39
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_39
L_tso_ok_39:
    add x7, x28, x16
    ldapr w24, [x7]
L_tso_done_39:
    // 0x7bf08: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_40
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_40
L_tso_ok_40:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_40:
    // 0x7bf0f: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7bf13: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7bf16: MOV [R8+4*RSI+0xc04], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    add x16, x16, #3076
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_41
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_41
L_tso_ok_41:
    add x7, x28, x16
    stlr w24, [x7]
L_tso_done_41:
    // 0x7bf1e: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7bf21: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7bf00

L_fn_0x7b330_loc_0x7bf23:
    // 0x7bf23: MOV RDX, [RBP+0xfffffbd0]
    mov x16, x25
    sub x16, x16, #1072
    ldr x22, [x28, x16]
    // 0x7bf2a: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7bf31: MOV R14, R15
    mov x14, x15
    // 0x7bf34: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7bf38: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7bf40:
    // 0x7bf40: MOV EDI, [R8+4*RSI+0x1004]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x1004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_42
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_42
L_tso_ok_42:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_42:
    // 0x7bf48: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_43
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_43
L_tso_ok_43:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_43:
    // 0x7bf4f: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7bf53: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7bf56: MOV [R8+4*RSI+0x1004], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x1004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_44
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_44
L_tso_ok_44:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_44:
    // 0x7bf5e: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7bf61: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7bf40

L_fn_0x7b330_loc_0x7bf63:
    // 0x7bf63: MOV RDX, [RBP+0xfffffbd8]
    mov x16, x25
    sub x16, x16, #1064
    ldr x22, [x28, x16]
    // 0x7bf6a: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7bf71: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7bf75: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7bf80:
    // 0x7bf80: MOV EDI, [R8+4*RSI+0x1404]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x1404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_45
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_45
L_tso_ok_45:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_45:
    // 0x7bf88: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_46
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_46
L_tso_ok_46:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_46:
    // 0x7bf8f: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7bf93: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7bf96: MOV [R8+4*RSI+0x1404], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x1404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_47
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_47
L_tso_ok_47:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_47:
    // 0x7bf9e: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7bfa1: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7bf80

L_fn_0x7b330_loc_0x7bfa3:
    // 0x7bfa3: MOV RDX, [RBP+0xfffffbe0]
    mov x16, x25
    sub x16, x16, #1056
    ldr x22, [x28, x16]
    // 0x7bfaa: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7bfb1: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7bfb5: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7bfc0:
    // 0x7bfc0: MOV EDI, [R8+4*RSI+0x1804]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x1804
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_48
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_48
L_tso_ok_48:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_48:
    // 0x7bfc8: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_49
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_49
L_tso_ok_49:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_49:
    // 0x7bfcf: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7bfd3: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7bfd6: MOV [R8+4*RSI+0x1804], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x1804
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_50
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_50
L_tso_ok_50:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_50:
    // 0x7bfde: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7bfe1: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7bfc0

L_fn_0x7b330_loc_0x7bfe3:
    // 0x7bfe3: MOV RDX, [RBP+0xfffffbe8]
    mov x16, x25
    sub x16, x16, #1048
    ldr x22, [x28, x16]
    // 0x7bfea: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7bff1: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7bff5: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7c000:
    // 0x7c000: MOV EDI, [R8+4*RSI+0x1c04]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x1c04
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_51
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_51
L_tso_ok_51:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_51:
    // 0x7c008: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_52
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_52
L_tso_ok_52:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_52:
    // 0x7c00f: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7c013: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7c016: MOV [R8+4*RSI+0x1c04], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x1c04
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_53
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_53
L_tso_ok_53:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_53:
    // 0x7c01e: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7c021: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7c000

L_fn_0x7b330_loc_0x7c023:
    // 0x7c023: MOV RDX, [RBP+0xfffffbf0]
    mov x16, x25
    sub x16, x16, #1040
    ldr x22, [x28, x16]
    // 0x7c02a: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7c031: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7c035: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7c040:
    // 0x7c040: MOV EDI, [R8+4*RSI+0x2004]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x2004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_54
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_54
L_tso_ok_54:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_54:
    // 0x7c048: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_55
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_55
L_tso_ok_55:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_55:
    // 0x7c04f: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7c053: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7c056: MOV [R8+4*RSI+0x2004], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x2004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_56
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_56
L_tso_ok_56:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_56:
    // 0x7c05e: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7c061: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7c040

L_fn_0x7b330_loc_0x7c063:
    // 0x7c063: MOV RDX, [RBP+0xfffffbf8]
    mov x16, x25
    sub x16, x16, #1032
    ldr x22, [x28, x16]
    // 0x7c06a: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7c071: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7c075: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7c080:
    // 0x7c080: MOV EDI, [R8+4*RSI+0x2404]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x2404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_57
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_57
L_tso_ok_57:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_57:
    // 0x7c088: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_58
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_58
L_tso_ok_58:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_58:
    // 0x7c08f: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7c093: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7c096: MOV [R8+4*RSI+0x2404], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x2404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_59
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_59
L_tso_ok_59:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_59:
    // 0x7c09e: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7c0a1: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7c080

L_fn_0x7b330_loc_0x7c0a3:
    // 0x7c0a3: MOV RDX, [RBP+0xfffffc00]
    mov x16, x25
    sub x16, x16, #1024
    ldr x22, [x28, x16]
    // 0x7c0aa: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7c0b1: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7c0b5: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7c0c0:
    // 0x7c0c0: MOV EDI, [R8+4*RSI+0x2804]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x2804
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_60
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_60
L_tso_ok_60:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_60:
    // 0x7c0c8: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_61
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_61
L_tso_ok_61:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_61:
    // 0x7c0cf: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7c0d3: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7c0d6: MOV [R8+4*RSI+0x2804], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x2804
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_62
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_62
L_tso_ok_62:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_62:
    // 0x7c0de: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7c0e1: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7c0c0

L_fn_0x7b330_loc_0x7c0e3:
    // 0x7c0e3: MOV RDX, [RBP+0xfffffc08]
    mov x16, x25
    sub x16, x16, #1016
    ldr x22, [x28, x16]
    // 0x7c0ea: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7c0f1: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7c0f5: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7c100:
    // 0x7c100: MOV EDI, [R8+4*RSI+0x2c04]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x2c04
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_63
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_63
L_tso_ok_63:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_63:
    // 0x7c108: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_64
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_64
L_tso_ok_64:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_64:
    // 0x7c10f: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7c113: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7c116: MOV [R8+4*RSI+0x2c04], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x2c04
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_65
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_65
L_tso_ok_65:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_65:
    // 0x7c11e: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7c121: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7c100

L_fn_0x7b330_loc_0x7c123:
    // 0x7c123: MOV RDX, [RBP+0xfffffc10]
    mov x16, x25
    sub x16, x16, #1008
    ldr x22, [x28, x16]
    // 0x7c12a: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7c131: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7c135: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7c140:
    // 0x7c140: MOV EDI, [R8+4*RSI+0x3004]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x3004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_66
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_66
L_tso_ok_66:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_66:
    // 0x7c148: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_67
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_67
L_tso_ok_67:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_67:
    // 0x7c14f: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7c153: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7c156: MOV [R8+4*RSI+0x3004], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x3004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_68
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_68
L_tso_ok_68:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_68:
    // 0x7c15e: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7c161: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7c140

L_fn_0x7b330_loc_0x7c163:
    // 0x7c163: MOV RDX, [RBP+0xfffffc18]
    mov x16, x25
    sub x16, x16, #1000
    ldr x22, [x28, x16]
    // 0x7c16a: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7c171: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7c175: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7c180:
    // 0x7c180: MOV EDI, [R8+4*RSI+0x3404]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x3404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_69
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_69
L_tso_ok_69:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_69:
    // 0x7c188: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_70
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_70
L_tso_ok_70:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_70:
    // 0x7c18f: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7c193: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7c196: MOV [R8+4*RSI+0x3404], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x3404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_71
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_71
L_tso_ok_71:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_71:
    // 0x7c19e: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7c1a1: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7c180

L_fn_0x7b330_loc_0x7c1a3:
    // 0x7c1a3: MOV RDX, [RBP+0xfffffc20]
    mov x16, x25
    sub x16, x16, #992
    ldr x22, [x28, x16]
    // 0x7c1aa: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7c1b1: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7c1b5: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7c1c0:
    // 0x7c1c0: MOV EDI, [R8+4*RSI+0x3804]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x3804
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_72
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_72
L_tso_ok_72:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_72:
    // 0x7c1c8: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_73
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_73
L_tso_ok_73:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_73:
    // 0x7c1cf: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7c1d3: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7c1d6: MOV [R8+4*RSI+0x3804], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x3804
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_74
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_74
L_tso_ok_74:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_74:
    // 0x7c1de: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7c1e1: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7c1c0

L_fn_0x7b330_loc_0x7c1e3:
    // 0x7c1e3: MOV RDX, [RBP+0xfffffc28]
    mov x16, x25
    sub x16, x16, #984
    ldr x22, [x28, x16]
    // 0x7c1ea: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7c1f1: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7c1f5: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7c200:
    // 0x7c200: MOV EDI, [R8+4*RSI+0x3c04]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x3c04
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_75
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_75
L_tso_ok_75:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_75:
    // 0x7c208: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_76
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_76
L_tso_ok_76:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_76:
    // 0x7c20f: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7c213: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7c216: MOV [R8+4*RSI+0x3c04], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x3c04
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_77
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_77
L_tso_ok_77:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_77:
    // 0x7c21e: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7c221: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7c200

L_fn_0x7b330_loc_0x7c223:
    // 0x7c223: MOV RDX, [RBP+0xfffffc30]
    mov x16, x25
    sub x16, x16, #976
    ldr x22, [x28, x16]
    // 0x7c22a: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7c231: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7c235: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7c240:
    // 0x7c240: MOV EDI, [R8+4*RSI+0x4004]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x4004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_78
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_78
L_tso_ok_78:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_78:
    // 0x7c248: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_79
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_79
L_tso_ok_79:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_79:
    // 0x7c24f: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7c253: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7c256: MOV [R8+4*RSI+0x4004], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x4004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_80
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_80
L_tso_ok_80:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_80:
    // 0x7c25e: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7c261: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7c240

L_fn_0x7b330_loc_0x7c263:
    // 0x7c263: MOV RDX, [RBP+0xfffffc38]
    mov x16, x25
    sub x16, x16, #968
    ldr x22, [x28, x16]
    // 0x7c26a: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7c271: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7c275: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7c280:
    // 0x7c280: MOV EDI, [R8+4*RSI+0x4404]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x4404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_81
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_81
L_tso_ok_81:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_81:
    // 0x7c288: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_82
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_82
L_tso_ok_82:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_82:
    // 0x7c28f: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7c293: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7c296: MOV [R8+4*RSI+0x4404], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x4404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_83
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_83
L_tso_ok_83:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_83:
    // 0x7c29e: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7c2a1: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7c280

L_fn_0x7b330_loc_0x7c2a3:
    // 0x7c2a3: MOV RDX, [RBP+0xfffffc40]
    mov x16, x25
    sub x16, x16, #960
    ldr x22, [x28, x16]
    // 0x7c2aa: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7c2b1: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7c2b5: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7c2c0:
    // 0x7c2c0: MOV EDI, [R8+4*RSI+0x4804]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x4804
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_84
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_84
L_tso_ok_84:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_84:
    // 0x7c2c8: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_85
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_85
L_tso_ok_85:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_85:
    // 0x7c2cf: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7c2d3: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7c2d6: MOV [R8+4*RSI+0x4804], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x4804
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_86
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_86
L_tso_ok_86:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_86:
    // 0x7c2de: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7c2e1: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7c2c0

L_fn_0x7b330_loc_0x7c2e3:
    // 0x7c2e3: MOV RDX, [RBP+0xfffffc48]
    mov x16, x25
    sub x16, x16, #952
    ldr x22, [x28, x16]
    // 0x7c2ea: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7c2f1: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7c2f5: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7c300:
    // 0x7c300: MOV EDI, [R8+4*RSI+0x4c04]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x4c04
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_87
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_87
L_tso_ok_87:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_87:
    // 0x7c308: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_88
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_88
L_tso_ok_88:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_88:
    // 0x7c30f: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7c313: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7c316: MOV [R8+4*RSI+0x4c04], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x4c04
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_89
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_89
L_tso_ok_89:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_89:
    // 0x7c31e: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7c321: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7c300

L_fn_0x7b330_loc_0x7c323:
    // 0x7c323: MOV RDX, [RBP+0xfffffc50]
    mov x16, x25
    sub x16, x16, #944
    ldr x22, [x28, x16]
    // 0x7c32a: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7c331: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7c335: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7c340:
    // 0x7c340: MOV EDI, [R8+4*RSI+0x5004]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x5004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_90
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_90
L_tso_ok_90:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_90:
    // 0x7c348: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_91
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_91
L_tso_ok_91:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_91:
    // 0x7c34f: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7c353: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7c356: MOV [R8+4*RSI+0x5004], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x5004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_92
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_92
L_tso_ok_92:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_92:
    // 0x7c35e: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7c361: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7c340

L_fn_0x7b330_loc_0x7c363:
    // 0x7c363: MOV RDX, [RBP+0xfffffc58]
    mov x16, x25
    sub x16, x16, #936
    ldr x22, [x28, x16]
    // 0x7c36a: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7c371: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7c375: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7c380:
    // 0x7c380: MOV EDI, [R8+4*RSI+0x5404]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x5404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_93
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_93
L_tso_ok_93:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_93:
    // 0x7c388: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_94
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_94
L_tso_ok_94:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_94:
    // 0x7c38f: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7c393: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7c396: MOV [R8+4*RSI+0x5404], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x5404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_95
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_95
L_tso_ok_95:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_95:
    // 0x7c39e: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7c3a1: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7c380

L_fn_0x7b330_loc_0x7c3a3:
    // 0x7c3a3: MOV RDX, [RBP+0xfffffc60]
    mov x16, x25
    sub x16, x16, #928
    ldr x22, [x28, x16]
    // 0x7c3aa: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7c3b1: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7c3b5: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7c3c0:
    // 0x7c3c0: MOV EDI, [R8+4*RSI+0x5804]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x5804
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_96
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_96
L_tso_ok_96:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_96:
    // 0x7c3c8: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_97
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_97
L_tso_ok_97:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_97:
    // 0x7c3cf: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7c3d3: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7c3d6: MOV [R8+4*RSI+0x5804], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x5804
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_98
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_98
L_tso_ok_98:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_98:
    // 0x7c3de: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7c3e1: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7c3c0

L_fn_0x7b330_loc_0x7c3e3:
    // 0x7c3e3: MOV RDX, [RBP+0xfffffc68]
    mov x16, x25
    sub x16, x16, #920
    ldr x22, [x28, x16]
    // 0x7c3ea: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7c3f1: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7c3f5: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7c400:
    // 0x7c400: MOV EDI, [R8+4*RSI+0x5c04]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x5c04
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_99
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_99
L_tso_ok_99:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_99:
    // 0x7c408: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_100
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_100
L_tso_ok_100:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_100:
    // 0x7c40f: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7c413: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7c416: MOV [R8+4*RSI+0x5c04], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x5c04
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_101
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_101
L_tso_ok_101:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_101:
    // 0x7c41e: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7c421: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7c400

L_fn_0x7b330_loc_0x7c423:
    // 0x7c423: MOV RDX, [RBP+0xfffffc70]
    mov x16, x25
    sub x16, x16, #912
    ldr x22, [x28, x16]
    // 0x7c42a: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7c431: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7c435: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7c440:
    // 0x7c440: MOV EDI, [R8+4*RSI+0x6004]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x6004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_102
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_102
L_tso_ok_102:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_102:
    // 0x7c448: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_103
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_103
L_tso_ok_103:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_103:
    // 0x7c44f: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7c453: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7c456: MOV [R8+4*RSI+0x6004], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x6004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_104
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_104
L_tso_ok_104:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_104:
    // 0x7c45e: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7c461: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7c440

L_fn_0x7b330_loc_0x7c463:
    // 0x7c463: MOV RDX, [RBP+0xfffffc78]
    mov x16, x25
    sub x16, x16, #904
    ldr x22, [x28, x16]
    // 0x7c46a: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7c471: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7c475: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7c480:
    // 0x7c480: MOV EDI, [R8+4*RSI+0x6404]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x6404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_105
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_105
L_tso_ok_105:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_105:
    // 0x7c488: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_106
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_106
L_tso_ok_106:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_106:
    // 0x7c48f: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7c493: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7c496: MOV [R8+4*RSI+0x6404], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x6404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_107
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_107
L_tso_ok_107:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_107:
    // 0x7c49e: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7c4a1: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7c480

L_fn_0x7b330_loc_0x7c4a3:
    // 0x7c4a3: MOV RDX, [RBP+0xfffffc80]
    mov x16, x25
    sub x16, x16, #896
    ldr x22, [x28, x16]
    // 0x7c4aa: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7c4b1: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7c4b5: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7c4c0:
    // 0x7c4c0: MOV EDI, [R8+4*RSI+0x6804]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x6804
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_108
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_108
L_tso_ok_108:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_108:
    // 0x7c4c8: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_109
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_109
L_tso_ok_109:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_109:
    // 0x7c4cf: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7c4d3: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7c4d6: MOV [R8+4*RSI+0x6804], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x6804
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_110
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_110
L_tso_ok_110:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_110:
    // 0x7c4de: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7c4e1: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7c4c0

L_fn_0x7b330_loc_0x7c4e3:
    // 0x7c4e3: MOV RDX, [RBP+0xfffffc88]
    mov x16, x25
    sub x16, x16, #888
    ldr x22, [x28, x16]
    // 0x7c4ea: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7c4f1: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7c4f5: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7c500:
    // 0x7c500: MOV EDI, [R8+4*RSI+0x6c04]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x6c04
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_111
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_111
L_tso_ok_111:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_111:
    // 0x7c508: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_112
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_112
L_tso_ok_112:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_112:
    // 0x7c50f: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7c513: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7c516: MOV [R8+4*RSI+0x6c04], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x6c04
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_113
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_113
L_tso_ok_113:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_113:
    // 0x7c51e: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7c521: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7c500

L_fn_0x7b330_loc_0x7c523:
    // 0x7c523: MOV RDX, [RBP+0xfffffc90]
    mov x16, x25
    sub x16, x16, #880
    ldr x22, [x28, x16]
    // 0x7c52a: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7c531: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7c535: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7c540:
    // 0x7c540: MOV EDI, [R8+4*RSI+0x7004]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x7004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_114
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_114
L_tso_ok_114:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_114:
    // 0x7c548: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_115
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_115
L_tso_ok_115:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_115:
    // 0x7c54f: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7c553: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7c556: MOV [R8+4*RSI+0x7004], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x7004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_116
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_116
L_tso_ok_116:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_116:
    // 0x7c55e: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7c561: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7c540

L_fn_0x7b330_loc_0x7c563:
    // 0x7c563: MOV RDX, [RBP+0xfffffc98]
    mov x16, x25
    sub x16, x16, #872
    ldr x22, [x28, x16]
    // 0x7c56a: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7c571: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7c575: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7c580:
    // 0x7c580: MOV EDI, [R8+4*RSI+0x7404]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x7404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_117
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_117
L_tso_ok_117:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_117:
    // 0x7c588: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_118
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_118
L_tso_ok_118:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_118:
    // 0x7c58f: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7c593: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7c596: MOV [R8+4*RSI+0x7404], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x7404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_119
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_119
L_tso_ok_119:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_119:
    // 0x7c59e: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7c5a1: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7c580

L_fn_0x7b330_loc_0x7c5a3:
    // 0x7c5a3: MOV RDX, [RBP+0xfffffca0]
    mov x16, x25
    sub x16, x16, #864
    ldr x22, [x28, x16]
    // 0x7c5aa: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7c5b1: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7c5b5: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7c5c0:
    // 0x7c5c0: MOV EDI, [R8+4*RSI+0x7804]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x7804
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_120
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_120
L_tso_ok_120:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_120:
    // 0x7c5c8: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_121
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_121
L_tso_ok_121:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_121:
    // 0x7c5cf: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7c5d3: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7c5d6: MOV [R8+4*RSI+0x7804], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x7804
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_122
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_122
L_tso_ok_122:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_122:
    // 0x7c5de: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7c5e1: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7c5c0

L_fn_0x7b330_loc_0x7c5e3:
    // 0x7c5e3: MOV RDX, [RBP+0xfffffca8]
    mov x16, x25
    sub x16, x16, #856
    ldr x22, [x28, x16]
    // 0x7c5ea: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7c5f1: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7c5f5: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7c600:
    // 0x7c600: MOV EDI, [R8+4*RSI+0x7c04]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x7c04
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_123
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_123
L_tso_ok_123:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_123:
    // 0x7c608: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_124
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_124
L_tso_ok_124:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_124:
    // 0x7c60f: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7c613: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7c616: MOV [R8+4*RSI+0x7c04], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x7c04
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_125
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_125
L_tso_ok_125:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_125:
    // 0x7c61e: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7c621: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7c600

L_fn_0x7b330_loc_0x7c623:
    // 0x7c623: MOV RDX, [RBP+0xfffffcb0]
    mov x16, x25
    sub x16, x16, #848
    ldr x22, [x28, x16]
    // 0x7c62a: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7c631: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7c635: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7c640:
    // 0x7c640: MOV EDI, [R8+4*RSI+0x8004]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x8004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_126
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_126
L_tso_ok_126:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_126:
    // 0x7c648: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_127
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_127
L_tso_ok_127:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_127:
    // 0x7c64f: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7c653: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7c656: MOV [R8+4*RSI+0x8004], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x8004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_128
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_128
L_tso_ok_128:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_128:
    // 0x7c65e: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7c661: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7c640

L_fn_0x7b330_loc_0x7c663:
    // 0x7c663: MOV RDX, [RBP+0xfffffcb8]
    mov x16, x25
    sub x16, x16, #840
    ldr x22, [x28, x16]
    // 0x7c66a: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7c671: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7c675: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7c680:
    // 0x7c680: MOV EDI, [R8+4*RSI+0x8404]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x8404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_129
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_129
L_tso_ok_129:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_129:
    // 0x7c688: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_130
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_130
L_tso_ok_130:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_130:
    // 0x7c68f: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7c693: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7c696: MOV [R8+4*RSI+0x8404], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x8404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_131
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_131
L_tso_ok_131:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_131:
    // 0x7c69e: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7c6a1: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7c680

L_fn_0x7b330_loc_0x7c6a3:
    // 0x7c6a3: MOV RDX, [RBP+0xfffffcc0]
    mov x16, x25
    sub x16, x16, #832
    ldr x22, [x28, x16]
    // 0x7c6aa: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7c6b1: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7c6b5: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7c6c0:
    // 0x7c6c0: MOV EDI, [R8+4*RSI+0x8804]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x8804
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_132
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_132
L_tso_ok_132:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_132:
    // 0x7c6c8: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_133
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_133
L_tso_ok_133:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_133:
    // 0x7c6cf: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7c6d3: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7c6d6: MOV [R8+4*RSI+0x8804], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x8804
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_134
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_134
L_tso_ok_134:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_134:
    // 0x7c6de: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7c6e1: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7c6c0

L_fn_0x7b330_loc_0x7c6e3:
    // 0x7c6e3: MOV RDX, [RBP+0xfffffcc8]
    mov x16, x25
    sub x16, x16, #824
    ldr x22, [x28, x16]
    // 0x7c6ea: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7c6f1: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7c6f5: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7c700:
    // 0x7c700: MOV EDI, [R8+4*RSI+0x8c04]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x8c04
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_135
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_135
L_tso_ok_135:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_135:
    // 0x7c708: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_136
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_136
L_tso_ok_136:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_136:
    // 0x7c70f: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7c713: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7c716: MOV [R8+4*RSI+0x8c04], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x8c04
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_137
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_137
L_tso_ok_137:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_137:
    // 0x7c71e: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7c721: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7c700

L_fn_0x7b330_loc_0x7c723:
    // 0x7c723: MOV RDX, [RBP+0xfffffcd0]
    mov x16, x25
    sub x16, x16, #816
    ldr x22, [x28, x16]
    // 0x7c72a: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7c731: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7c735: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7c740:
    // 0x7c740: MOV EDI, [R8+4*RSI+0x9004]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x9004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_138
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_138
L_tso_ok_138:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_138:
    // 0x7c748: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_139
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_139
L_tso_ok_139:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_139:
    // 0x7c74f: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7c753: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7c756: MOV [R8+4*RSI+0x9004], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x9004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_140
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_140
L_tso_ok_140:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_140:
    // 0x7c75e: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7c761: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7c740

L_fn_0x7b330_loc_0x7c763:
    // 0x7c763: MOV RDX, [RBP+0xfffffcd8]
    mov x16, x25
    sub x16, x16, #808
    ldr x22, [x28, x16]
    // 0x7c76a: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7c771: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7c775: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7c780:
    // 0x7c780: MOV EDI, [R8+4*RSI+0x9404]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x9404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_141
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_141
L_tso_ok_141:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_141:
    // 0x7c788: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_142
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_142
L_tso_ok_142:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_142:
    // 0x7c78f: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7c793: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7c796: MOV [R8+4*RSI+0x9404], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x9404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_143
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_143
L_tso_ok_143:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_143:
    // 0x7c79e: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7c7a1: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7c780

L_fn_0x7b330_loc_0x7c7a3:
    // 0x7c7a3: MOV RDX, [RBP+0xfffffce0]
    mov x16, x25
    sub x16, x16, #800
    ldr x22, [x28, x16]
    // 0x7c7aa: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7c7b1: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7c7b5: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7c7c0:
    // 0x7c7c0: MOV EDI, [R8+4*RSI+0x9804]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x9804
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_144
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_144
L_tso_ok_144:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_144:
    // 0x7c7c8: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_145
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_145
L_tso_ok_145:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_145:
    // 0x7c7cf: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7c7d3: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7c7d6: MOV [R8+4*RSI+0x9804], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x9804
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_146
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_146
L_tso_ok_146:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_146:
    // 0x7c7de: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7c7e1: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7c7c0

L_fn_0x7b330_loc_0x7c7e3:
    // 0x7c7e3: MOV RDX, [RBP+0xfffffce8]
    mov x16, x25
    sub x16, x16, #792
    ldr x22, [x28, x16]
    // 0x7c7ea: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7c7f1: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7c7f5: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7c800:
    // 0x7c800: MOV EDI, [R8+4*RSI+0x9c04]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x9c04
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_147
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_147
L_tso_ok_147:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_147:
    // 0x7c808: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_148
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_148
L_tso_ok_148:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_148:
    // 0x7c80f: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7c813: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7c816: MOV [R8+4*RSI+0x9c04], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0x9c04
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_149
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_149
L_tso_ok_149:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_149:
    // 0x7c81e: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7c821: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7c800

L_fn_0x7b330_loc_0x7c823:
    // 0x7c823: MOV RDX, [RBP+0xfffffcf0]
    mov x16, x25
    sub x16, x16, #784
    ldr x22, [x28, x16]
    // 0x7c82a: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7c831: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7c835: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7c840:
    // 0x7c840: MOV EDI, [R8+4*RSI+0xa004]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0xa004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_150
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_150
L_tso_ok_150:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_150:
    // 0x7c848: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_151
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_151
L_tso_ok_151:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_151:
    // 0x7c84f: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7c853: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7c856: MOV [R8+4*RSI+0xa004], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0xa004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_152
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_152
L_tso_ok_152:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_152:
    // 0x7c85e: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7c861: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7c840

L_fn_0x7b330_loc_0x7c863:
    // 0x7c863: MOV RDX, [RBP+0xfffffcf8]
    mov x16, x25
    sub x16, x16, #776
    ldr x22, [x28, x16]
    // 0x7c86a: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7c871: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7c875: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7c880:
    // 0x7c880: MOV EDI, [R8+4*RSI+0xa404]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0xa404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_153
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_153
L_tso_ok_153:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_153:
    // 0x7c888: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_154
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_154
L_tso_ok_154:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_154:
    // 0x7c88f: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7c893: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7c896: MOV [R8+4*RSI+0xa404], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0xa404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_155
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_155
L_tso_ok_155:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_155:
    // 0x7c89e: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7c8a1: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7c880

L_fn_0x7b330_loc_0x7c8a3:
    // 0x7c8a3: MOV RDX, [RBP+0xfffffd00]
    mov x16, x25
    sub x16, x16, #768
    ldr x22, [x28, x16]
    // 0x7c8aa: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7c8b1: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7c8b5: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7c8c0:
    // 0x7c8c0: MOV EDI, [R8+4*RSI+0xa804]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0xa804
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_156
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_156
L_tso_ok_156:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_156:
    // 0x7c8c8: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_157
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_157
L_tso_ok_157:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_157:
    // 0x7c8cf: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7c8d3: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7c8d6: MOV [R8+4*RSI+0xa804], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0xa804
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_158
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_158
L_tso_ok_158:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_158:
    // 0x7c8de: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7c8e1: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7c8c0

L_fn_0x7b330_loc_0x7c8e3:
    // 0x7c8e3: MOV RDX, [RBP+0xfffffd08]
    mov x16, x25
    sub x16, x16, #760
    ldr x22, [x28, x16]
    // 0x7c8ea: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7c8f1: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7c8f5: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7c900:
    // 0x7c900: MOV EDI, [R8+4*RSI+0xac04]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0xac04
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_159
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_159
L_tso_ok_159:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_159:
    // 0x7c908: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_160
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_160
L_tso_ok_160:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_160:
    // 0x7c90f: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7c913: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7c916: MOV [R8+4*RSI+0xac04], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0xac04
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_161
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_161
L_tso_ok_161:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_161:
    // 0x7c91e: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7c921: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7c900

L_fn_0x7b330_loc_0x7c923:
    // 0x7c923: MOV RDX, [RBP+0xfffffd10]
    mov x16, x25
    sub x16, x16, #752
    ldr x22, [x28, x16]
    // 0x7c92a: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7c931: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7c935: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7c940:
    // 0x7c940: MOV EDI, [R8+4*RSI+0xb004]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0xb004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_162
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_162
L_tso_ok_162:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_162:
    // 0x7c948: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_163
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_163
L_tso_ok_163:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_163:
    // 0x7c94f: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7c953: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7c956: MOV [R8+4*RSI+0xb004], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0xb004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_164
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_164
L_tso_ok_164:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_164:
    // 0x7c95e: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7c961: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7c940

L_fn_0x7b330_loc_0x7c963:
    // 0x7c963: MOV RDX, [RBP+0xfffffd18]
    mov x16, x25
    sub x16, x16, #744
    ldr x22, [x28, x16]
    // 0x7c96a: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7c971: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7c975: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7c980:
    // 0x7c980: MOV EDI, [R8+4*RSI+0xb404]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0xb404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_165
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_165
L_tso_ok_165:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_165:
    // 0x7c988: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_166
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_166
L_tso_ok_166:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_166:
    // 0x7c98f: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7c993: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7c996: MOV [R8+4*RSI+0xb404], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0xb404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_167
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_167
L_tso_ok_167:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_167:
    // 0x7c99e: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7c9a1: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7c980

L_fn_0x7b330_loc_0x7c9a3:
    // 0x7c9a3: MOV RDX, [RBP+0xfffffd20]
    mov x16, x25
    sub x16, x16, #736
    ldr x22, [x28, x16]
    // 0x7c9aa: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7c9b1: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7c9b5: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7c9c0:
    // 0x7c9c0: MOV EDI, [R8+4*RSI+0xc808]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0xc808
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_168
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_168
L_tso_ok_168:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_168:
    // 0x7c9c8: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_169
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_169
L_tso_ok_169:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_169:
    // 0x7c9cf: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7c9d3: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7c9d6: MOV [R8+4*RSI+0xc808], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0xc808
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_170
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_170
L_tso_ok_170:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_170:
    // 0x7c9de: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7c9e1: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7c9c0

L_fn_0x7b330_loc_0x7c9e3:
    // 0x7c9e3: MOV RDX, [RBP+0xfffffd28]
    mov x16, x25
    sub x16, x16, #728
    ldr x22, [x28, x16]
    // 0x7c9ea: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7c9f1: LEA RDX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov x22, x16
    // 0x7c9f5: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7ca00:
    // 0x7ca00: MOV EDI, [R8+4*RSI+0xcc08]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0xcc08
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_171
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_171
L_tso_ok_171:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_171:
    // 0x7ca08: MOV EBX, [RDX+4*RSI+0x400]
    mov x16, x22
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_172
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_172
L_tso_ok_172:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_172:
    // 0x7ca0f: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7ca13: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7ca16: MOV [R8+4*RSI+0xcc08], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0xcc08
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_173
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_173
L_tso_ok_173:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_173:
    // 0x7ca1e: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7ca21: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7ca00

L_fn_0x7b330_loc_0x7ca23:
    // 0x7ca23: IMUL RSI, RCX, 0xd40c
    movz x3, #0xd40c
    mul x0, x21, x3
    smulh x2, x21, x3
    cmp x2, x0, asr #63
    cset w2, ne
    mov x23, x0
    orr w2, w2, w2, lsl #1
    rmif x2, #0, #3
    // 0x7ca2a: MOV EDX, [R8+0xcc08]
    mov x16, x8
    movz x7, #0xcc08
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_174
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_174
L_tso_ok_174:
    add x6, x28, x16
    ldapr w22, [x6]
L_tso_done_174:
    // 0x7ca31: CMP EDX, [R9+RSI+0xcc08]
    mov x16, x9
    add x16, x16, x23
    movz x7, #0xcc08
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_175
    ldr w16, [x28, x16]
    dmb ishld
    b L_tso_done_175
L_tso_ok_175:
    add x6, x28, x16
    ldapr w16, [x6]
L_tso_done_175:
    cmp w22, w16
    // 0x7ca39: JNE .-3625
    b.ne L_fn_0x7b330_loc_0x7bc16

L_fn_0x7b330_loc_0x7ca3f:
    // 0x7ca3f: MOV RCX, [RBP+0xfffffd30]
    mov x16, x25
    sub x16, x16, #720
    ldr x21, [x28, x16]
    // 0x7ca46: MOV RSI, -0x100
    movz x23, #0xff00, lsl #0
    movk x23, #0xffff, lsl #16
    movk x23, #0xffff, lsl #32
    movk x23, #0xffff, lsl #48
    // 0x7ca4d: LEA RCX, [RAX+RCX]
    mov x16, x19
    add x16, x16, x21
    mov x21, x16
    // 0x7ca51: DATA16 DATA16 DATA16 DATA16 DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7ca60:
    // 0x7ca60: MOV EDI, [R8+4*RSI+0xd00c]
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0xd00c
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_176
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_176
L_tso_ok_176:
    add x6, x28, x16
    ldapr w24, [x6]
L_tso_done_176:
    // 0x7ca68: MOV EBX, [RCX+4*RSI+0x400]
    mov x16, x21
    add x16, x16, x23, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_177
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_177
L_tso_ok_177:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_177:
    // 0x7ca6f: LEA EDI, [RDI+RBX+0xb]
    mov x16, x24
    add x16, x16, x20
    add x16, x16, #11
    mov w24, w16
    // 0x7ca73: SHR EDI, 0x4
    mov w4, w24
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7ca76: MOV [R8+4*RSI+0xd00c], EDI
    mov x16, x8
    add x16, x16, x23, lsl #2
    movz x7, #0xd00c
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_178
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_178
L_tso_ok_178:
    add x6, x28, x16
    stlr w24, [x6]
L_tso_done_178:
    // 0x7ca7e: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7ca81: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7ca60

L_fn_0x7b330_loc_0x7ca83:
    // 0x7ca83: MOV EBX, [RBP+0xfffffe8c]
    mov x16, x25
    sub x16, x16, #372
    ldr w20, [x28, x16]
    // 0x7ca89: CMP EDX, 0x2
    cmp w22, #2
    // 0x7ca8c: JL .+94
    b.lt L_fn_0x7b330_loc_0x7caec

L_fn_0x7b330_loc_0x7ca8e:
    // 0x7ca8e: ADD RAX, [RBP+0xfffffd38]
    mov x16, x25
    sub x16, x16, #712
    ldr x16, [x28, x16]
    adds x19, x19, x16
    // 0x7ca95: MOV RCX, -0x100
    movz x21, #0xff00, lsl #0
    movk x21, #0xffff, lsl #16
    movk x21, #0xffff, lsl #32
    movk x21, #0xffff, lsl #48
    // 0x7ca9c: NOP [RAX]
    nop
    cfinv

L_fn_0x7b330_loc_0x7caa0:
    // 0x7caa0: MOV EDX, [R8+4*RCX+0xd40c]
    mov x16, x8
    add x16, x16, x21, lsl #2
    movz x7, #0xd40c
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_179
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_179
L_tso_ok_179:
    add x6, x28, x16
    ldapr w22, [x6]
L_tso_done_179:
    // 0x7caa8: MOV ESI, [RAX+4*RCX+0x400]
    mov x16, x19
    add x16, x16, x21, lsl #2
    add x16, x16, #1024
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_180
    ldr w23, [x28, x16]
    dmb ishld
    b L_tso_done_180
L_tso_ok_180:
    add x7, x28, x16
    ldapr w23, [x7]
L_tso_done_180:
    // 0x7caaf: LEA EDX, [RDX+RSI+0xb]
    mov x16, x22
    add x16, x16, x23
    add x16, x16, #11
    mov w22, w16
    // 0x7cab3: SHR EDX, 0x4
    mov w4, w22
    lsr x0, x4, #4
    ubfx x2, x4, #3, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w22, w0
    // 0x7cab6: MOV [R8+4*RCX+0xd40c], EDX
    mov x16, x8
    add x16, x16, x21, lsl #2
    movz x7, #0xd40c
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_181
    dmb ish
    str w22, [x28, x16]
    b L_tso_done_181
L_tso_ok_181:
    add x6, x28, x16
    stlr w22, [x6]
L_tso_done_181:
    // 0x7cabe: INC RCX
    cset w2, cs
    adds x21, x21, #1
    rmif x2, #63, #2
    // 0x7cac1: JNE .-35
    cfinv
    b.ne L_fn_0x7b330_loc_0x7caa0

L_fn_0x7b330_loc_0x7cac3:
    // 0x7cac3: JMP .+39
    b L_fn_0x7b330_loc_0x7caec

L_fn_0x7b330_loc_0x7cad0:
    // 0x7cad0: MOV RBX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x20, [x28, x16]
    // 0x7cad4: MOV RDI, RBX
    mov x24, x20
    // 0x7cad7: CALL .+55348
    sub x26, x26, #8
    movz x16, #0xcadc, lsl #0
    movk x16, #0x7, lsl #16
    str x16, [x28, x26]
    bl _fn_0x8a310
    // 0x7cadc: MOV R8, RBX
    mov x8, x20
    // 0x7cadf: MOV R10, [RBP-0x48]
    mov x16, x25
    sub x16, x16, #72
    ldr x10, [x28, x16]
    // 0x7cae3: MOV EBX, [RBP+0xfffffe8c]
    mov x16, x25
    sub x16, x16, #372
    ldr w20, [x28, x16]
    // 0x7cae9: MOV R14, R15
    mov x14, x15

L_fn_0x7b330_loc_0x7caec:
    // 0x7caec: MOV EAX, [R8+0xcc08]
    mov x16, x8
    movz x7, #0xcc08
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_182
    ldr w19, [x28, x16]
    dmb ishld
    b L_tso_done_182
L_tso_ok_182:
    add x6, x28, x16
    ldapr w19, [x6]
L_tso_done_182:
    // 0x7caf3: MOV RDI, R8
    mov x24, x8
    // 0x7caf6: MOV RSI, R10
    mov x23, x10
    // 0x7caf9: MOV [R10+0x6008], EAX
    mov x16, x10
    movz x7, #0x6008
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_183
    dmb ish
    str w19, [x28, x16]
    b L_tso_done_183
L_tso_ok_183:
    add x6, x28, x16
    stlr w19, [x6]
L_tso_done_183:
    // 0x7cb00: CALL .+57483
    sub x26, x26, #8
    movz x16, #0xcb05, lsl #0
    movk x16, #0x7, lsl #16
    str x16, [x28, x26]
    bl _fn_0x8ab90
    // 0x7cb05: TEST EBX, EBX
    tst w20, w20
    // 0x7cb07: JS .+31
    cfinv
    b.mi L_fn_0x7b330_loc_0x7cb28

L_fn_0x7b330_loc_0x7cb09:
    // 0x7cb09: XOR EAX, EAX
    eor w19, w19, w19
    tst w19, w19
    // 0x7cb0b: NOP [RAX+RAX]
    nop
    cfinv

L_fn_0x7b330_loc_0x7cb10:
    // 0x7cb10: CDQE
    sxtw x19, w19
    // 0x7cb12: LEA RCX, [RAX+2*RAX]
    mov x16, x19
    add x16, x16, x19, lsl #1
    mov x21, x16
    // 0x7cb16: INC EAX
    cset w2, cs
    adds w19, w19, #1
    rmif x2, #63, #2
    // 0x7cb18: SHL RCX, 0x4
    lsl x0, x21, #4
    ubfx x2, x21, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x21, x0
    // 0x7cb1c: CMP EAX, EBX
    cmp w19, w20
    // 0x7cb1e: MOV [R14+RCX], 0x7fffffff
    movz w17, #0xffff
    movk w17, #0x7fff, lsl #16
    mov x16, x14
    add x16, x16, x21
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_184
    dmb ish
    str w17, [x28, x16]
    b L_tso_done_184
L_tso_ok_184:
    add x7, x28, x16
    stlr w17, [x7]
L_tso_done_184:
    // 0x7cb26: JLE .-24
    b.le L_fn_0x7b330_loc_0x7cb10

L_fn_0x7b330_loc_0x7cb28:
    // 0x7cb28: MOV RAX, [RBP+0xfffffb60]
    mov x16, x25
    sub x16, x16, #1184
    ldr x19, [x28, x16]
    // 0x7cb2f: MOV RCX, [RBP+0xfffffb68]
    mov x16, x25
    sub x16, x16, #1176
    ldr x21, [x28, x16]
    // 0x7cb36: Prefix(0xc5) Prefix(0xf8) VXORPS X0, X0, X0
    eor v0.16b, v0.16b, v0.16b
    movi v16.16b, #0
    // 0x7cb3a: MOV R9, [RBP+0xfffffea0]
    mov x16, x25
    sub x16, x16, #352
    ldr x9, [x28, x16]
    // 0x7cb41: MOV [RAX], 0x0
    mov w17, #0x0
    mov x16, x19
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_185
    dmb ish
    str w17, [x28, x16]
    b L_tso_done_185
L_tso_ok_185:
    add x7, x28, x16
    stlr w17, [x7]
L_tso_done_185:
    // 0x7cb47: MOV [RCX], 0x8
    mov w17, #0x8
    mov x16, x21
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_186
    dmb ish
    str w17, [x28, x16]
    b L_tso_done_186
L_tso_ok_186:
    add x7, x28, x16
    stlr w17, [x7]
L_tso_done_186:
    // 0x7cb4d: MOV [RCX+0x4], 0x8
    mov w17, #0x8
    mov x16, x21
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_187
    dmb ish
    str w17, [x28, x16]
    b L_tso_done_187
L_tso_ok_187:
    add x7, x28, x16
    stlr w17, [x7]
L_tso_done_187:
    // 0x7cb54: MOV [RCX+0x8], 0x8
    mov w17, #0x8
    mov x16, x21
    add x16, x16, #8
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_188
    dmb ish
    str w17, [x28, x16]
    b L_tso_done_188
L_tso_ok_188:
    add x7, x28, x16
    stlr w17, [x7]
L_tso_done_188:
    // 0x7cb5b: MOV [RCX+0xc], 0x8
    mov w17, #0x8
    mov x16, x21
    add x16, x16, #12
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_189
    dmb ish
    str w17, [x28, x16]
    b L_tso_done_189
L_tso_ok_189:
    add x7, x28, x16
    stlr w17, [x7]
L_tso_done_189:
    // 0x7cb62: MOV [RCX+0x10], 0x8
    mov w17, #0x8
    mov x16, x21
    add x16, x16, #16
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_190
    dmb ish
    str w17, [x28, x16]
    b L_tso_done_190
L_tso_ok_190:
    add x7, x28, x16
    stlr w17, [x7]
L_tso_done_190:
    // 0x7cb69: MOV [RCX+0x14], 0x8
    mov w17, #0x8
    mov x16, x21
    add x16, x16, #20
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_191
    dmb ish
    str w17, [x28, x16]
    b L_tso_done_191
L_tso_ok_191:
    add x7, x28, x16
    stlr w17, [x7]
L_tso_done_191:
    // 0x7cb70: MOV [RCX+0x18], 0x8
    mov w17, #0x8
    mov x16, x21
    add x16, x16, #24
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_192
    dmb ish
    str w17, [x28, x16]
    b L_tso_done_192
L_tso_ok_192:
    add x7, x28, x16
    stlr w17, [x7]
L_tso_done_192:
    // 0x7cb77: Prefix(0xc5) Prefix(0xf8) VMOVUPS [RCX+0x1c], X0
    mov x16, x21
    add x16, x16, #28
    str q0, [x28, x16]
    // 0x7cb7c: MOV RCX, [RBP+0xfffffe38]
    mov x16, x25
    sub x16, x16, #456
    ldr x21, [x28, x16]
    // 0x7cb83: MOV [RBP+0xfffffdb0], 0x0
    mov x17, #0
    mov x16, x25
    sub x16, x16, #592
    str x17, [x28, x16]
    // 0x7cb8e: CMP ECX, R9L
    cmp w21, w9
    // 0x7cb91: JGE .+18280
    b.lt L_fn_0x7b330_skip_192
    b L_fn_0x7b330_loc_0x812ff
L_fn_0x7b330_skip_192:

L_fn_0x7b330_loc_0x7cb97:
    // 0x7cb97: MOV RAX, [RBP+0xfffffe18]
    mov x16, x25
    sub x16, x16, #488
    ldr x19, [x28, x16]
    // 0x7cb9e: MOV RBX, [RBP-0x48]
    mov x16, x25
    sub x16, x16, #72
    ldr x20, [x28, x16]
    // 0x7cba2: MOV R8, R13
    mov x8, x13
    // 0x7cba5: MOV [RBP+0xfffffe88], 0x7fffffff
    movz w17, #0xffff
    movk w17, #0x7fff, lsl #16
    mov x16, x25
    sub x16, x16, #376
    str w17, [x28, x16]
    // 0x7cbaf: MOV [RBP+0xffffff64], -0x1
    movz w17, #0xffff
    movk w17, #0xffff, lsl #16
    mov x16, x25
    sub x16, x16, #156
    str w17, [x28, x16]
    // 0x7cbb9: MOVSXD RDX, EAX
    sxtw x22, w19
    // 0x7cbbc: LEA EAX, [RAX+R13]
    mov x16, x19
    add x16, x16, x13
    mov w19, w16
    // 0x7cbc0: CDQE
    sxtw x19, w19
    // 0x7cbc2: MOV [RBP+0xfffff9b8], RDX
    mov x16, x25
    sub x16, x16, #1608
    str x22, [x28, x16]
    // 0x7cbc9: MOV [RBP+0xfffff9c0], RAX
    mov x16, x25
    sub x16, x16, #1600
    str x19, [x28, x16]
    // 0x7cbd0: MOV RAX, RDX
    mov x19, x22
    // 0x7cbd3: MOV EAX, EDX
    mov w19, w22
    // 0x7cbd5: MOV [RBP+0xfffffb98], RAX
    mov x16, x25
    sub x16, x16, #1128
    str x19, [x28, x16]
    // 0x7cbdc: MOVSXD RAX, [RBP+0xfffffee8]
    mov x16, x25
    sub x16, x16, #280
    ldrsw x19, [x28, x16]
    // 0x7cbe3: MOV [RBP+0xfffff9a0], RAX
    mov x16, x25
    sub x16, x16, #1632
    str x19, [x28, x16]
    // 0x7cbea: LEA EAX, [RAX+0x1]
    mov x16, x19
    add x16, x16, #1
    mov w19, w16
    // 0x7cbed: MOV [RBP+0xfffff9b0], RAX
    mov x16, x25
    sub x16, x16, #1616
    str x19, [x28, x16]
    // 0x7cbf4: XOR EAX, EAX
    eor w19, w19, w19
    tst w19, w19
    // 0x7cbf6: MOV [RBP+0xfffffbb0], RAX
    mov x16, x25
    sub x16, x16, #1104
    str x19, [x28, x16]
    // 0x7cbfd: MOV EAX, ECX
    mov w19, w21
    // 0x7cbff: JMP .+31
    cfinv
    b L_fn_0x7b330_loc_0x7cc20

L_fn_0x7b330_loc_0x7cc01:
    // 0x7cc01: MOV R13L, ESI
    mov w13, w23
    // 0x7cc04: JMP .+11288
    b L_fn_0x7b330_loc_0x7f821

L_fn_0x7b330_loc_0x7cc09:
    // 0x7cc09: MOV EAX, R13L
    mov w19, w13
    // 0x7cc0c: MOV [RBP+0xffffff6c], R13L
    mov x16, x25
    sub x16, x16, #148
    str w13, [x28, x16]
    // 0x7cc13: JMP .+11273
    b L_fn_0x7b330_loc_0x7f821

L_fn_0x7b330_loc_0x7cc20:
    // 0x7cc20: LEA R15L, [RAX+0x180]
    mov x16, x19
    add x16, x16, #384
    mov w15, w16
    // 0x7cc27: MOV RCX, RAX
    mov x21, x19
    // 0x7cc2a: LEA ECX, [RAX+0x1000]
    mov x16, x19
    movz x7, #0x1000
    add x16, x16, x7
    mov w21, w16
    // 0x7cc30: MOV [RBP-0x80], RAX
    mov x16, x25
    sub x16, x16, #128
    str x19, [x28, x16]
    // 0x7cc34: LEA EAX, [R9-0x10]
    mov x16, x9
    sub x16, x16, #16
    mov w19, w16
    // 0x7cc38: MOV R11, RBX
    mov x11, x20
    // 0x7cc3b: CMP R15L, R9L
    cmp w15, w9
    // 0x7cc3e: CMOVG R15L, R9L
    csel w15, w9, w15, gt
    // 0x7cc42: CMP ECX, R9L
    cmp w21, w9
    // 0x7cc45: CMOVG ECX, R9L
    csel w21, w9, w21, gt
    // 0x7cc49: CMP ECX, EAX
    cmp w21, w19
    // 0x7cc4b: CMOVGE ECX, R9L
    csel w21, w9, w21, ge
    // 0x7cc4f: CMP R15L, EAX
    cmp w15, w19
    // 0x7cc52: MOV [RBP+0xfffffdfc], ECX
    mov x16, x25
    sub x16, x16, #516
    str w21, [x28, x16]
    // 0x7cc58: MOV ECX, [RBX+0x6008]
    mov x16, x20
    movz x7, #0x6008
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_194
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_194
L_tso_ok_194:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_194:
    // 0x7cc5e: CMOVGE R15L, R9L
    csel w15, w9, w15, ge
    // 0x7cc62: CMP ECX, 0x1
    cmp w21, #1
    // 0x7cc65: JE .+11045
    b.eq L_fn_0x7b330_loc_0x7f790

L_fn_0x7b330_loc_0x7cc6b:
    // 0x7cc6b: TEST ECX, ECX
    tst w21, w21
    // 0x7cc6d: JNE .+11101
    cfinv
    b.ne L_fn_0x7b330_loc_0x7f7d0

L_fn_0x7b330_loc_0x7cc73:
    // 0x7cc73: MOV ECX, [R11+0x600c]
    mov x16, x11
    movz x7, #0x600c
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_195
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_195
L_tso_ok_195:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_195:
    // 0x7cc7a: MOV EAX, 0x80
    mov w19, #0x80
    // 0x7cc7f: ADD ECX, EAX
    adds w21, w21, w19
    // 0x7cc81: MOV [RBP+0xfffffe44], ECX
    mov x16, x25
    sub x16, x16, #444
    str w21, [x28, x16]
    // 0x7cc87: CMP [RBP-0x74], 0x8
    mov x16, x25
    sub x16, x16, #116
    ldr w17, [x28, x16]
    cmp w17, #8
    // 0x7cc8b: JL .+11033
    b.lt L_fn_0x7b330_loc_0x7f7aa

L_fn_0x7b330_loc_0x7cc91:
    // 0x7cc91: MOV RAX, [RBP-0x80]
    mov x16, x25
    sub x16, x16, #128
    ldr x19, [x28, x16]
    // 0x7cc95: MOV ECX, 0x1
    mov w21, #0x1
    // 0x7cc9a: LEA R10L, [RAX+0x1]
    mov x16, x19
    add x16, x16, #1
    mov w10, w16
    // 0x7cc9e: IMUL R10L, R8L
    smull x0, w10, w8
    cmp x0, w0, sxtw
    cset w2, ne
    mov w10, w0
    orr w2, w2, w2, lsl #1
    rmif x2, #0, #3
    // 0x7cca2: MOV RDX, R10
    mov x22, x10
    // 0x7cca5: DATA16 CS NOP [RAX+RAX]
    nop
    cfinv

L_fn_0x7b330_loc_0x7ccb0:
    // 0x7ccb0: MOV RDI, [RBP-0x38]
    mov x16, x25
    sub x16, x16, #56
    ldr x24, [x28, x16]
    // 0x7ccb4: XOR ESI, ESI
    eor w23, w23, w23
    tst w23, w23
    // 0x7ccb6: CS NOP [RAX+RAX]
    nop
    cfinv

L_fn_0x7b330_loc_0x7ccc0:
    // 0x7ccc0: LEA EAX, [RDX+RSI]
    mov x16, x22
    add x16, x16, x23
    mov w19, w16
    // 0x7ccc3: INC RSI
    cset w2, cs
    adds x23, x23, #1
    rmif x2, #63, #2
    // 0x7ccc6: CDQE
    sxtw x19, w19
    // 0x7ccc8: LEA RAX, [RAX+2*RAX]
    mov x16, x19
    add x16, x16, x19, lsl #1
    mov x19, x16
    // 0x7cccc: SHL RAX, 0x4
    lsl x0, x19, #4
    ubfx x2, x19, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x19, x0
    // 0x7ccd0: CMP RSI, RDI
    cmp x23, x24
    // 0x7ccd3: MOV [R14+RAX], 0x7fffffff
    movz w17, #0xffff
    movk w17, #0x7fff, lsl #16
    mov x16, x14
    add x16, x16, x19
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_196
    dmb ish
    str w17, [x28, x16]
    b L_tso_done_196
L_tso_ok_196:
    add x7, x28, x16
    stlr w17, [x7]
L_tso_done_196:
    // 0x7ccdb: JB .-29
    b.cc L_fn_0x7b330_loc_0x7ccc0

L_fn_0x7b330_loc_0x7ccdd:
    // 0x7ccdd: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7ccdf: ADD RDX, RDI
    adds x22, x22, x24
    // 0x7cce2: CMP ECX, R8L
    cmp w21, w8
    // 0x7cce5: JB .-55
    b.cc L_fn_0x7b330_loc_0x7ccb0

L_fn_0x7b330_loc_0x7cce7:
    // 0x7cce7: MOV RCX, [RBP-0x80]
    mov x16, x25
    sub x16, x16, #128
    ldr x21, [x28, x16]
    // 0x7cceb: MOV RSI, [RBP-0x38]
    mov x16, x25
    sub x16, x16, #56
    ldr x23, [x28, x16]
    // 0x7ccef: MOV EDX, 0x1
    mov w22, #0x1
    // 0x7ccf4: IMUL ECX, R8L
    smull x0, w21, w8
    cmp x0, w0, sxtw
    cset w2, ne
    mov w21, w0
    orr w2, w2, w2, lsl #1
    rmif x2, #0, #3
    // 0x7ccf8: NOP [RAX+RAX]
    nop
    cfinv

L_fn_0x7b330_loc_0x7cd00:
    // 0x7cd00: LEA EAX, [RCX+RDX]
    mov x16, x21
    add x16, x16, x22
    mov w19, w16
    // 0x7cd03: INC RDX
    cset w2, cs
    adds x22, x22, #1
    rmif x2, #63, #2
    // 0x7cd06: CDQE
    sxtw x19, w19
    // 0x7cd08: LEA RAX, [RAX+2*RAX]
    mov x16, x19
    add x16, x16, x19, lsl #1
    mov x19, x16
    // 0x7cd0c: SHL RAX, 0x4
    lsl x0, x19, #4
    ubfx x2, x19, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x19, x0
    // 0x7cd10: CMP RDX, RSI
    cmp x22, x23
    // 0x7cd13: MOV [R14+RAX], 0x7fffffff
    movz w17, #0xffff
    movk w17, #0x7fff, lsl #16
    mov x16, x14
    add x16, x16, x19
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_197
    dmb ish
    str w17, [x28, x16]
    b L_tso_done_197
L_tso_ok_197:
    add x7, x28, x16
    stlr w17, [x7]
L_tso_done_197:
    // 0x7cd1b: JB .-29
    b.cc L_fn_0x7b330_loc_0x7cd00

L_fn_0x7b330_loc_0x7cd1d:
    // 0x7cd1d: MOV RDX, [RBP-0x80]
    mov x16, x25
    sub x16, x16, #128
    ldr x22, [x28, x16]
    // 0x7cd21: MOV EAX, R15L
    mov w19, w15
    // 0x7cd24: SUB EAX, EDX
    subs w19, w19, w22
    // 0x7cd26: MOV R13L, EDX
    mov w13, w22
    // 0x7cd29: MOV [RBP+0xffffff6c], EDX
    mov x16, x25
    sub x16, x16, #148
    str w22, [x28, x16]
    // 0x7cd2f: CMP EAX, R8L
    cmp w19, w8
    // 0x7cd32: MOV EAX, EDX
    mov w19, w22
    // 0x7cd34: JLE .+11014
    b.le L_fn_0x7b330_loc_0x7f840

L_fn_0x7b330_loc_0x7cd3a:
    // 0x7cd3a: MOV RAX, [RBP-0x80]
    mov x16, x25
    sub x16, x16, #128
    ldr x19, [x28, x16]
    // 0x7cd3e: MOV R13, R8
    mov x13, x8
    // 0x7cd41: INC R10L
    cset w2, cs
    adds w10, w10, #1
    rmif x2, #63, #2
    // 0x7cd44: MOV EDI, 0x1
    mov w24, #0x1
    // 0x7cd49: MOV [RBP+0xfffffea0], R9
    mov x16, x25
    sub x16, x16, #352
    str x9, [x28, x16]
    // 0x7cd50: MOV RDX, RAX
    mov x22, x19
    // 0x7cd53: IMUL EAX, R8L
    smull x0, w19, w8
    cmp x0, w0, sxtw
    cset w2, ne
    mov w19, w0
    orr w2, w2, w2, lsl #1
    rmif x2, #0, #3
    // 0x7cd57: MOV ESI, EDX
    mov w23, w22
    // 0x7cd59: CDQE
    sxtw x19, w19
    // 0x7cd5b: LEA RAX, [RAX+2*RAX]
    mov x16, x19
    add x16, x16, x19, lsl #1
    mov x19, x16
    // 0x7cd5f: SHL RAX, 0x4
    lsl x0, x19, #4
    ubfx x2, x19, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x19, x0
    // 0x7cd63: LEA R8, [R14+RAX+0x4]
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #4
    mov x8, x16
    // 0x7cd68: NOP [RAX+RAX]
    nop
    cfinv

L_fn_0x7b330_loc_0x7cd70:
    // 0x7cd70: MOVSXD RAX, ECX
    sxtw x19, w21
    // 0x7cd73: MOVSXD RDX, R10L
    sxtw x22, w10
    // 0x7cd76: LEA RAX, [RAX+2*RAX]
    mov x16, x19
    add x16, x16, x19, lsl #1
    mov x19, x16
    // 0x7cd7a: LEA RDX, [RDX+2*RDX]
    mov x16, x22
    add x16, x16, x22, lsl #1
    mov x22, x16
    // 0x7cd7e: SHL RAX, 0x4
    lsl x0, x19, #4
    ubfx x2, x19, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x19, x0
    // 0x7cd82: SHL RDX, 0x4
    lsl x0, x22, #4
    ubfx x2, x22, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x22, x0
    // 0x7cd86: Prefix(0xc4) Prefix(0xc1) Prefix(0x7c) VMOVUPS Y0, [R14+RAX]
    mov x16, x14
    add x16, x16, x19
    ldr q0, [x28, x16]
    add x16, x16, #16
    ldr q16, [x28, x16]
    // 0x7cd8c: Prefix(0xc4) Prefix(0xc1) Prefix(0x7c) VMOVUPS Y1, [R14+RAX+0x10]
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #16
    ldr q1, [x28, x16]
    add x16, x16, #16
    ldr q17, [x28, x16]
    // 0x7cd93: LEA R9, [R14+RDX]
    mov x16, x14
    add x16, x16, x22
    mov x9, x16
    // 0x7cd97: Prefix(0xc4) Prefix(0xc1) Prefix(0x7c) VMOVUPS [R14+RDX+0x10], Y1
    mov x16, x14
    add x16, x16, x22
    add x16, x16, #16
    str q1, [x28, x16]
    add x16, x16, #16
    str q17, [x28, x16]
    // 0x7cd9e: Prefix(0xc4) Prefix(0xc1) Prefix(0x7c) VMOVUPS [R14+RDX], Y0
    mov x16, x14
    add x16, x16, x22
    str q0, [x28, x16]
    add x16, x16, #16
    str q16, [x28, x16]
    // 0x7cda4: MOV EBX, [R11]
    mov x16, x11
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_198
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_198
L_tso_ok_198:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_198:
    // 0x7cda7: CMP RBX, 0x5
    cmp x20, #5
    // 0x7cdab: JA .+38
    b.hi L_fn_0x7b330_loc_0x7cdd3

L_fn_0x7b330_loc_0x7cdad:
    // 0x7cdad: LEA RDX, [RIP+0x1c87bec]
    movz x16, #0x49a0, lsl #0
    movk x16, #0x1d0, lsl #16
    mov x22, x16
    // 0x7cdb4: MOVSXD R11, [R8]
    mov x16, x8
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_199
    ldrsw x11, [x28, x16]
    dmb ishld
    b L_tso_done_199
L_tso_ok_199:
    add x7, x28, x16
    ldapr w11, [x7]
    sxtw x11, w11
L_tso_done_199:
    // 0x7cdb7: MOVSXD RAX, ESI
    sxtw x19, w23
    // 0x7cdba: MOVSXD RBX, [RDX+4*RBX]
    mov x16, x22
    add x16, x16, x20, lsl #2
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_200
    ldrsw x20, [x28, x16]
    dmb ishld
    b L_tso_done_200
L_tso_ok_200:
    add x7, x28, x16
    ldapr w20, [x7]
    sxtw x20, w20
L_tso_done_200:
    // 0x7cdbe: ADD RBX, RDX
    adds x20, x20, x22
    // 0x7cdc1: JMP RBX
    mov x0, x20
    cfinv
    mrs x17, nzcv
    movz x16, #0xb330, lsl #0
    movk x16, #0x7, lsl #16
    cmp x0, x16
    b.lo L_fn_0x7b330_outside_0x7cdc1
    movz x16, #0x132a, lsl #0
    movk x16, #0x8, lsl #16
    cmp x0, x16
    b.hs L_fn_0x7b330_outside_0x7cdc1
    msr nzcv, x17
    movz x16, #0xcdc3, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7cdc3
    movz x16, #0xcdd7, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7cdd7
    movz x16, #0xcde0, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7cde0
    movz x16, #0xcdf7, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7cdf7
    movz x16, #0xce04, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7ce04
    movz x16, #0xce15, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7ce15
    b L_fn_0x7b330_not_local_0x7cdc1
L_fn_0x7b330_outside_0x7cdc1:
    msr nzcv, x17
L_fn_0x7b330_not_local_0x7cdc1:
    ldr x30, [sp], #16
    b _recomp_indirect_jump

L_fn_0x7b330_loc_0x7cdc3:
    // 0x7cdc3: MOVZX EBX, [R12+RAX]
    mov x16, x12
    add x16, x16, x19
    add x7, x28, x16
    ldaprb w20, [x7]
    // 0x7cdc8: SUB RAX, R11
    subs x19, x19, x11
    // 0x7cdcb: SUB BL, [R12+RAX]
    and w17, w20, #0xff
    mov x16, x12
    add x16, x16, x19
    add x7, x28, x16
    ldaprb w16, [x7]
    lsl w17, w17, #24
    subs w17, w17, w16, lsl #24
    lsr w17, w17, #24
    bfi x20, x17, #0, #8
    // 0x7cdcf: XOR EAX, EAX
    eor w19, w19, w19
    tst w19, w19
    // 0x7cdd1: JMP .+84
    cfinv
    b L_fn_0x7b330_loc_0x7ce27

L_fn_0x7b330_loc_0x7cdd3:
    // 0x7cdd3: XOR EAX, EAX
    eor w19, w19, w19
    tst w19, w19
    // 0x7cdd5: JMP .+98
    cfinv
    b L_fn_0x7b330_loc_0x7ce39

L_fn_0x7b330_loc_0x7cdd7:
    // 0x7cdd7: MOVZX EBX, [R12+RAX]
    mov x16, x12
    add x16, x16, x19
    add x7, x28, x16
    ldaprb w20, [x7]
    // 0x7cddc: XOR EAX, EAX
    eor w19, w19, w19
    tst w19, w19
    // 0x7cdde: JMP .+71
    cfinv
    b L_fn_0x7b330_loc_0x7ce27

L_fn_0x7b330_loc_0x7cde0:
    // 0x7cde0: MOVZX EBX, [R12+RAX]
    mov x16, x12
    add x16, x16, x19
    add x7, x28, x16
    ldaprb w20, [x7]
    // 0x7cde5: SUB RAX, R11
    subs x19, x19, x11
    // 0x7cde8: SUB BL, [R12+RAX]
    and w17, w20, #0xff
    mov x16, x12
    add x16, x16, x19
    add x7, x28, x16
    ldaprb w16, [x7]
    lsl w17, w17, #24
    subs w17, w17, w16, lsl #24
    lsr w17, w17, #24
    bfi x20, x17, #0, #8
    // 0x7cdec: XOR EAX, EAX
    eor w19, w19, w19
    tst w19, w19
    // 0x7cdee: CMP RDI, 0x1
    cmp x24, #1
    // 0x7cdf2: SETNE AL
    cset w16, ne
    bfi x19, x16, #0, #8
    // 0x7cdf5: JMP .+48
    b L_fn_0x7b330_loc_0x7ce27

L_fn_0x7b330_loc_0x7cdf7:
    // 0x7cdf7: MOV RDX, RAX
    mov x22, x19
    // 0x7cdfa: MOVZX EBX, [R12+RAX]
    mov x16, x12
    add x16, x16, x19
    add x7, x28, x16
    ldaprb w20, [x7]
    // 0x7cdff: AND EAX, 0x3
    mov w16, #0x3
    ands w19, w19, w16
    // 0x7ce02: JMP .+28
    cfinv
    b L_fn_0x7b330_loc_0x7ce20

L_fn_0x7b330_loc_0x7ce04:
    // 0x7ce04: MOVZX EBX, [R12+RAX]
    mov x16, x12
    add x16, x16, x19
    add x7, x28, x16
    ldaprb w20, [x7]
    // 0x7ce09: MOVZX EAX, [R12+RAX-0x1]
    mov x16, x12
    add x16, x16, x19
    sub x16, x16, #1
    add x7, x28, x16
    ldaprb w19, [x7]
    // 0x7ce0f: SHR RAX, 0x4
    lsr x0, x19, #4
    ubfx x2, x19, #3, #1
    ubfx x3, x19, #63, #1
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x19, x0
    // 0x7ce13: JMP .+18
    cfinv
    b L_fn_0x7b330_loc_0x7ce27

L_fn_0x7b330_loc_0x7ce15:
    // 0x7ce15: MOV RDX, RAX
    mov x22, x19
    // 0x7ce18: MOVZX EBX, [R12+RAX]
    mov x16, x12
    add x16, x16, x19
    add x7, x28, x16
    ldaprb w20, [x7]
    // 0x7ce1d: AND EAX, 0xf
    mov w16, #0xf
    ands w19, w19, w16
    cfinv

L_fn_0x7b330_loc_0x7ce20:
    // 0x7ce20: SUB RDX, R11
    subs x22, x22, x11
    // 0x7ce23: SUB BL, [R12+RDX]
    and w17, w20, #0xff
    mov x16, x12
    add x16, x16, x22
    add x7, x28, x16
    ldaprb w16, [x7]
    lsl w17, w17, #24
    subs w17, w17, w16, lsl #24
    lsr w17, w17, #24
    bfi x20, x17, #0, #8

L_fn_0x7b330_loc_0x7ce27:
    // 0x7ce27: MOV R11, [RBP-0x48]
    mov x16, x25
    sub x16, x16, #72
    ldr x11, [x28, x16]
    // 0x7ce2b: SHL RAX, 0xa
    lsl x0, x19, #10
    ubfx x2, x19, #54, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x19, x0
    // 0x7ce2f: MOVZX EDX, BL
    uxtb w22, w20
    // 0x7ce32: ADD RAX, R11
    adds x19, x19, x11
    // 0x7ce35: MOV EAX, [RAX+4*RDX+0x4]
    mov x16, x19
    add x16, x16, x22, lsl #2
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_201
    ldr w19, [x28, x16]
    dmb ishld
    b L_tso_done_201
L_tso_ok_201:
    add x7, x28, x16
    ldapr w19, [x7]
L_tso_done_201:
    cfinv

L_fn_0x7b330_loc_0x7ce39:
    // 0x7ce39: ADD [R9], EAX
    mov x16, x9
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_202
    ldr w17, [x28, x16]
    dmb ishld
    b L_tso_done_202
L_tso_ok_202:
    add x7, x28, x16
    ldapr w17, [x7]
L_tso_done_202:
    adds w17, w17, w19
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_203
    dmb ish
    str w17, [x28, x16]
    b L_tso_done_203
L_tso_ok_203:
    add x7, x28, x16
    stlr w17, [x7]
L_tso_done_203:
    // 0x7ce3c: INC RDI
    cset w2, cs
    adds x24, x24, #1
    rmif x2, #63, #2
    // 0x7ce3f: INC ESI
    cset w2, cs
    adds w23, w23, #1
    rmif x2, #63, #2
    // 0x7ce41: MOV EAX, [RBP+0xfffffe68]
    mov x16, x25
    sub x16, x16, #408
    ldr w19, [x28, x16]
    // 0x7ce47: ADD ECX, EAX
    adds w21, w21, w19
    // 0x7ce49: ADD R10L, EAX
    adds w10, w10, w19
    // 0x7ce4c: CMP RDI, [RBP-0x38]
    mov x16, x25
    sub x16, x16, #56
    ldr x16, [x28, x16]
    cmp x24, x16
    // 0x7ce50: JB .-230
    b.cc L_fn_0x7b330_loc_0x7cd70

L_fn_0x7b330_loc_0x7ce56:
    // 0x7ce56: MOV RDX, [RBP+0xfffffe18]
    mov x16, x25
    sub x16, x16, #488
    ldr x22, [x28, x16]
    // 0x7ce5d: MOV RAX, [RBP-0x80]
    mov x16, x25
    sub x16, x16, #128
    ldr x19, [x28, x16]
    // 0x7ce61: MOV RCX, [RBP+0xfffffef0]
    mov x16, x25
    sub x16, x16, #272
    ldr x21, [x28, x16]
    // 0x7ce68: MOV R9, [RBP+0xfffffea0]
    mov x16, x25
    sub x16, x16, #352
    ldr x9, [x28, x16]
    // 0x7ce6f: MOV R8, R13
    mov x8, x13
    // 0x7ce72: LEA EAX, [RAX+RDX]
    mov x16, x19
    add x16, x16, x22
    mov w19, w16
    // 0x7ce75: CDQE
    sxtw x19, w19
    // 0x7ce77: MOV [RCX+4*RAX], EDX
    mov x16, x21
    add x16, x16, x19, lsl #2
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_204
    dmb ish
    str w22, [x28, x16]
    b L_tso_done_204
L_tso_ok_204:
    add x7, x28, x16
    stlr w22, [x7]
L_tso_done_204:
    // 0x7ce7a: CMP R15L, [RBP+0xfffffdfc]
    mov x16, x25
    sub x16, x16, #516
    ldr w16, [x28, x16]
    cmp w15, w16
    // 0x7ce81: JG .+10544
    b.gt L_fn_0x7b330_loc_0x7f7b7

L_fn_0x7b330_loc_0x7ce87:
    // 0x7ce87: MOV RCX, [RBP-0x80]
    mov x16, x25
    sub x16, x16, #128
    ldr x21, [x28, x16]
    // 0x7ce8b: XOR EAX, EAX
    eor w19, w19, w19
    tst w19, w19
    // 0x7ce8d: MOV [RBP+0xfffffea0], R9
    mov x16, x25
    sub x16, x16, #352
    str x9, [x28, x16]
    // 0x7ce94: MOV R13L, ECX
    mov w13, w21
    // 0x7ce97: MOV ESI, ECX
    mov w23, w21
    // 0x7ce99: MOV [RBP+0xffffff6c], ECX
    mov x16, x25
    sub x16, x16, #148
    str w21, [x28, x16]
    // 0x7ce9f: JMP .+236
    cfinv
    b L_fn_0x7b330_loc_0x7cf90

L_fn_0x7b330_loc_0x7cea4:
    // 0x7cea4: MOV RDI, RDX
    mov x24, x22
    // 0x7cea7: MOV RDX, [RCX]
    mov x16, x21
    add x7, x16, #7
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_205
    ldr x22, [x28, x16]
    dmb ishld
    b L_tso_done_205
L_tso_ok_205:
    add x7, x28, x16
    ldapr x22, [x7]
L_tso_done_205:
    // 0x7ceaa: MOV RAX, RDI
    mov x19, x24
    // 0x7cead: XOR RDX, [RDI]
    mov x16, x24
    add x7, x16, #7
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_206
    ldr x16, [x28, x16]
    dmb ishld
    b L_tso_done_206
L_tso_ok_206:
    add x7, x28, x16
    ldapr x16, [x7]
L_tso_done_206:
    eor x22, x22, x16
    tst x22, x22
    // 0x7ceb0: JNE .+51
    cfinv
    b.ne L_fn_0x7b330_loc_0x7cee5

L_fn_0x7b330_loc_0x7ceb2:
    // 0x7ceb2: MOV RAX, [RBP+0xfffffd78]
    mov x16, x25
    sub x16, x16, #648
    ldr x19, [x28, x16]
    // 0x7ceb9: MOV RSI, RCX
    mov x23, x21
    // 0x7cebc: SUB RSI, RDI
    subs x23, x23, x24
    // 0x7cebf: NOP
    nop

L_fn_0x7b330_loc_0x7cec0:
    // 0x7cec0: CMP RAX, [RBP+0xfffffeb0]
    mov x16, x25
    sub x16, x16, #336
    ldr x16, [x28, x16]
    cmp x19, x16
    // 0x7cec7: JA .+169
    b.hi L_fn_0x7b330_loc_0x7cf76

L_fn_0x7b330_loc_0x7cecd:
    // 0x7cecd: MOV RDX, [RAX+RSI]
    mov x16, x19
    add x16, x16, x23
    add x7, x16, #7
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_207
    ldr x22, [x28, x16]
    dmb ishld
    b L_tso_done_207
L_tso_ok_207:
    add x7, x28, x16
    ldapr x22, [x7]
L_tso_done_207:
    // 0x7ced1: XOR RDX, [RAX]
    mov x16, x19
    add x7, x16, #7
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_208
    ldr x16, [x28, x16]
    dmb ishld
    b L_tso_done_208
L_tso_ok_208:
    add x7, x28, x16
    ldapr x16, [x7]
L_tso_done_208:
    eor x22, x22, x16
    tst x22, x22
    // 0x7ced4: LEA RAX, [RAX+0x8]
    mov x16, x19
    add x16, x16, #8
    mov x19, x16
    // 0x7ced8: JE .-26
    cfinv
    b.eq L_fn_0x7b330_loc_0x7cec0

L_fn_0x7b330_loc_0x7ceda:
    // 0x7ceda: MOV RDI, [RBP+0xfffffee0]
    mov x16, x25
    sub x16, x16, #288
    ldr x24, [x28, x16]
    // 0x7cee1: ADD RAX, -0x8
    movz x16, #0xfff8, lsl #0
    movk x16, #0xffff, lsl #16
    movk x16, #0xffff, lsl #32
    movk x16, #0xffff, lsl #48
    adds x19, x19, x16
    cfinv

L_fn_0x7b330_loc_0x7cee5:
    // 0x7cee5: TZCNT RCX, RDX
    mov x0, x22
    rbit x1, x0
    clz x1, x1
    cmp x0, #0
    ccmp x1, #0, #0, ne
    mov x21, x1
    // 0x7ceea: SUB EAX, EDI
    subs w19, w19, w24
    // 0x7ceec: SHR ECX, 0x3
    mov w4, w21
    lsr x0, x4, #3
    ubfx x2, x4, #2, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x7ceef: ADD EAX, ECX
    adds w19, w19, w21
    // 0x7cef1: MOV RDX, [RBP-0x38]
    mov x16, x25
    sub x16, x16, #56
    ldr x22, [x28, x16]
    // 0x7cef5: ADD EAX, 0x4
    adds w19, w19, #4
    // 0x7cef8: CMP EAX, [RBP+0xfffffee8]
    mov x16, x25
    sub x16, x16, #280
    ldr w16, [x28, x16]
    cmp w19, w16
    // 0x7cefe: JL .+2467
    b.lt L_fn_0x7b330_loc_0x7d8a7

L_fn_0x7b330_loc_0x7cf04:
    // 0x7cf04: JMP .+2412
    b L_fn_0x7b330_loc_0x7d875

L_fn_0x7b330_loc_0x7cf09:
    // 0x7cf09: ADD ECX, -0x102
    movz w16, #0xfefe
    movk w16, #0xffff, lsl #16
    adds w21, w21, w16
    // 0x7cf0f: MOV ESI, 0x8a0
    mov w23, #0x8a0
    // 0x7cf14: SHR ECX, 0x6
    mov w4, w21
    lsr x0, x4, #6
    ubfx x2, x4, #5, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x7cf17: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7cf19: LZCNT ECX, ECX
    mov w0, w21
    clz w1, w0
    cmp w0, #0
    ccmp w1, #0, #0, ne
    mov w21, w1
    // 0x7cf1d: SHL ECX, 0x6
    mov w4, w21
    lsl x0, x4, #6
    ubfx x2, x0, #32, #1
    eor x3, x0, x0, lsr #1
    ubfx x3, x3, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x7cf20: SUB ESI, ECX
    subs w23, w23, w21
    // 0x7cf22: ADD ESI, [R11+0x7008]
    mov x16, x11
    movz x7, #0x7008
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_209
    ldr w16, [x28, x16]
    dmb ishld
    b L_tso_done_209
L_tso_ok_209:
    add x6, x28, x16
    ldapr w16, [x6]
L_tso_done_209:
    adds w23, w23, w16
    // 0x7cf29: ADD EDX, [RBP+0xffffff68]
    mov x16, x25
    sub x16, x16, #152
    ldr w16, [x28, x16]
    adds w22, w22, w16
    // 0x7cf2f: ADD EDX, ESI
    adds w22, w22, w23
    // 0x7cf31: CMP EDX, EAX
    cmp w22, w19
    // 0x7cf33: JLE .+973
    b.le L_fn_0x7b330_loc_0x7d306

L_fn_0x7b330_loc_0x7cf39:
    // 0x7cf39: CMP R13L, [RBP-0x4c]
    mov x16, x25
    sub x16, x16, #76
    ldr w16, [x28, x16]
    cmp w13, w16
    // 0x7cf3d: MOV [RBP+0xffffff68], 0x0
    mov w17, #0x0
    mov x16, x25
    sub x16, x16, #152
    str w17, [x28, x16]
    // 0x7cf47: MOV EAX, R13L
    mov w19, w13
    // 0x7cf4a: MOV [RBP+0xffffff6c], R13L
    mov x16, x25
    sub x16, x16, #148
    str w13, [x28, x16]
    // 0x7cf51: JL .+943
    b.lt L_fn_0x7b330_loc_0x7d306

L_fn_0x7b330_loc_0x7cf57:
    // 0x7cf57: JMP .-851
    b L_fn_0x7b330_loc_0x7cc09

L_fn_0x7b330_loc_0x7cf5c:
    // 0x7cf5c: MOV EAX, EDX
    mov w19, w22
    // 0x7cf5e: MOV RDX, [RBP-0x38]
    mov x16, x25
    sub x16, x16, #56
    ldr x22, [x28, x16]
    // 0x7cf62: ADD EAX, 0x4
    adds w19, w19, #4
    // 0x7cf65: CMP EAX, [RBP+0xfffffee8]
    mov x16, x25
    sub x16, x16, #280
    ldr w16, [x28, x16]
    cmp w19, w16
    // 0x7cf6b: JGE .+2308
    b.ge L_fn_0x7b330_loc_0x7d875

L_fn_0x7b330_loc_0x7cf71:
    // 0x7cf71: JMP .+2353
    b L_fn_0x7b330_loc_0x7d8a7

L_fn_0x7b330_loc_0x7cf76:
    // 0x7cf76: MOV RDX, [RBP+0xfffffee0]
    mov x16, x25
    sub x16, x16, #288
    ldr x22, [x28, x16]
    // 0x7cf7d: JMP .+2211
    b L_fn_0x7b330_loc_0x7d825

L_fn_0x7b330_loc_0x7cf90:
    // 0x7cf90: CMP R13L, R9L
    cmp w13, w9
    // 0x7cf93: JE .+10373
    b.eq L_fn_0x7b330_loc_0x7f81e

L_fn_0x7b330_loc_0x7cf99:
    // 0x7cf99: MOV ECX, R13L
    mov w21, w13
    // 0x7cf9c: MOVSXD RSI, R13L
    sxtw x23, w13
    // 0x7cf9f: MOV [RBP-0x4c], R15L
    mov x16, x25
    sub x16, x16, #76
    str w15, [x28, x16]
    // 0x7cfa3: IMUL ECX, R8L
    smull x0, w21, w8
    cmp x0, w0, sxtw
    cset w2, ne
    mov w21, w0
    orr w2, w2, w2, lsl #1
    rmif x2, #0, #3
    // 0x7cfa7: MOV [RBP+0xfffffec0], RSI
    mov x16, x25
    sub x16, x16, #320
    str x23, [x28, x16]
    // 0x7cfae: MOV RDI, RCX
    mov x24, x21
    // 0x7cfb1: MOV [RBP+0xfffff9a8], RCX
    mov x16, x25
    sub x16, x16, #1624
    str x21, [x28, x16]
    // 0x7cfb8: MOVSXD RCX, ECX
    sxtw x21, w21
    // 0x7cfbb: LEA RCX, [RCX+2*RCX]
    mov x16, x21
    add x16, x16, x21, lsl #1
    mov x21, x16
    // 0x7cfbf: SHL RCX, 0x4
    lsl x0, x21, #4
    ubfx x2, x21, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x21, x0
    // 0x7cfc3: ADD RCX, R14
    adds x21, x21, x14
    // 0x7cfc6: CMP [RBP-0x74], 0x7
    mov x16, x25
    sub x16, x16, #116
    ldr w17, [x28, x16]
    cmp w17, #7
    // 0x7cfca: MOV [RBP+0xfffffdd8], RCX
    mov x16, x25
    sub x16, x16, #552
    str x21, [x28, x16]
    // 0x7cfd1: MOV ECX, [R12+RSI]
    mov x16, x12
    add x16, x16, x23
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_210
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_210
L_tso_ok_210:
    add x7, x28, x16
    ldapr w21, [x7]
L_tso_done_210:
    // 0x7cfd5: MOV [RBP+0xfffffe98], RCX
    mov x16, x25
    sub x16, x16, #360
    str x21, [x28, x16]
    // 0x7cfdc: JLE .+238
    b.le L_fn_0x7b330_loc_0x7d0d0

L_fn_0x7b330_loc_0x7cfe2:
    // 0x7cfe2: CMP R13L, R15L
    cmp w13, w15
    // 0x7cfe5: JL .+108
    b.lt L_fn_0x7b330_loc_0x7d053

L_fn_0x7b330_loc_0x7cfe7:
    // 0x7cfe7: MOV RDX, [RBP+0xfffffdd8]
    mov x16, x25
    sub x16, x16, #552
    ldr x22, [x28, x16]
    // 0x7cfee: XOR ECX, ECX
    eor w21, w21, w21
    tst w21, w21
    // 0x7cff0: MOV EBX, 0x7fffffff
    movz w20, #0xffff
    movk w20, #0x7fff, lsl #16
    // 0x7cff5: XOR ESI, ESI
    eor w23, w23, w23
    tst w23, w23
    // 0x7cff7: NOP [RAX+RAX]
    nop
    cfinv

L_fn_0x7b330_loc_0x7d000:
    // 0x7d000: MOV EDI, [RDX]
    mov x16, x22
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_211
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_211
L_tso_ok_211:
    add x7, x28, x16
    ldapr w24, [x7]
L_tso_done_211:
    // 0x7d002: CMP EDI, EBX
    cmp w24, w20
    // 0x7d004: JGE .+51
    b.ge L_fn_0x7b330_loc_0x7d039

L_fn_0x7b330_loc_0x7d006:
    // 0x7d006: CMP [RBP+0xfffffb98], RCX
    mov x16, x25
    sub x16, x16, #1128
    ldr x17, [x28, x16]
    cmp x17, x21
    // 0x7d00d: JNE .+33
    b.ne L_fn_0x7b330_loc_0x7d030

L_fn_0x7b330_loc_0x7d00f:
    // 0x7d00f: MOV RSI, [RBP+0xfffffef0]
    mov x16, x25
    sub x16, x16, #272
    ldr x23, [x28, x16]
    // 0x7d016: MOV RBX, [RBP+0xfffffec0]
    mov x16, x25
    sub x16, x16, #320
    ldr x20, [x28, x16]
    // 0x7d01d: MOV EBX, [RSI+4*RBX]
    mov x16, x23
    add x16, x16, x20, lsl #2
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_212
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_212
L_tso_ok_212:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_212:
    // 0x7d020: JMP .+16
    b L_fn_0x7b330_loc_0x7d032

L_fn_0x7b330_loc_0x7d030:
    // 0x7d030: MOV EBX, ECX
    mov w20, w21

L_fn_0x7b330_loc_0x7d032:
    // 0x7d032: MOV ESI, R13L
    mov w23, w13
    // 0x7d035: SUB ESI, EBX
    subs w23, w23, w20
    // 0x7d037: MOV EBX, EDI
    mov w20, w24

L_fn_0x7b330_loc_0x7d039:
    // 0x7d039: INC RCX
    cset w2, cs
    adds x21, x21, #1
    rmif x2, #63, #2
    // 0x7d03c: ADD RDX, 0x30
    adds x22, x22, #48
    // 0x7d040: CMP RCX, [RBP-0x38]
    mov x16, x25
    sub x16, x16, #56
    ldr x16, [x28, x16]
    cmp x21, x16
    // 0x7d044: JB .-70
    b.cc L_fn_0x7b330_loc_0x7d000

L_fn_0x7b330_loc_0x7d046:
    // 0x7d046: MOV R8, [RBP-0x58]
    mov x16, x25
    sub x16, x16, #88
    ldr x8, [x28, x16]
    // 0x7d04a: CMP ESI, R15L
    cmp w23, w15
    // 0x7d04d: JGE .-1106
    b.ge L_fn_0x7b330_loc_0x7cc01

L_fn_0x7b330_loc_0x7d053:
    // 0x7d053: MOV RCX, [RBP+0xfffff9b8]
    mov x16, x25
    sub x16, x16, #1608
    ldr x21, [x28, x16]
    // 0x7d05a: MOV RSI, [RBP+0xfffffdd8]
    mov x16, x25
    sub x16, x16, #552
    ldr x23, [x28, x16]
    // 0x7d061: LEA RCX, [RCX+2*RCX]
    mov x16, x21
    add x16, x16, x21, lsl #1
    mov x21, x16
    // 0x7d065: SHL RCX, 0x4
    lsl x0, x21, #4
    ubfx x2, x21, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x21, x0
    // 0x7d069: MOV EDX, [RSI+RCX]
    mov x16, x23
    add x16, x16, x21
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_213
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_213
L_tso_ok_213:
    add x7, x28, x16
    ldapr w22, [x7]
L_tso_done_213:
    // 0x7d06c: CMP EDX, 0x7fffffff
    movz w16, #0xffff
    movk w16, #0x7fff, lsl #16
    cmp w22, w16
    // 0x7d072: JE .+648
    b.eq L_fn_0x7b330_loc_0x7d300

L_fn_0x7b330_loc_0x7d078:
    // 0x7d078: MOV EDI, [R11]
    mov x16, x11
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_214
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_214
L_tso_ok_214:
    add x7, x28, x16
    ldapr w24, [x7]
L_tso_done_214:
    // 0x7d07b: ADD RCX, RSI
    adds x21, x21, x23
    // 0x7d07e: CMP RDI, 0x5
    cmp x24, #5
    // 0x7d082: JA .+345
    b.hi L_fn_0x7b330_loc_0x7d1e1

L_fn_0x7b330_loc_0x7d088:
    // 0x7d088: LEA RBX, [RIP+0x1c87941]
    movz x16, #0x49d0, lsl #0
    movk x16, #0x1d0, lsl #16
    mov x20, x16
    // 0x7d08f: MOVSXD RSI, [RCX+0x4]
    mov x16, x21
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_215
    ldrsw x23, [x28, x16]
    dmb ishld
    b L_tso_done_215
L_tso_ok_215:
    add x7, x28, x16
    ldapr w23, [x7]
    sxtw x23, w23
L_tso_done_215:
    // 0x7d093: MOVSXD RDI, [RBX+4*RDI]
    mov x16, x20
    add x16, x16, x24, lsl #2
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_216
    ldrsw x24, [x28, x16]
    dmb ishld
    b L_tso_done_216
L_tso_ok_216:
    add x7, x28, x16
    ldapr w24, [x7]
    sxtw x24, w24
L_tso_done_216:
    // 0x7d097: ADD RDI, RBX
    adds x24, x24, x20
    // 0x7d09a: JMP RDI
    mov x0, x24
    cfinv
    mrs x17, nzcv
    movz x16, #0xb330, lsl #0
    movk x16, #0x7, lsl #16
    cmp x0, x16
    b.lo L_fn_0x7b330_outside_0x7d09a
    movz x16, #0x132a, lsl #0
    movk x16, #0x8, lsl #16
    cmp x0, x16
    b.hs L_fn_0x7b330_outside_0x7d09a
    msr nzcv, x17
    movz x16, #0xd09c, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7d09c
    movz x16, #0xd1e8, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7d1e8
    movz x16, #0xd1f9, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7d1f9
    movz x16, #0xd22a, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7d22a
    movz x16, #0xd24c, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7d24c
    movz x16, #0xd26c, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7d26c
    b L_fn_0x7b330_not_local_0x7d09a
L_fn_0x7b330_outside_0x7d09a:
    msr nzcv, x17
L_fn_0x7b330_not_local_0x7d09a:
    ldr x30, [sp], #16
    b _recomp_indirect_jump

L_fn_0x7b330_loc_0x7d09c:
    // 0x7d09c: MOV RDI, [RBP+0xfffffec0]
    mov x16, x25
    sub x16, x16, #320
    ldr x24, [x28, x16]
    // 0x7d0a3: SUB RDI, RSI
    subs x24, x24, x23
    // 0x7d0a6: MOV SIB, [R12+RDI]
    mov x16, x12
    add x16, x16, x24
    add x7, x28, x16
    ldaprb w16, [x7]
    bfi x23, x16, #0, #8
    // 0x7d0aa: MOV RDI, [RBP+0xfffffe98]
    mov x16, x25
    sub x16, x16, #360
    ldr x24, [x28, x16]
    // 0x7d0b1: MOV EBX, EDI
    mov w20, w24
    // 0x7d0b3: SUB BL, SIB
    and w17, w20, #0xff
    and w16, w23, #0xff
    lsl w17, w17, #24
    subs w17, w17, w16, lsl #24
    lsr w17, w17, #24
    bfi x20, x17, #0, #8
    // 0x7d0b6: MOVZX ESI, BL
    uxtb w23, w20
    // 0x7d0b9: LEA RSI, [R11+4*RSI+0x4]
    mov x16, x11
    add x16, x16, x23, lsl #2
    add x16, x16, #4
    mov x23, x16
    // 0x7d0be: JMP .+472
    b L_fn_0x7b330_loc_0x7d29b

L_fn_0x7b330_loc_0x7d0d0:
    // 0x7d0d0: MOV EDX, [RBP+0xffffff6c]
    mov x16, x25
    sub x16, x16, #148
    ldr w22, [x28, x16]
    // 0x7d0d6: MOV ECX, R13L
    mov w21, w13
    // 0x7d0d9: SUB ECX, EDX
    subs w21, w21, w22
    // 0x7d0db: JE .+543
    b.eq L_fn_0x7b330_loc_0x7d300

L_fn_0x7b330_loc_0x7d0e1:
    // 0x7d0e1: MOV EBX, [R11]
    mov x16, x11
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_217
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_217
L_tso_ok_217:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_217:
    // 0x7d0e4: MOVSXD RDX, EDX
    sxtw x22, w22
    // 0x7d0e7: LEA RDX, [RDX+2*RDX]
    mov x16, x22
    add x16, x16, x22, lsl #1
    mov x22, x16
    // 0x7d0eb: SHL RDX, 0x4
    lsl x0, x22, #4
    ubfx x2, x22, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x22, x0
    // 0x7d0ef: CMP RBX, 0x5
    cmp x20, #5
    // 0x7d0f3: JA .+43
    b.hi L_fn_0x7b330_loc_0x7d120

L_fn_0x7b330_loc_0x7d0f5:
    // 0x7d0f5: LEA R10, [RIP+0x1c878bc]
    movz x16, #0x49b8, lsl #0
    movk x16, #0x1d0, lsl #16
    mov x10, x16
    // 0x7d0fc: MOVSXD R8, [R14+RDX+0x4]
    mov x16, x14
    add x16, x16, x22
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_218
    ldrsw x8, [x28, x16]
    dmb ishld
    b L_tso_done_218
L_tso_ok_218:
    add x7, x28, x16
    ldapr w8, [x7]
    sxtw x8, w8
L_tso_done_218:
    // 0x7d101: LEA ESI, [R13-0x1]
    mov x16, x13
    sub x16, x16, #1
    mov w23, w16
    // 0x7d105: MOVSXD RBX, [R10+4*RBX]
    mov x16, x10
    add x16, x16, x20, lsl #2
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_219
    ldrsw x20, [x28, x16]
    dmb ishld
    b L_tso_done_219
L_tso_ok_219:
    add x7, x28, x16
    ldapr w20, [x7]
    sxtw x20, w20
L_tso_done_219:
    // 0x7d109: MOVSXD RDI, ESI
    sxtw x24, w23
    // 0x7d10c: ADD RBX, R10
    adds x20, x20, x10
    // 0x7d10f: JMP RBX
    mov x0, x20
    cfinv
    mrs x17, nzcv
    movz x16, #0xb330, lsl #0
    movk x16, #0x7, lsl #16
    cmp x0, x16
    b.lo L_fn_0x7b330_outside_0x7d10f
    movz x16, #0x132a, lsl #0
    movk x16, #0x8, lsl #16
    cmp x0, x16
    b.hs L_fn_0x7b330_outside_0x7d10f
    msr nzcv, x17
    movz x16, #0xd111, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7d111
    movz x16, #0xd124, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7d124
    movz x16, #0xd12c, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7d12c
    movz x16, #0xd142, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7d142
    movz x16, #0xd14e, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7d14e
    movz x16, #0xd15e, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7d15e
    b L_fn_0x7b330_not_local_0x7d10f
L_fn_0x7b330_outside_0x7d10f:
    msr nzcv, x17
L_fn_0x7b330_not_local_0x7d10f:
    ldr x30, [sp], #16
    b _recomp_indirect_jump

L_fn_0x7b330_loc_0x7d111:
    // 0x7d111: MOV BL, [R12+RDI]
    mov x16, x12
    add x16, x16, x24
    add x7, x28, x16
    ldaprb w16, [x7]
    bfi x20, x16, #0, #8
    // 0x7d115: SUB RDI, R8
    subs x24, x24, x8
    // 0x7d118: SUB BL, [R12+RDI]
    and w17, w20, #0xff
    mov x16, x12
    add x16, x16, x24
    add x7, x28, x16
    ldaprb w16, [x7]
    lsl w17, w17, #24
    subs w17, w17, w16, lsl #24
    lsr w17, w17, #24
    bfi x20, x17, #0, #8
    // 0x7d11c: XOR EDI, EDI
    eor w24, w24, w24
    tst w24, w24
    // 0x7d11e: JMP .+79
    cfinv
    b L_fn_0x7b330_loc_0x7d16f

L_fn_0x7b330_loc_0x7d120:
    // 0x7d120: XOR ESI, ESI
    eor w23, w23, w23
    tst w23, w23
    // 0x7d122: JMP .+93
    cfinv
    b L_fn_0x7b330_loc_0x7d181

L_fn_0x7b330_loc_0x7d124:
    // 0x7d124: MOV BL, [R12+RDI]
    mov x16, x12
    add x16, x16, x24
    add x7, x28, x16
    ldaprb w16, [x7]
    bfi x20, x16, #0, #8
    // 0x7d128: XOR EDI, EDI
    eor w24, w24, w24
    tst w24, w24
    // 0x7d12a: JMP .+67
    cfinv
    b L_fn_0x7b330_loc_0x7d16f

L_fn_0x7b330_loc_0x7d12c:
    // 0x7d12c: MOV BL, [R12+RDI]
    mov x16, x12
    add x16, x16, x24
    add x7, x28, x16
    ldaprb w16, [x7]
    bfi x20, x16, #0, #8
    // 0x7d130: SUB RDI, R8
    subs x24, x24, x8
    // 0x7d133: SUB BL, [R12+RDI]
    and w17, w20, #0xff
    mov x16, x12
    add x16, x16, x24
    add x7, x28, x16
    ldaprb w16, [x7]
    lsl w17, w17, #24
    subs w17, w17, w16, lsl #24
    lsr w17, w17, #24
    bfi x20, x17, #0, #8
    // 0x7d137: XOR EDI, EDI
    eor w24, w24, w24
    tst w24, w24
    // 0x7d139: CMP ECX, 0x1
    cmp w21, #1
    // 0x7d13c: SETNE DIB
    cset w16, ne
    bfi x24, x16, #0, #8
    // 0x7d140: JMP .+45
    b L_fn_0x7b330_loc_0x7d16f

L_fn_0x7b330_loc_0x7d142:
    // 0x7d142: MOV RSI, RDI
    mov x23, x24
    // 0x7d145: MOV BL, [R12+RDI]
    mov x16, x12
    add x16, x16, x24
    add x7, x28, x16
    ldaprb w16, [x7]
    bfi x20, x16, #0, #8
    // 0x7d149: AND EDI, 0x3
    mov w16, #0x3
    ands w24, w24, w16
    // 0x7d14c: JMP .+26
    cfinv
    b L_fn_0x7b330_loc_0x7d168

L_fn_0x7b330_loc_0x7d14e:
    // 0x7d14e: MOV BL, [R12+RDI]
    mov x16, x12
    add x16, x16, x24
    add x7, x28, x16
    ldaprb w16, [x7]
    bfi x20, x16, #0, #8
    // 0x7d152: MOVZX EDI, [R12+RDI-0x1]
    mov x16, x12
    add x16, x16, x24
    sub x16, x16, #1
    add x7, x28, x16
    ldaprb w24, [x7]
    // 0x7d158: SHR RDI, 0x4
    lsr x0, x24, #4
    ubfx x2, x24, #3, #1
    ubfx x3, x24, #63, #1
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x24, x0
    // 0x7d15c: JMP .+17
    cfinv
    b L_fn_0x7b330_loc_0x7d16f

L_fn_0x7b330_loc_0x7d15e:
    // 0x7d15e: MOV RSI, RDI
    mov x23, x24
    // 0x7d161: MOV BL, [R12+RDI]
    mov x16, x12
    add x16, x16, x24
    add x7, x28, x16
    ldaprb w16, [x7]
    bfi x20, x16, #0, #8
    // 0x7d165: AND EDI, 0xf
    mov w16, #0xf
    ands w24, w24, w16
    cfinv

L_fn_0x7b330_loc_0x7d168:
    // 0x7d168: SUB RSI, R8
    subs x23, x23, x8
    // 0x7d16b: SUB BL, [R12+RSI]
    and w17, w20, #0xff
    mov x16, x12
    add x16, x16, x23
    add x7, x28, x16
    ldaprb w16, [x7]
    lsl w17, w17, #24
    subs w17, w17, w16, lsl #24
    lsr w17, w17, #24
    bfi x20, x17, #0, #8

L_fn_0x7b330_loc_0x7d16f:
    // 0x7d16f: SHL RDI, 0xa
    lsl x0, x24, #10
    ubfx x2, x24, #54, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x24, x0
    // 0x7d173: MOVZX ESI, BL
    uxtb w23, w20
    // 0x7d176: MOV R8, [RBP-0x58]
    mov x16, x25
    sub x16, x16, #88
    ldr x8, [x28, x16]
    // 0x7d17a: ADD RDI, R11
    adds x24, x24, x11
    // 0x7d17d: MOV ESI, [RDI+4*RSI+0x4]
    mov x16, x24
    add x16, x16, x23, lsl #2
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_220
    ldr w23, [x28, x16]
    dmb ishld
    b L_tso_done_220
L_tso_ok_220:
    add x7, x28, x16
    ldapr w23, [x7]
L_tso_done_220:
    cfinv

L_fn_0x7b330_loc_0x7d181:
    // 0x7d181: ADD ESI, EAX
    adds w23, w23, w19
    // 0x7d183: MOV RAX, [RBP+0xfffffec0]
    mov x16, x25
    sub x16, x16, #320
    ldr x19, [x28, x16]
    // 0x7d18a: MOV [RBP+0xffffff68], ESI
    mov x16, x25
    sub x16, x16, #152
    str w23, [x28, x16]
    // 0x7d190: LEA RAX, [RAX+2*RAX]
    mov x16, x19
    add x16, x16, x19, lsl #1
    mov x19, x16
    // 0x7d194: SHL RAX, 0x4
    lsl x0, x19, #4
    ubfx x2, x19, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x19, x0
    // 0x7d198: MOV EAX, [R14+RAX]
    mov x16, x14
    add x16, x16, x19
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_221
    ldr w19, [x28, x16]
    dmb ishld
    b L_tso_done_221
L_tso_ok_221:
    add x7, x28, x16
    ldapr w19, [x7]
L_tso_done_221:
    // 0x7d19c: CMP EAX, 0x7fffffff
    movz w16, #0xffff
    movk w16, #0x7fff, lsl #16
    cmp w19, w16
    // 0x7d1a1: JE .+351
    b.eq L_fn_0x7b330_loc_0x7d306

L_fn_0x7b330_loc_0x7d1a7:
    // 0x7d1a7: MOV EDX, [R14+RDX]
    mov x16, x14
    add x16, x16, x22
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_222
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_222
L_tso_ok_222:
    add x7, x28, x16
    ldapr w22, [x7]
L_tso_done_222:
    // 0x7d1ab: XOR ESI, ESI
    eor w23, w23, w23
    tst w23, w23
    // 0x7d1ad: CMP ECX, 0x3
    cmp w21, #3
    // 0x7d1b0: JL .+26
    b.lt L_fn_0x7b330_loc_0x7d1cc

L_fn_0x7b330_loc_0x7d1b2:
    // 0x7d1b2: LEA ESI, [RCX-0x3]
    mov x16, x21
    sub x16, x16, #3
    mov w23, w16
    // 0x7d1b5: CMP ESI, 0xfe
    cmp w23, #254
    // 0x7d1bb: JG .-696
    b.gt L_fn_0x7b330_loc_0x7cf09

L_fn_0x7b330_loc_0x7d1c1:
    // 0x7d1c1: MOVSXD RCX, ESI
    sxtw x21, w23
    // 0x7d1c4: MOV ESI, [R11+4*RCX+0x6c0c]
    mov x16, x11
    add x16, x16, x21, lsl #2
    movz x7, #0x6c0c
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_223
    ldr w23, [x28, x16]
    dmb ishld
    b L_tso_done_223
L_tso_ok_223:
    add x6, x28, x16
    ldapr w23, [x6]
L_tso_done_223:

L_fn_0x7b330_loc_0x7d1cc:
    // 0x7d1cc: ADD EDX, [RBP+0xffffff68]
    mov x16, x25
    sub x16, x16, #152
    ldr w16, [x28, x16]
    adds w22, w22, w16
    // 0x7d1d2: ADD EDX, ESI
    adds w22, w22, w23
    // 0x7d1d4: CMP EDX, EAX
    cmp w22, w19
    // 0x7d1d6: JG .-675
    b.gt L_fn_0x7b330_loc_0x7cf39

L_fn_0x7b330_loc_0x7d1dc:
    // 0x7d1dc: JMP .+293
    b L_fn_0x7b330_loc_0x7d306

L_fn_0x7b330_loc_0x7d1e1:
    // 0x7d1e1: XOR ESI, ESI
    eor w23, w23, w23
    tst w23, w23
    // 0x7d1e3: JMP .+181
    cfinv
    b L_fn_0x7b330_loc_0x7d29d

L_fn_0x7b330_loc_0x7d1e8:
    // 0x7d1e8: MOVZX ESI, [RBP+0xfffffe98]
    mov x16, x25
    sub x16, x16, #360
    ldrb w23, [x28, x16]
    // 0x7d1ef: LEA RSI, [R11+4*RSI+0x4]
    mov x16, x11
    add x16, x16, x23, lsl #2
    add x16, x16, #4
    mov x23, x16
    // 0x7d1f4: JMP .+162
    b L_fn_0x7b330_loc_0x7d29b

L_fn_0x7b330_loc_0x7d1f9:
    // 0x7d1f9: MOV R8, [RBP+0xfffffec0]
    mov x16, x25
    sub x16, x16, #320
    ldr x8, [x28, x16]
    // 0x7d200: MOV R9, [RBP+0xfffffef0]
    mov x16, x25
    sub x16, x16, #272
    ldr x9, [x28, x16]
    // 0x7d207: MOV RDI, R8
    mov x24, x8
    // 0x7d20a: SUB RDI, RSI
    subs x24, x24, x23
    // 0x7d20d: MOV SIB, [R12+RDI]
    mov x16, x12
    add x16, x16, x24
    add x7, x28, x16
    ldaprb w16, [x7]
    bfi x23, x16, #0, #8
    // 0x7d211: MOV RDI, [RBP+0xfffffe98]
    mov x16, x25
    sub x16, x16, #360
    ldr x24, [x28, x16]
    // 0x7d218: MOV EBX, EDI
    mov w20, w24
    // 0x7d21a: SUB BL, SIB
    and w17, w20, #0xff
    and w16, w23, #0xff
    lsl w17, w17, #24
    subs w17, w17, w16, lsl #24
    lsr w17, w17, #24
    bfi x20, x17, #0, #8
    // 0x7d21d: XOR ESI, ESI
    eor w23, w23, w23
    tst w23, w23
    // 0x7d21f: CMP [R9+4*R8], 0x0
    mov x16, x9
    add x16, x16, x8, lsl #2
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_224
    ldr w17, [x28, x16]
    dmb ishld
    b L_tso_done_224
L_tso_ok_224:
    add x7, x28, x16
    ldapr w17, [x7]
L_tso_done_224:
    cmp w17, #0
    // 0x7d224: SETNE SIB
    cset w16, ne
    bfi x23, x16, #0, #8
    // 0x7d228: JMP .+98
    b L_fn_0x7b330_loc_0x7d28c

L_fn_0x7b330_loc_0x7d22a:
    // 0x7d22a: MOV RDI, [RBP+0xfffffec0]
    mov x16, x25
    sub x16, x16, #320
    ldr x24, [x28, x16]
    // 0x7d231: SUB RDI, RSI
    subs x24, x24, x23
    // 0x7d234: MOV SIB, [R12+RDI]
    mov x16, x12
    add x16, x16, x24
    add x7, x28, x16
    ldaprb w16, [x7]
    bfi x23, x16, #0, #8
    // 0x7d238: MOV RDI, [RBP+0xfffffe98]
    mov x16, x25
    sub x16, x16, #360
    ldr x24, [x28, x16]
    // 0x7d23f: MOV EBX, EDI
    mov w20, w24
    // 0x7d241: SUB BL, SIB
    and w17, w20, #0xff
    and w16, w23, #0xff
    lsl w17, w17, #24
    subs w17, w17, w16, lsl #24
    lsr w17, w17, #24
    bfi x20, x17, #0, #8
    // 0x7d244: MOV ESI, R13L
    mov w23, w13
    // 0x7d247: AND ESI, 0x3
    mov w16, #0x3
    ands w23, w23, w16
    // 0x7d24a: JMP .+64
    cfinv
    b L_fn_0x7b330_loc_0x7d28c

L_fn_0x7b330_loc_0x7d24c:
    // 0x7d24c: MOV RSI, [RBP+0xfffffec0]
    mov x16, x25
    sub x16, x16, #320
    ldr x23, [x28, x16]
    // 0x7d253: MOVZX EDI, [RBP+0xfffffe98]
    mov x16, x25
    sub x16, x16, #360
    ldrb w24, [x28, x16]
    // 0x7d25a: MOVZX ESI, [R12+RSI-0x1]
    mov x16, x12
    add x16, x16, x23
    sub x16, x16, #1
    add x7, x28, x16
    ldaprb w23, [x7]
    // 0x7d260: SHL RSI, 0x6
    lsl x0, x23, #6
    ubfx x2, x23, #58, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x23, x0
    // 0x7d264: AND ESI, 0x3c00
    mov w16, #0x3c00
    ands w23, w23, w16
    // 0x7d26a: JMP .+39
    cfinv
    b L_fn_0x7b330_loc_0x7d293

L_fn_0x7b330_loc_0x7d26c:
    // 0x7d26c: MOV RDI, [RBP+0xfffffec0]
    mov x16, x25
    sub x16, x16, #320
    ldr x24, [x28, x16]
    // 0x7d273: SUB RDI, RSI
    subs x24, x24, x23
    // 0x7d276: MOV SIB, [R12+RDI]
    mov x16, x12
    add x16, x16, x24
    add x7, x28, x16
    ldaprb w16, [x7]
    bfi x23, x16, #0, #8
    // 0x7d27a: MOV RDI, [RBP+0xfffffe98]
    mov x16, x25
    sub x16, x16, #360
    ldr x24, [x28, x16]
    // 0x7d281: MOV EBX, EDI
    mov w20, w24
    // 0x7d283: SUB BL, SIB
    and w17, w20, #0xff
    and w16, w23, #0xff
    lsl w17, w17, #24
    subs w17, w17, w16, lsl #24
    lsr w17, w17, #24
    bfi x20, x17, #0, #8
    // 0x7d286: MOV ESI, R13L
    mov w23, w13
    // 0x7d289: AND ESI, 0xf
    mov w16, #0xf
    ands w23, w23, w16
    cfinv

L_fn_0x7b330_loc_0x7d28c:
    // 0x7d28c: MOVZX EDI, BL
    uxtb w24, w20
    // 0x7d28f: SHL RSI, 0xa
    lsl x0, x23, #10
    ubfx x2, x23, #54, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x23, x0
    cfinv

L_fn_0x7b330_loc_0x7d293:
    // 0x7d293: ADD RSI, R11
    adds x23, x23, x11
    // 0x7d296: LEA RSI, [RSI+4*RDI+0x4]
    mov x16, x23
    add x16, x16, x24, lsl #2
    add x16, x16, #4
    mov x23, x16
    cfinv

L_fn_0x7b330_loc_0x7d29b:
    // 0x7d29b: MOV ESI, [RSI]
    mov x16, x23
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_225
    ldr w23, [x28, x16]
    dmb ishld
    b L_tso_done_225
L_tso_ok_225:
    add x7, x28, x16
    ldapr w23, [x7]
L_tso_done_225:

L_fn_0x7b330_loc_0x7d29d:
    // 0x7d29d: ADD ESI, EDX
    adds w23, w23, w22
    // 0x7d29f: MOV RDX, [RBP+0xfffff9c0]
    mov x16, x25
    sub x16, x16, #1600
    ldr x22, [x28, x16]
    // 0x7d2a6: MOV RDI, [RBP+0xfffffdd8]
    mov x16, x25
    sub x16, x16, #552
    ldr x24, [x28, x16]
    // 0x7d2ad: LEA RDX, [RDX+2*RDX]
    mov x16, x22
    add x16, x16, x22, lsl #1
    mov x22, x16
    // 0x7d2b1: SHL RDX, 0x4
    lsl x0, x22, #4
    ubfx x2, x22, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x22, x0
    // 0x7d2b5: CMP ESI, [RDI+RDX]
    mov x16, x24
    add x16, x16, x22
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_226
    ldr w16, [x28, x16]
    dmb ishld
    b L_tso_done_226
L_tso_ok_226:
    add x7, x28, x16
    ldapr w16, [x7]
L_tso_done_226:
    cmp w23, w16
    // 0x7d2b8: JGE .+70
    b.ge L_fn_0x7b330_loc_0x7d300

L_fn_0x7b330_loc_0x7d2ba:
    // 0x7d2ba: Prefix(0xc5) Prefix(0xfc) VMOVUPS Y0, [RCX]
    mov x16, x21
    ldr q0, [x28, x16]
    add x16, x16, #16
    ldr q16, [x28, x16]
    // 0x7d2be: Prefix(0xc5) Prefix(0xfc) VMOVUPS Y1, [RCX+0x10]
    mov x16, x21
    add x16, x16, #16
    ldr q1, [x28, x16]
    add x16, x16, #16
    ldr q17, [x28, x16]
    // 0x7d2c3: MOV RCX, [RBP+0xfffffef0]
    mov x16, x25
    sub x16, x16, #272
    ldr x21, [x28, x16]
    // 0x7d2ca: ADD RDX, RDI
    adds x22, x22, x24
    // 0x7d2cd: MOV RDI, RCX
    mov x24, x21
    // 0x7d2d0: MOV RCX, [RBP+0xfffffec0]
    mov x16, x25
    sub x16, x16, #320
    ldr x21, [x28, x16]
    // 0x7d2d7: Prefix(0xc5) Prefix(0xfc) VMOVUPS [RDX], Y0
    mov x16, x22
    str q0, [x28, x16]
    add x16, x16, #16
    str q16, [x28, x16]
    // 0x7d2db: Prefix(0xc5) Prefix(0xfc) VMOVUPS [RDX+0x10], Y1
    mov x16, x22
    add x16, x16, #16
    str q1, [x28, x16]
    add x16, x16, #16
    str q17, [x28, x16]
    // 0x7d2e0: MOV [RDX], ESI
    mov x16, x22
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_227
    dmb ish
    str w23, [x28, x16]
    b L_tso_done_227
L_tso_ok_227:
    add x7, x28, x16
    stlr w23, [x7]
L_tso_done_227:
    // 0x7d2e2: LEA EDX, [R13+0x1]
    mov x16, x13
    add x16, x16, #1
    mov w22, w16
    // 0x7d2e6: MOVSXD RDX, EDX
    sxtw x22, w22
    // 0x7d2e9: MOV ECX, [RDI+4*RCX]
    mov x16, x24
    add x16, x16, x21, lsl #2
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_228
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_228
L_tso_ok_228:
    add x7, x28, x16
    ldapr w21, [x7]
L_tso_done_228:
    // 0x7d2ec: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7d2ee: MOV [RDI+4*RDX], ECX
    mov x16, x24
    add x16, x16, x22, lsl #2
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_229
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_229
L_tso_ok_229:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_229:
    // 0x7d2f1: DATA16 DATA16 DATA16 DATA16 DATA16 CS NOP [RAX+RAX]
    nop
    cfinv

L_fn_0x7b330_loc_0x7d300:
    // 0x7d300: MOV [RBP+0xffffff68], EAX
    mov x16, x25
    sub x16, x16, #152
    str w19, [x28, x16]

L_fn_0x7b330_loc_0x7d306:
    // 0x7d306: MOV RAX, [RBP+0xfffffec0]
    mov x16, x25
    sub x16, x16, #320
    ldr x19, [x28, x16]
    // 0x7d30d: XOR EBX, EBX
    eor w20, w20, w20
    tst w20, w20
    // 0x7d30f: LEA R15, [R12+RAX]
    mov x16, x12
    add x16, x16, x19
    mov x15, x16
    // 0x7d313: MOV RAX, [RBP+0xfffffed8]
    mov x16, x25
    sub x16, x16, #296
    ldr x19, [x28, x16]
    // 0x7d31a: MOV R8, R15
    mov x8, x15
    // 0x7d31d: SUB R8, [RBP+0xfffffde0]
    mov x16, x25
    sub x16, x16, #544
    ldr x16, [x28, x16]
    subs x8, x8, x16
    // 0x7d324: MOV R9L, EAX
    mov w9, w19
    // 0x7d327: LEA RAX, [R15+0x4]
    mov x16, x15
    add x16, x16, #4
    mov x19, x16
    // 0x7d32b: MOV [RBP+0xfffffee0], RAX
    mov x16, x25
    sub x16, x16, #288
    str x19, [x28, x16]
    // 0x7d332: LEA RAX, [R15+0xc]
    mov x16, x15
    add x16, x16, #12
    mov x19, x16
    // 0x7d336: SUB R9L, R15L
    subs w9, w9, w15
    // 0x7d339: MOV [RBP+0xfffffd78], RAX
    mov x16, x25
    sub x16, x16, #648
    str x19, [x28, x16]
    // 0x7d340: XOR EAX, EAX
    eor w19, w19, w19
    tst w19, w19
    // 0x7d342: MOV [RBP+0xfffffe78], RAX
    mov x16, x25
    sub x16, x16, #392
    str x19, [x28, x16]
    // 0x7d349: JMP .+242
    cfinv
    b L_fn_0x7b330_loc_0x7d440

L_fn_0x7b330_loc_0x7d34e:
    // 0x7d34e: ADD ESI, 0x8
    adds w23, w23, #8
    // 0x7d351: MOV ECX, 0x1c
    mov w21, #0x1c
    // 0x7d356: LZCNT EAX, ESI
    mov w0, w23
    clz w1, w0
    cmp w0, #0
    ccmp w1, #0, #0, ne
    mov w19, w1
    // 0x7d35a: SUB ECX, EAX
    subs w21, w21, w19
    // 0x7d35c: SHR ESI, CL
    and w1, w21, #31
    mov w4, w23
    lsr x0, x4, x1
    cbz w1, L_shift_0x7d35c_229
    sub x5, x1, #1
    lsr x2, x4, x5
    and x2, x2, #1
    ubfx x3, x4, #31, #1
    eor x2, x2, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
L_shift_0x7d35c_229:
    mov w23, w0
    // 0x7d35e: SHL ECX, 0x3
    mov w4, w21
    lsl x0, x4, #3
    ubfx x2, x0, #32, #1
    eor x3, x0, x0, lsr #1
    ubfx x3, x3, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x7d361: XOR ESI, 0x8
    mov w16, #0x8
    eor w23, w23, w16
    tst w23, w23
    // 0x7d364: OR ECX, ESI
    orr w21, w21, w23
    tst w21, w21
    // 0x7d366: MOVZX EAX, CL
    uxtb w19, w21
    // 0x7d369: SHL ECX, 0x2
    mov w4, w21
    lsl x0, x4, #2
    ubfx x2, x0, #32, #1
    eor x3, x0, x0, lsr #1
    ubfx x3, x3, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x7d36c: AND ECX, 0x3e0
    mov w16, #0x3e0
    ands w21, w21, w16
    // 0x7d372: ADD ECX, [R11+4*RAX+0x600c]
    mov x16, x11
    add x16, x16, x19, lsl #2
    movz x7, #0x600c
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_231
    ldr w16, [x28, x16]
    dmb ishld
    b L_tso_done_231
L_tso_ok_231:
    add x6, x28, x16
    ldapr w16, [x6]
L_tso_done_231:
    adds w21, w21, w16
    // 0x7d37a: JMP .+130
    cfinv
    b L_fn_0x7b330_loc_0x7d401

L_fn_0x7b330_loc_0x7d37f:
    // 0x7d37f: MOV EAX, ESI
    mov w19, w23
    // 0x7d381: XOR EDX, EDX
    eor w22, w22, w22
    tst w22, w22
    // 0x7d383: DIV ECX
    udiv w16, w19, w21
    msub w22, w16, w21, w19
    mov w19, w16
    // 0x7d385: MOV ECX, 0x1c
    mov w21, #0x1c
    // 0x7d38a: MOVZX EDX, DL
    uxtb w22, w22
    // 0x7d38d: MOV EDX, [R11+4*RDX+0x640c]
    mov x16, x11
    add x16, x16, x22, lsl #2
    movz x7, #0x640c
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_232
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_232
L_tso_ok_232:
    add x6, x28, x16
    ldapr w22, [x6]
L_tso_done_232:
    // 0x7d395: ADD EAX, 0x8
    adds w19, w19, #8
    // 0x7d398: LZCNT ESI, EAX
    mov w0, w19
    clz w1, w0
    cmp w0, #0
    ccmp w1, #0, #0, ne
    mov w23, w1
    // 0x7d39c: SUB ECX, ESI
    subs w21, w21, w23
    // 0x7d39e: SHR EAX, CL
    and w1, w21, #31
    mov w4, w19
    lsr x0, x4, x1
    cbz w1, L_shift_0x7d39e_232
    sub x5, x1, #1
    lsr x2, x4, x5
    and x2, x2, #1
    ubfx x3, x4, #31, #1
    eor x2, x2, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
L_shift_0x7d39e_232:
    mov w19, w0
    // 0x7d3a0: SHL ECX, 0x3
    mov w4, w21
    lsl x0, x4, #3
    ubfx x2, x0, #32, #1
    eor x3, x0, x0, lsr #1
    ubfx x3, x3, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x7d3a3: XOR EAX, 0x8
    mov w16, #0x8
    eor w19, w19, w16
    tst w19, w19
    // 0x7d3a6: OR ECX, EAX
    orr w21, w21, w19
    tst w21, w21
    // 0x7d3a8: MOVZX EAX, CL
    uxtb w19, w21
    // 0x7d3ab: AND ECX, 0xf8
    mov w16, #0xf8
    ands w21, w21, w16
    // 0x7d3b1: ADD EDX, [R11+4*RAX+0x600c]
    mov x16, x11
    add x16, x16, x19, lsl #2
    movz x7, #0x600c
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_234
    ldr w16, [x28, x16]
    dmb ishld
    b L_tso_done_234
L_tso_ok_234:
    add x6, x28, x16
    ldapr w16, [x6]
L_tso_done_234:
    adds w22, w22, w16
    // 0x7d3b9: LEA ECX, [RDX+4*RCX]
    mov x16, x22
    add x16, x16, x21, lsl #2
    mov w21, w16
    // 0x7d3bc: JMP .+63
    cfinv
    b L_fn_0x7b330_loc_0x7d3fd

L_fn_0x7b330_loc_0x7d3be:
    // 0x7d3be: LEA EAX, [RSI+0xff810100]
    mov x16, x23
    movz x7, #0x100, lsl #0
    movk x7, #0xff81, lsl #16
    movk x7, #0xffff, lsl #32
    movk x7, #0xffff, lsl #48
    add x16, x16, x7
    mov w19, w16
    // 0x7d3c4: LZCNT EAX, EAX
    mov w0, w19
    clz w1, w0
    cmp w0, #0
    ccmp w1, #0, #0, ne
    mov w19, w1
    // 0x7d3c8: OR AL, 0xf0
    and w17, w19, #0xff
    mov w16, #0xf0
    lsl w17, w17, #24
    orr w17, w17, w16, lsl #24
    tst w17, w17
    lsr w17, w17, #24
    bfi x19, x17, #0, #8
    // 0x7d3ca: XOR AL, 0xf
    and w17, w19, #0xff
    mov w16, #0xf
    lsl w17, w17, #24
    eor w17, w17, w16, lsl #24
    tst w17, w17
    lsr w17, w17, #24
    bfi x19, x17, #0, #8
    // 0x7d3cc: CMP AL, 0xef
    and w17, w19, #0xff
    mov w16, #0xef
    lsl w17, w17, #24
    subs w17, w17, w16, lsl #24
    // 0x7d3ce: JA .+937
    b.hi L_fn_0x7b330_loc_0x7d77d

L_fn_0x7b330_loc_0x7d3d4:
    // 0x7d3d4: MOV ECX, EAX
    mov w21, w19
    // 0x7d3d6: SHR CL, 0x4
    and w17, w21, #0xff
    lsr x0, x17, #4
    ubfx x2, x17, #3, #1
    ubfx x3, x17, #7, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #24
    rmif x2, #0, #3
    bfi x21, x0, #0, #8
    // 0x7d3d9: ADD CL, 0x4
    and w17, w21, #0xff
    mov w16, #0x4
    lsl w17, w17, #24
    adds w17, w17, w16, lsl #24
    lsr w17, w17, #24
    bfi x21, x17, #0, #8
    // 0x7d3dc: MOVZX ECX, CL
    uxtb w21, w21
    cfinv

L_fn_0x7b330_loc_0x7d3df:
    // 0x7d3df: MOVZX EAX, AL
    uxtb w19, w19
    // 0x7d3e2: SHL ECX, 0x5
    mov w4, w21
    lsl x0, x4, #5
    ubfx x2, x0, #32, #1
    eor x3, x0, x0, lsr #1
    ubfx x3, x3, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x7d3e5: CMP ESI, 0x7fff07
    movz w16, #0xff07
    movk w16, #0x7f, lsl #16
    cmp w23, w16
    // 0x7d3eb: MOV EAX, [R11+4*RAX+0x600c]
    mov x16, x11
    add x16, x16, x19, lsl #2
    movz x7, #0x600c
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_235
    ldr w19, [x28, x16]
    dmb ishld
    b L_tso_done_235
L_tso_ok_235:
    add x6, x28, x16
    ldapr w19, [x6]
L_tso_done_235:
    // 0x7d3f3: LEA EDX, [RAX+RCX]
    mov x16, x19
    add x16, x16, x21
    mov w22, w16
    // 0x7d3f6: LEA ECX, [RAX+RCX+0xc]
    mov x16, x19
    add x16, x16, x21
    add x16, x16, #12
    mov w21, w16
    // 0x7d3fa: CMOVLE ECX, EDX
    csel w21, w22, w21, le

L_fn_0x7b330_loc_0x7d3fd:
    // 0x7d3fd: MOV RDX, [RBP-0x38]
    mov x16, x25
    sub x16, x16, #56
    ldr x22, [x28, x16]

L_fn_0x7b330_loc_0x7d401:
    // 0x7d401: MOV [RBP+4*RDI+0xfffff920], ECX
    mov x16, x25
    add x16, x16, x24, lsl #2
    sub x16, x16, #1760
    str w21, [x28, x16]
    // 0x7d408: INC EDI
    cset w2, cs
    adds w24, w24, #1
    rmif x2, #63, #2
    // 0x7d40a: MOV [RBP+0xfffffe78], RDI
    mov x16, x25
    sub x16, x16, #392
    str x24, [x28, x16]
    // 0x7d411: INC EBX
    cset w2, cs
    adds w20, w20, #1
    rmif x2, #63, #2
    // 0x7d413: CMP EBX, 0x4
    cmp w20, #4
    // 0x7d416: JB .+40
    b.cc L_fn_0x7b330_loc_0x7d440

L_fn_0x7b330_loc_0x7d418:
    // 0x7d418: JMP .+910
    b L_fn_0x7b330_loc_0x7d7ab

L_fn_0x7b330_loc_0x7d41d:
    // 0x7d41d: CMP EAX, 0x5
    cmp w19, #5
    // 0x7d420: JL .+890
    b.lt L_fn_0x7b330_loc_0x7d7a0

L_fn_0x7b330_loc_0x7d426:
    // 0x7d426: JMP .+754
    b L_fn_0x7b330_loc_0x7d71d

L_fn_0x7b330_loc_0x7d42b:
    // 0x7d42b: MOV RDX, [RBP+0xfffffee0]
    mov x16, x25
    sub x16, x16, #288
    ldr x22, [x28, x16]
    // 0x7d432: JMP .+475
    b L_fn_0x7b330_loc_0x7d612

L_fn_0x7b330_loc_0x7d440:
    // 0x7d440: MOV RDX, [RBP+0xfffffec0]
    mov x16, x25
    sub x16, x16, #320
    ldr x22, [x28, x16]
    // 0x7d447: MOVSXD RCX, EBX
    sxtw x21, w20
    // 0x7d44a: SHL RDX, 0x5
    lsl x0, x22, #5
    ubfx x2, x22, #59, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x22, x0
    // 0x7d44e: ADD RDX, [RBP+0xfffffdd0]
    mov x16, x25
    sub x16, x16, #560
    ldr x16, [x28, x16]
    adds x22, x22, x16
    // 0x7d455: MOV EAX, [RDX+8*RCX]
    mov x16, x22
    add x16, x16, x21, lsl #3
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_236
    ldr w19, [x28, x16]
    dmb ishld
    b L_tso_done_236
L_tso_ok_236:
    add x7, x28, x16
    ldapr w19, [x7]
L_tso_done_236:
    // 0x7d458: CMP EAX, [RBP+0xfffffee8]
    mov x16, x25
    sub x16, x16, #280
    ldr w16, [x28, x16]
    cmp w19, w16
    // 0x7d45e: JL .+908
    b.lt L_fn_0x7b330_loc_0x7d7f0

L_fn_0x7b330_loc_0x7d464:
    // 0x7d464: MOV ESI, [RDX+8*RCX+0x4]
    mov x16, x22
    add x16, x16, x21, lsl #3
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_237
    ldr w23, [x28, x16]
    dmb ishld
    b L_tso_done_237
L_tso_ok_237:
    add x7, x28, x16
    ldapr w23, [x7]
L_tso_done_237:
    // 0x7d468: CMP EAX, R9L
    cmp w19, w9
    // 0x7d46b: CMOVG EAX, R9L
    csel w19, w9, w19, gt
    // 0x7d46f: CMP ESI, [RBP+0xfffffd64]
    mov x16, x25
    sub x16, x16, #668
    ldr w16, [x28, x16]
    cmp w23, w16
    // 0x7d475: JAE .+73
    b.cs L_fn_0x7b330_loc_0x7d4c0

L_fn_0x7b330_loc_0x7d477:
    // 0x7d477: CMP ESI, 0x7
    cmp w23, #7
    // 0x7d47a: JA .+576
    b.hi L_fn_0x7b330_loc_0x7d6c0

L_fn_0x7b330_loc_0x7d480:
    // 0x7d480: CMP [RBP+0xfffffe10], 0x1
    mov x16, x25
    sub x16, x16, #496
    ldr w17, [x28, x16]
    cmp w17, #1
    // 0x7d487: JNE .+13
    b.ne L_fn_0x7b330_loc_0x7d496

L_fn_0x7b330_loc_0x7d489:
    // 0x7d489: CMP EAX, ESI
    cmp w19, w23
    // 0x7d48b: CMOVG EAX, ESI
    csel w19, w23, w19, gt
    // 0x7d48e: CMP EAX, [RBP+0xfffffee8]
    mov x16, x25
    sub x16, x16, #280
    ldr w16, [x28, x16]
    cmp w19, w16
    // 0x7d494: JGE .+62
    b.ge L_fn_0x7b330_loc_0x7d4d4

L_fn_0x7b330_loc_0x7d496:
    // 0x7d496: MOV RDX, [RBP-0x38]
    mov x16, x25
    sub x16, x16, #56
    ldr x22, [x28, x16]
    // 0x7d49a: LEA RAX, [RIP+0x1c87cef]
    movz x16, #0x5190, lsl #0
    movk x16, #0x1d0, lsl #16
    mov x19, x16
    // 0x7d4a1: MOV ESI, [RAX+4*RSI]
    mov x16, x19
    add x16, x16, x23, lsl #2
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_238
    ldr w23, [x28, x16]
    dmb ishld
    b L_tso_done_238
L_tso_ok_238:
    add x7, x28, x16
    ldapr w23, [x7]
L_tso_done_238:
    // 0x7d4a4: CMP R8, RSI
    cmp x8, x23
    // 0x7d4a7: JGE .+311
    b.ge L_fn_0x7b330_loc_0x7d5e4

L_fn_0x7b330_loc_0x7d4ad:
    // 0x7d4ad: JMP .+750
    b L_fn_0x7b330_loc_0x7d7a0

L_fn_0x7b330_loc_0x7d4c0:
    // 0x7d4c0: MOV RDX, [RBP-0x38]
    mov x16, x25
    sub x16, x16, #56
    ldr x22, [x28, x16]
    // 0x7d4c4: INC EBX
    cset w2, cs
    adds w20, w20, #1
    rmif x2, #63, #2
    // 0x7d4c6: CMP EBX, 0x4
    cmp w20, #4
    // 0x7d4c9: JB .-143
    b.cc L_fn_0x7b330_loc_0x7d440

L_fn_0x7b330_loc_0x7d4cf:
    // 0x7d4cf: JMP .+727
    b L_fn_0x7b330_loc_0x7d7ab

L_fn_0x7b330_loc_0x7d4d4:
    // 0x7d4d4: MOV RCX, [RBP+0xfffffe78]
    mov x16, x25
    sub x16, x16, #392
    ldr x21, [x28, x16]
    // 0x7d4db: MOVSXD RCX, ECX
    sxtw x21, w21
    // 0x7d4de: MOV [RBP+8*RCX+0xfffff950], EAX
    mov x16, x25
    add x16, x16, x21, lsl #3
    sub x16, x16, #1712
    str w19, [x28, x16]
    // 0x7d4e5: MOV [RBP+8*RCX+0xfffff954], ESI
    mov x16, x25
    add x16, x16, x21, lsl #3
    sub x16, x16, #1708
    str w23, [x28, x16]
    // 0x7d4ec: MOV R10, RCX
    mov x10, x21
    // 0x7d4ef: MOV ECX, [R11+0x6008]
    mov x16, x11
    movz x7, #0x6008
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_239
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_239
L_tso_ok_239:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_239:
    // 0x7d4f6: CMP ECX, 0x1
    cmp w21, #1
    // 0x7d4f9: JE .+55
    b.eq L_fn_0x7b330_loc_0x7d532

L_fn_0x7b330_loc_0x7d4fb:
    // 0x7d4fb: TEST ECX, ECX
    tst w21, w21
    // 0x7d4fd: JNE .+99
    cfinv
    b.ne L_fn_0x7b330_loc_0x7d562

L_fn_0x7b330_loc_0x7d4ff:
    // 0x7d4ff: MOV ECX, ESI
    mov w21, w23
    // 0x7d501: MOV EAX, 0x70
    mov w19, #0x70
    // 0x7d506: ADD ECX, 0xf8
    adds w21, w21, #248
    // 0x7d50c: LZCNT EDX, ECX
    mov w0, w21
    clz w1, w0
    cmp w0, #0
    ccmp w1, #0, #0, ne
    mov w22, w1
    // 0x7d510: AND ECX, 0xf
    mov w16, #0xf
    ands w21, w21, w16
    // 0x7d513: SHL EDX, 0x4
    mov w4, w22
    lsl x0, x4, #4
    ubfx x2, x0, #32, #1
    eor x3, x0, x0, lsr #1
    ubfx x3, x3, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w22, w0
    // 0x7d516: SUB EAX, EDX
    subs w19, w19, w22
    // 0x7d518: OR EAX, ECX
    orr w19, w19, w21
    tst w19, w19
    // 0x7d51a: CMP AL, 0xef
    and w17, w19, #0xff
    mov w16, #0xef
    lsl w17, w17, #24
    subs w17, w17, w16, lsl #24
    // 0x7d51c: JA .+131
    b.hi L_fn_0x7b330_loc_0x7d5a5

L_fn_0x7b330_loc_0x7d522:
    // 0x7d522: MOV ECX, EAX
    mov w21, w19
    // 0x7d524: MOVZX EAX, AL
    uxtb w19, w19
    // 0x7d527: SHR CL, 0x4
    and w17, w21, #0xff
    lsr x0, x17, #4
    ubfx x2, x17, #3, #1
    ubfx x3, x17, #7, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #24
    rmif x2, #0, #3
    bfi x21, x0, #0, #8
    // 0x7d52a: ADD CL, 0x4
    and w17, w21, #0xff
    mov w16, #0x4
    lsl w17, w17, #24
    adds w17, w17, w16, lsl #24
    lsr w17, w17, #24
    bfi x21, x17, #0, #8
    // 0x7d52d: MOVZX ECX, CL
    uxtb w21, w21
    // 0x7d530: JMP .+124
    cfinv
    b L_fn_0x7b330_loc_0x7d5ae

L_fn_0x7b330_loc_0x7d532:
    // 0x7d532: MOV EAX, ESI
    mov w19, w23
    // 0x7d534: MOV ECX, 0x1c
    mov w21, #0x1c
    // 0x7d539: ADD EAX, 0x8
    adds w19, w19, #8
    // 0x7d53c: LZCNT EDX, EAX
    mov w0, w19
    clz w1, w0
    cmp w0, #0
    ccmp w1, #0, #0, ne
    mov w22, w1
    // 0x7d540: SUB ECX, EDX
    subs w21, w21, w22
    // 0x7d542: SHR EAX, CL
    and w1, w21, #31
    mov w4, w19
    lsr x0, x4, x1
    cbz w1, L_shift_0x7d542_239
    sub x5, x1, #1
    lsr x2, x4, x5
    and x2, x2, #1
    ubfx x3, x4, #31, #1
    eor x2, x2, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
L_shift_0x7d542_239:
    mov w19, w0
    // 0x7d544: SHL ECX, 0x3
    mov w4, w21
    lsl x0, x4, #3
    ubfx x2, x0, #32, #1
    eor x3, x0, x0, lsr #1
    ubfx x3, x3, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x7d547: XOR EAX, 0x8
    mov w16, #0x8
    eor w19, w19, w16
    tst w19, w19
    // 0x7d54a: OR ECX, EAX
    orr w21, w21, w19
    tst w21, w21
    // 0x7d54c: MOVZX EAX, CL
    uxtb w19, w21
    // 0x7d54f: SHL ECX, 0x2
    mov w4, w21
    lsl x0, x4, #2
    ubfx x2, x0, #32, #1
    eor x3, x0, x0, lsr #1
    ubfx x3, x3, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x7d552: AND ECX, 0x3e0
    mov w16, #0x3e0
    ands w21, w21, w16
    // 0x7d558: ADD ECX, [R11+4*RAX+0x600c]
    mov x16, x11
    add x16, x16, x19, lsl #2
    movz x7, #0x600c
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_241
    ldr w16, [x28, x16]
    dmb ishld
    b L_tso_done_241
L_tso_ok_241:
    add x6, x28, x16
    ldapr w16, [x6]
L_tso_done_241:
    adds w21, w21, w16
    // 0x7d560: JMP .+61
    cfinv
    b L_fn_0x7b330_loc_0x7d59f

L_fn_0x7b330_loc_0x7d562:
    // 0x7d562: MOV EAX, ESI
    mov w19, w23
    // 0x7d564: XOR EDX, EDX
    eor w22, w22, w22
    tst w22, w22
    // 0x7d566: DIV ECX
    udiv w16, w19, w21
    msub w22, w16, w21, w19
    mov w19, w16
    // 0x7d568: MOV ECX, 0x1c
    mov w21, #0x1c
    // 0x7d56d: MOVZX EDX, DL
    uxtb w22, w22
    // 0x7d570: MOV EDX, [R11+4*RDX+0x640c]
    mov x16, x11
    add x16, x16, x22, lsl #2
    movz x7, #0x640c
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_242
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_242
L_tso_ok_242:
    add x6, x28, x16
    ldapr w22, [x6]
L_tso_done_242:
    // 0x7d578: ADD EAX, 0x8
    adds w19, w19, #8
    // 0x7d57b: LZCNT EDI, EAX
    mov w0, w19
    clz w1, w0
    cmp w0, #0
    ccmp w1, #0, #0, ne
    mov w24, w1
    // 0x7d57f: SUB ECX, EDI
    subs w21, w21, w24
    // 0x7d581: SHR EAX, CL
    and w1, w21, #31
    mov w4, w19
    lsr x0, x4, x1
    cbz w1, L_shift_0x7d581_242
    sub x5, x1, #1
    lsr x2, x4, x5
    and x2, x2, #1
    ubfx x3, x4, #31, #1
    eor x2, x2, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
L_shift_0x7d581_242:
    mov w19, w0
    // 0x7d583: SHL ECX, 0x3
    mov w4, w21
    lsl x0, x4, #3
    ubfx x2, x0, #32, #1
    eor x3, x0, x0, lsr #1
    ubfx x3, x3, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x7d586: XOR EAX, 0x8
    mov w16, #0x8
    eor w19, w19, w16
    tst w19, w19
    // 0x7d589: OR ECX, EAX
    orr w21, w21, w19
    tst w21, w21
    // 0x7d58b: MOVZX EAX, CL
    uxtb w19, w21
    // 0x7d58e: AND ECX, 0xf8
    mov w16, #0xf8
    ands w21, w21, w16
    // 0x7d594: ADD EDX, [R11+4*RAX+0x600c]
    mov x16, x11
    add x16, x16, x19, lsl #2
    movz x7, #0x600c
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_244
    ldr w16, [x28, x16]
    dmb ishld
    b L_tso_done_244
L_tso_ok_244:
    add x6, x28, x16
    ldapr w16, [x6]
L_tso_done_244:
    adds w22, w22, w16
    // 0x7d59c: LEA ECX, [RDX+4*RCX]
    mov x16, x22
    add x16, x16, x21, lsl #2
    mov w21, w16
    cfinv

L_fn_0x7b330_loc_0x7d59f:
    // 0x7d59f: MOV RDX, [RBP-0x38]
    mov x16, x25
    sub x16, x16, #56
    ldr x22, [x28, x16]
    // 0x7d5a3: JMP .+26
    b L_fn_0x7b330_loc_0x7d5bf

L_fn_0x7b330_loc_0x7d5a5:
    // 0x7d5a5: MOVZX EAX, AL
    uxtb w19, w19
    // 0x7d5a8: LEA ECX, [RAX+0xffffff20]
    mov x16, x19
    sub x16, x16, #224
    mov w21, w16

L_fn_0x7b330_loc_0x7d5ae:
    // 0x7d5ae: MOV RDX, [RBP-0x38]
    mov x16, x25
    sub x16, x16, #56
    ldr x22, [x28, x16]
    // 0x7d5b2: MOV EAX, EAX
    mov w19, w19
    // 0x7d5b4: SHL ECX, 0x5
    mov w4, w21
    lsl x0, x4, #5
    ubfx x2, x0, #32, #1
    eor x3, x0, x0, lsr #1
    ubfx x3, x3, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x7d5b7: ADD ECX, [R11+4*RAX+0x600c]
    mov x16, x11
    add x16, x16, x19, lsl #2
    movz x7, #0x600c
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_245
    ldr w16, [x28, x16]
    dmb ishld
    b L_tso_done_245
L_tso_ok_245:
    add x6, x28, x16
    ldapr w16, [x6]
L_tso_done_245:
    adds w21, w21, w16
    cfinv

L_fn_0x7b330_loc_0x7d5bf:
    // 0x7d5bf: MOV [RBP+4*R10+0xfffff920], ECX
    mov x16, x25
    add x16, x16, x10, lsl #2
    sub x16, x16, #1760
    str w21, [x28, x16]
    // 0x7d5c7: INC R10L
    cset w2, cs
    adds w10, w10, #1
    rmif x2, #63, #2
    // 0x7d5ca: MOV [RBP+0xfffffe78], R10
    mov x16, x25
    sub x16, x16, #392
    str x10, [x28, x16]
    // 0x7d5d1: LEA RAX, [RIP+0x1c87bb8]
    movz x16, #0x5190, lsl #0
    movk x16, #0x1d0, lsl #16
    mov x19, x16
    // 0x7d5d8: MOV ESI, [RAX+4*RSI]
    mov x16, x19
    add x16, x16, x23, lsl #2
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_246
    ldr w23, [x28, x16]
    dmb ishld
    b L_tso_done_246
L_tso_ok_246:
    add x7, x28, x16
    ldapr w23, [x7]
L_tso_done_246:
    // 0x7d5db: CMP R8, RSI
    cmp x8, x23
    // 0x7d5de: JL .+444
    b.lt L_fn_0x7b330_loc_0x7d7a0

L_fn_0x7b330_loc_0x7d5e4:
    // 0x7d5e4: MOV RDI, [RBP+0xfffffe98]
    mov x16, x25
    sub x16, x16, #360
    ldr x24, [x28, x16]
    // 0x7d5eb: MOV RCX, R15
    mov x21, x15
    // 0x7d5ee: XOR EAX, EAX
    eor w19, w19, w19
    tst w19, w19
    // 0x7d5f0: SUB RCX, RSI
    subs x21, x21, x23
    // 0x7d5f3: CMP [RCX], EDI
    mov x16, x21
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_247
    ldr w17, [x28, x16]
    dmb ishld
    b L_tso_done_247
L_tso_ok_247:
    add x7, x28, x16
    ldapr w17, [x7]
L_tso_done_247:
    cmp w17, w24
    // 0x7d5f5: JNE .+178
    b.ne L_fn_0x7b330_loc_0x7d6ad

L_fn_0x7b330_loc_0x7d5fb:
    // 0x7d5fb: MOV RDX, [RBP+0xfffffee0]
    mov x16, x25
    sub x16, x16, #288
    ldr x22, [x28, x16]
    // 0x7d602: ADD RCX, 0x4
    adds x21, x21, #4
    // 0x7d606: CMP [RBP+0xfffffeb0], RDX
    mov x16, x25
    sub x16, x16, #336
    ldr x17, [x28, x16]
    cmp x17, x22
    // 0x7d60d: MOV RAX, RDX
    mov x19, x22
    // 0x7d610: JAE .+66
    b.cs L_fn_0x7b330_loc_0x7d654

L_fn_0x7b330_loc_0x7d612:
    // 0x7d612: SUB RAX, RDX
    subs x19, x19, x22
    // 0x7d615: MOV RDI, RDX
    mov x24, x22
    // 0x7d618: MOVSXD RDX, EAX
    sxtw x22, w19
    // 0x7d61b: LEA RDI, [RDI+RDX]
    mov x16, x24
    add x16, x16, x22
    mov x24, x16
    // 0x7d61f: CMP RDI, [RBP+0xfffffed8]
    mov x16, x25
    sub x16, x16, #296
    ldr x16, [x28, x16]
    cmp x24, x16
    // 0x7d626: JAE .+122
    b.cs L_fn_0x7b330_loc_0x7d6a6

L_fn_0x7b330_loc_0x7d62c:
    // 0x7d62c: NOP [RAX]
    nop

L_fn_0x7b330_loc_0x7d630:
    // 0x7d630: MOVZX EAX, [RDI]
    mov x16, x24
    add x7, x28, x16
    ldaprb w19, [x7]
    // 0x7d633: CMP AL, [RCX+RDX]
    and w17, w19, #0xff
    mov x16, x21
    add x16, x16, x22
    add x7, x28, x16
    ldaprb w16, [x7]
    lsl w17, w17, #24
    subs w17, w17, w16, lsl #24
    // 0x7d636: JNE .+108
    b.ne L_fn_0x7b330_loc_0x7d6a4

L_fn_0x7b330_loc_0x7d638:
    // 0x7d638: MOV RDI, [RBP+0xfffffee0]
    mov x16, x25
    sub x16, x16, #288
    ldr x24, [x28, x16]
    // 0x7d63f: LEA EAX, [RDX+0x1]
    mov x16, x22
    add x16, x16, #1
    mov w19, w16
    // 0x7d642: MOVSXD RDX, EAX
    sxtw x22, w19
    // 0x7d645: LEA RDI, [RDI+RDX]
    mov x16, x24
    add x16, x16, x22
    mov x24, x16
    // 0x7d649: CMP RDI, [RBP+0xfffffed8]
    mov x16, x25
    sub x16, x16, #296
    ldr x16, [x28, x16]
    cmp x24, x16
    // 0x7d650: JB .-34
    b.cc L_fn_0x7b330_loc_0x7d630

L_fn_0x7b330_loc_0x7d652:
    // 0x7d652: JMP .+82
    b L_fn_0x7b330_loc_0x7d6a6

L_fn_0x7b330_loc_0x7d654:
    // 0x7d654: MOV R10, RDX
    mov x10, x22
    // 0x7d657: MOV RDX, [RCX]
    mov x16, x21
    add x7, x16, #7
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_248
    ldr x22, [x28, x16]
    dmb ishld
    b L_tso_done_248
L_tso_ok_248:
    add x7, x28, x16
    ldapr x22, [x7]
L_tso_done_248:
    // 0x7d65a: MOV RAX, R10
    mov x19, x10
    // 0x7d65d: XOR RDX, [R10]
    mov x16, x10
    add x7, x16, #7
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_249
    ldr x16, [x28, x16]
    dmb ishld
    b L_tso_done_249
L_tso_ok_249:
    add x7, x28, x16
    ldapr x16, [x7]
L_tso_done_249:
    eor x22, x22, x16
    tst x22, x22
    // 0x7d660: JNE .+51
    cfinv
    b.ne L_fn_0x7b330_loc_0x7d695

L_fn_0x7b330_loc_0x7d662:
    // 0x7d662: MOV RAX, [RBP+0xfffffd78]
    mov x16, x25
    sub x16, x16, #648
    ldr x19, [x28, x16]
    // 0x7d669: MOV RDI, RCX
    mov x24, x21
    // 0x7d66c: SUB RDI, R10
    subs x24, x24, x10
    // 0x7d66f: NOP
    nop

L_fn_0x7b330_loc_0x7d670:
    // 0x7d670: CMP RAX, [RBP+0xfffffeb0]
    mov x16, x25
    sub x16, x16, #336
    ldr x16, [x28, x16]
    cmp x19, x16
    // 0x7d677: JA .-594
    b.hi L_fn_0x7b330_loc_0x7d42b

L_fn_0x7b330_loc_0x7d67d:
    // 0x7d67d: MOV RDX, [RAX+RDI]
    mov x16, x19
    add x16, x16, x24
    add x7, x16, #7
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_250
    ldr x22, [x28, x16]
    dmb ishld
    b L_tso_done_250
L_tso_ok_250:
    add x7, x28, x16
    ldapr x22, [x7]
L_tso_done_250:
    // 0x7d681: XOR RDX, [RAX]
    mov x16, x19
    add x7, x16, #7
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_251
    ldr x16, [x28, x16]
    dmb ishld
    b L_tso_done_251
L_tso_ok_251:
    add x7, x28, x16
    ldapr x16, [x7]
L_tso_done_251:
    eor x22, x22, x16
    tst x22, x22
    // 0x7d684: LEA RAX, [RAX+0x8]
    mov x16, x19
    add x16, x16, #8
    mov x19, x16
    // 0x7d688: JE .-26
    cfinv
    b.eq L_fn_0x7b330_loc_0x7d670

L_fn_0x7b330_loc_0x7d68a:
    // 0x7d68a: MOV R10, [RBP+0xfffffee0]
    mov x16, x25
    sub x16, x16, #288
    ldr x10, [x28, x16]
    // 0x7d691: ADD RAX, -0x8
    movz x16, #0xfff8, lsl #0
    movk x16, #0xffff, lsl #16
    movk x16, #0xffff, lsl #32
    movk x16, #0xffff, lsl #48
    adds x19, x19, x16
    cfinv

L_fn_0x7b330_loc_0x7d695:
    // 0x7d695: TZCNT RCX, RDX
    mov x0, x22
    rbit x1, x0
    clz x1, x1
    cmp x0, #0
    ccmp x1, #0, #0, ne
    mov x21, x1
    // 0x7d69a: SUB EAX, R10L
    subs w19, w19, w10
    // 0x7d69d: SHR ECX, 0x3
    mov w4, w21
    lsr x0, x4, #3
    ubfx x2, x4, #2, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x7d6a0: ADD EAX, ECX
    adds w19, w19, w21
    // 0x7d6a2: JMP .+2
    cfinv
    b L_fn_0x7b330_loc_0x7d6a6

L_fn_0x7b330_loc_0x7d6a4:
    // 0x7d6a4: MOV EAX, EDX
    mov w19, w22

L_fn_0x7b330_loc_0x7d6a6:
    // 0x7d6a6: MOV RDX, [RBP-0x38]
    mov x16, x25
    sub x16, x16, #56
    ldr x22, [x28, x16]
    // 0x7d6aa: ADD EAX, 0x4
    adds w19, w19, #4
    cfinv

L_fn_0x7b330_loc_0x7d6ad:
    // 0x7d6ad: CMP EAX, [RBP+0xfffffee8]
    mov x16, x25
    sub x16, x16, #280
    ldr w16, [x28, x16]
    cmp w19, w16
    // 0x7d6b3: JL .+231
    b.lt L_fn_0x7b330_loc_0x7d7a0

L_fn_0x7b330_loc_0x7d6b9:
    // 0x7d6b9: NOP [RAX]
    nop

L_fn_0x7b330_loc_0x7d6c0:
    // 0x7d6c0: MOV RCX, [RBP+0xfffffe08]
    mov x16, x25
    sub x16, x16, #504
    ldr x21, [x28, x16]
    // 0x7d6c7: MOV EDX, 0x1
    mov w22, #0x1
    // 0x7d6cc: MOV ECX, [RCX+0x40]
    mov x16, x21
    add x16, x16, #64
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_252
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_252
L_tso_ok_252:
    add x7, x28, x16
    ldapr w21, [x7]
L_tso_done_252:
    // 0x7d6cf: SHL EDX, CL
    and w1, w21, #31
    mov w4, w22
    lsl x0, x4, x1
    cbz w1, L_shift_0x7d6cf_252
    ubfx x2, x0, #32, #1
    eor x3, x0, x0, lsr #1
    ubfx x3, x3, #31, #1
    eor x2, x2, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
L_shift_0x7d6cf_252:
    mov w22, w0
    // 0x7d6d1: TEST ECX, ECX
    tst w21, w21
    // 0x7d6d3: JLE .+43
    cfinv
    b.le L_fn_0x7b330_loc_0x7d700

L_fn_0x7b330_loc_0x7d6d5:
    // 0x7d6d5: CMP EDX, ESI
    cmp w22, w23
    // 0x7d6d7: JG .+39
    b.gt L_fn_0x7b330_loc_0x7d700

L_fn_0x7b330_loc_0x7d6d9:
    // 0x7d6d9: MOV RCX, [RBP+0xfffffe08]
    mov x16, x25
    sub x16, x16, #504
    ldr x21, [x28, x16]
    // 0x7d6e0: CMP [RCX+0x3c], EAX
    mov x16, x21
    add x16, x16, #60
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_254
    ldr w17, [x28, x16]
    dmb ishld
    b L_tso_done_254
L_tso_ok_254:
    add x7, x28, x16
    ldapr w17, [x7]
L_tso_done_254:
    cmp w17, w19
    // 0x7d6e3: JLE .+27
    b.le L_fn_0x7b330_loc_0x7d700

L_fn_0x7b330_loc_0x7d6e5:
    // 0x7d6e5: MOV RDX, [RBP-0x38]
    mov x16, x25
    sub x16, x16, #56
    ldr x22, [x28, x16]
    // 0x7d6e9: INC EBX
    cset w2, cs
    adds w20, w20, #1
    rmif x2, #63, #2
    // 0x7d6eb: CMP EBX, 0x4
    cmp w20, #4
    // 0x7d6ee: JB .-692
    b.cc L_fn_0x7b330_loc_0x7d440

L_fn_0x7b330_loc_0x7d6f4:
    // 0x7d6f4: JMP .+178
    b L_fn_0x7b330_loc_0x7d7ab

L_fn_0x7b330_loc_0x7d700:
    // 0x7d700: MOV RDX, [RBP-0x38]
    mov x16, x25
    sub x16, x16, #56
    ldr x22, [x28, x16]
    // 0x7d704: CMP ESI, 0x100000
    movz w16, #0x0
    movk w16, #0x10, lsl #16
    cmp w23, w16
    // 0x7d70a: JL .+17
    b.lt L_fn_0x7b330_loc_0x7d71d

L_fn_0x7b330_loc_0x7d70c:
    // 0x7d70c: CMP ESI, 0x400000
    movz w16, #0x0
    movk w16, #0x40, lsl #16
    cmp w23, w16
    // 0x7d712: JL .+119
    b.lt L_fn_0x7b330_loc_0x7d78b

L_fn_0x7b330_loc_0x7d714:
    // 0x7d714: CMP EAX, 0x7
    cmp w19, #7
    // 0x7d717: JLE .+131
    b.le L_fn_0x7b330_loc_0x7d7a0

L_fn_0x7b330_loc_0x7d71d:
    // 0x7d71d: MOV RCX, [RBP+0xfffffe78]
    mov x16, x25
    sub x16, x16, #392
    ldr x21, [x28, x16]
    // 0x7d724: MOVSXD RCX, ECX
    sxtw x21, w21
    // 0x7d727: MOV [RBP+8*RCX+0xfffff950], EAX
    mov x16, x25
    add x16, x16, x21, lsl #3
    sub x16, x16, #1712
    str w19, [x28, x16]
    // 0x7d72e: MOV [RBP+8*RCX+0xfffff954], ESI
    mov x16, x25
    add x16, x16, x21, lsl #3
    sub x16, x16, #1708
    str w23, [x28, x16]
    // 0x7d735: MOV RDI, RCX
    mov x24, x21
    // 0x7d738: MOV ECX, [R11+0x6008]
    mov x16, x11
    movz x7, #0x6008
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_255
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_255
L_tso_ok_255:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_255:
    // 0x7d73f: CMP ECX, 0x1
    cmp w21, #1
    // 0x7d742: JE .-1018
    b.eq L_fn_0x7b330_loc_0x7d34e

L_fn_0x7b330_loc_0x7d748:
    // 0x7d748: TEST ECX, ECX
    tst w21, w21
    // 0x7d74a: JNE .-977
    cfinv
    b.ne L_fn_0x7b330_loc_0x7d37f

L_fn_0x7b330_loc_0x7d750:
    // 0x7d750: CMP ESI, 0x7fff07
    movz w16, #0xff07
    movk w16, #0x7f, lsl #16
    cmp w23, w16
    // 0x7d756: JG .-926
    b.gt L_fn_0x7b330_loc_0x7d3be

L_fn_0x7b330_loc_0x7d75c:
    // 0x7d75c: LEA ECX, [RSI+0xf8]
    mov x16, x23
    add x16, x16, #248
    mov w21, w16
    // 0x7d762: MOV EAX, 0x70
    mov w19, #0x70
    // 0x7d767: LZCNT EDX, ECX
    mov w0, w21
    clz w1, w0
    cmp w0, #0
    ccmp w1, #0, #0, ne
    mov w22, w1
    // 0x7d76b: AND ECX, 0xf
    mov w16, #0xf
    ands w21, w21, w16
    // 0x7d76e: SHL EDX, 0x4
    mov w4, w22
    lsl x0, x4, #4
    ubfx x2, x0, #32, #1
    eor x3, x0, x0, lsr #1
    ubfx x3, x3, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w22, w0
    // 0x7d771: SUB EAX, EDX
    subs w19, w19, w22
    // 0x7d773: OR EAX, ECX
    orr w19, w19, w21
    tst w19, w19
    // 0x7d775: CMP AL, 0xef
    and w17, w19, #0xff
    mov w16, #0xef
    lsl w17, w17, #24
    subs w17, w17, w16, lsl #24
    // 0x7d777: JBE .-937
    b.ls L_fn_0x7b330_loc_0x7d3d4

L_fn_0x7b330_loc_0x7d77d:
    // 0x7d77d: MOVZX ECX, AL
    uxtb w21, w19
    // 0x7d780: ADD ECX, -0xe0
    movz w16, #0xff20
    movk w16, #0xffff, lsl #16
    adds w21, w21, w16
    // 0x7d786: JMP .-940
    cfinv
    b L_fn_0x7b330_loc_0x7d3df

L_fn_0x7b330_loc_0x7d78b:
    // 0x7d78b: CMP ESI, 0x200000
    movz w16, #0x0
    movk w16, #0x20, lsl #16
    cmp w23, w16
    // 0x7d791: JL .-890
    b.lt L_fn_0x7b330_loc_0x7d41d

L_fn_0x7b330_loc_0x7d797:
    // 0x7d797: CMP EAX, 0x5
    cmp w19, #5
    // 0x7d79a: JG .-127
    b.gt L_fn_0x7b330_loc_0x7d71d

L_fn_0x7b330_loc_0x7d79c:
    // 0x7d79c: NOP [RAX]
    nop

L_fn_0x7b330_loc_0x7d7a0:
    // 0x7d7a0: INC EBX
    cset w2, cs
    adds w20, w20, #1
    rmif x2, #63, #2
    // 0x7d7a2: CMP EBX, 0x4
    cmp w20, #4
    // 0x7d7a5: JB .-875
    b.cc L_fn_0x7b330_loc_0x7d440

L_fn_0x7b330_loc_0x7d7ab:
    // 0x7d7ab: MOV R8, [RBP-0x58]
    mov x16, x25
    sub x16, x16, #88
    ldr x8, [x28, x16]
    // 0x7d7af: CMP [RBP+0xfffffe10], 0x8
    mov x16, x25
    sub x16, x16, #496
    ldr w17, [x28, x16]
    cmp w17, #8
    // 0x7d7b6: JNE .+235
    b.ne L_fn_0x7b330_loc_0x7d8a7

L_fn_0x7b330_loc_0x7d7bc:
    // 0x7d7bc: MOV EAX, [R15-0x8]
    mov x16, x15
    sub x16, x16, #8
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_256
    ldr w19, [x28, x16]
    dmb ishld
    b L_tso_done_256
L_tso_ok_256:
    add x7, x28, x16
    ldapr w19, [x7]
L_tso_done_256:
    // 0x7d7c0: XOR EAX, [RBP+0xfffffe98]
    mov x16, x25
    sub x16, x16, #360
    ldr w16, [x28, x16]
    eor w19, w19, w16
    tst w19, w19
    // 0x7d7c6: JE .+62
    cfinv
    b.eq L_fn_0x7b330_loc_0x7d806

L_fn_0x7b330_loc_0x7d7c8:
    // 0x7d7c8: XOR ECX, ECX
    eor w21, w21, w21
    tst w21, w21
    // 0x7d7ca: TEST EAX, 0xffffff
    movz w16, #0xffff
    movk w16, #0xff, lsl #16
    tst w19, w16
    // 0x7d7cf: SETE CL
    cset w16, eq
    bfi x21, x16, #0, #8
    // 0x7d7d2: LEA EAX, [RCX+2*RCX]
    mov x16, x21
    add x16, x16, x21, lsl #1
    mov w19, w16
    // 0x7d7d5: CMP EAX, [RBP+0xfffffee8]
    mov x16, x25
    sub x16, x16, #280
    ldr w16, [x28, x16]
    cmp w19, w16
    // 0x7d7db: JGE .+148
    b.ge L_fn_0x7b330_loc_0x7d875

L_fn_0x7b330_loc_0x7d7e1:
    // 0x7d7e1: JMP .+193
    b L_fn_0x7b330_loc_0x7d8a7

L_fn_0x7b330_loc_0x7d7f0:
    // 0x7d7f0: MOV RDX, [RBP-0x38]
    mov x16, x25
    sub x16, x16, #56
    ldr x22, [x28, x16]
    // 0x7d7f4: MOV R8, [RBP-0x58]
    mov x16, x25
    sub x16, x16, #88
    ldr x8, [x28, x16]
    // 0x7d7f8: CMP [RBP+0xfffffe10], 0x8
    mov x16, x25
    sub x16, x16, #496
    ldr w17, [x28, x16]
    cmp w17, #8
    // 0x7d7ff: JE .-69
    b.eq L_fn_0x7b330_loc_0x7d7bc

L_fn_0x7b330_loc_0x7d801:
    // 0x7d801: JMP .+161
    b L_fn_0x7b330_loc_0x7d8a7

L_fn_0x7b330_loc_0x7d806:
    // 0x7d806: MOV RDX, [RBP+0xfffffee0]
    mov x16, x25
    sub x16, x16, #288
    ldr x22, [x28, x16]
    // 0x7d80d: LEA RCX, [R15-0x8]
    mov x16, x15
    sub x16, x16, #8
    mov x21, x16
    // 0x7d811: ADD RCX, 0x4
    adds x21, x21, #4
    // 0x7d815: CMP [RBP+0xfffffeb0], RDX
    mov x16, x25
    sub x16, x16, #336
    ldr x17, [x28, x16]
    cmp x17, x22
    // 0x7d81c: MOV RAX, RDX
    mov x19, x22
    // 0x7d81f: JAE .-2433
    b.cs L_fn_0x7b330_loc_0x7cea4

L_fn_0x7b330_loc_0x7d825:
    // 0x7d825: SUB RAX, RDX
    subs x19, x19, x22
    // 0x7d828: MOV RSI, RDX
    mov x23, x22
    // 0x7d82b: MOVSXD RDX, EAX
    sxtw x22, w19
    // 0x7d82e: LEA RSI, [RSI+RDX]
    mov x16, x23
    add x16, x16, x22
    mov x23, x16
    // 0x7d832: CMP RSI, [RBP+0xfffffed8]
    mov x16, x25
    sub x16, x16, #296
    ldr x16, [x28, x16]
    cmp x23, x16
    // 0x7d839: JAE .+43
    b.cs L_fn_0x7b330_loc_0x7d866

L_fn_0x7b330_loc_0x7d83b:
    // 0x7d83b: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7d840:
    // 0x7d840: MOVZX EAX, [RSI]
    mov x16, x23
    add x7, x28, x16
    ldaprb w19, [x7]
    // 0x7d843: CMP AL, [RCX+RDX]
    and w17, w19, #0xff
    mov x16, x21
    add x16, x16, x22
    add x7, x28, x16
    ldaprb w16, [x7]
    lsl w17, w17, #24
    subs w17, w17, w16, lsl #24
    // 0x7d846: JNE .-2288
    b.ne L_fn_0x7b330_loc_0x7cf5c

L_fn_0x7b330_loc_0x7d84c:
    // 0x7d84c: MOV RSI, [RBP+0xfffffee0]
    mov x16, x25
    sub x16, x16, #288
    ldr x23, [x28, x16]
    // 0x7d853: LEA EAX, [RDX+0x1]
    mov x16, x22
    add x16, x16, #1
    mov w19, w16
    // 0x7d856: MOVSXD RDX, EAX
    sxtw x22, w19
    // 0x7d859: LEA RSI, [RSI+RDX]
    mov x16, x23
    add x16, x16, x22
    mov x23, x16
    // 0x7d85d: CMP RSI, [RBP+0xfffffed8]
    mov x16, x25
    sub x16, x16, #296
    ldr x16, [x28, x16]
    cmp x23, x16
    // 0x7d864: JB .-38
    b.cc L_fn_0x7b330_loc_0x7d840

L_fn_0x7b330_loc_0x7d866:
    // 0x7d866: MOV RDX, [RBP-0x38]
    mov x16, x25
    sub x16, x16, #56
    ldr x22, [x28, x16]
    // 0x7d86a: ADD EAX, 0x4
    adds w19, w19, #4
    // 0x7d86d: CMP EAX, [RBP+0xfffffee8]
    mov x16, x25
    sub x16, x16, #280
    ldr w16, [x28, x16]
    cmp w19, w16
    // 0x7d873: JL .+50
    b.lt L_fn_0x7b330_loc_0x7d8a7

L_fn_0x7b330_loc_0x7d875:
    // 0x7d875: MOV RCX, [RBP+0xfffffe78]
    mov x16, x25
    sub x16, x16, #392
    ldr x21, [x28, x16]
    // 0x7d87c: MOV ESI, [RBP+0xfffffe44]
    mov x16, x25
    sub x16, x16, #444
    ldr w23, [x28, x16]
    // 0x7d882: MOVSXD RCX, ECX
    sxtw x21, w21
    // 0x7d885: MOV [RBP+8*RCX+0xfffff950], EAX
    mov x16, x25
    add x16, x16, x21, lsl #3
    sub x16, x16, #1712
    str w19, [x28, x16]
    // 0x7d88c: MOV [RBP+8*RCX+0xfffff954], 0x8
    mov w17, #0x8
    mov x16, x25
    add x16, x16, x21, lsl #3
    sub x16, x16, #1708
    str w17, [x28, x16]
    // 0x7d897: MOV [RBP+4*RCX+0xfffff920], ESI
    mov x16, x25
    add x16, x16, x21, lsl #2
    sub x16, x16, #1760
    str w23, [x28, x16]
    // 0x7d89e: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7d8a0: MOV [RBP+0xfffffe78], RCX
    mov x16, x25
    sub x16, x16, #392
    str x21, [x28, x16]

L_fn_0x7b330_loc_0x7d8a7:
    // 0x7d8a7: MOV EAX, R13L
    mov w19, w13
    // 0x7d8aa: SUB EAX, [RBP+0xffffff6c]
    mov x16, x25
    sub x16, x16, #148
    ldr w16, [x28, x16]
    subs w19, w19, w16
    // 0x7d8b0: LEA ECX, [R13+0x1]
    mov x16, x13
    add x16, x16, #1
    mov w21, w16
    // 0x7d8b4: MOV [RBP+0xfffffe84], 0x7fffffff
    movz w17, #0xffff
    movk w17, #0x7fff, lsl #16
    mov x16, x25
    sub x16, x16, #380
    str w17, [x28, x16]
    // 0x7d8be: MOV [RBP+0xfffffe58], R15
    mov x16, x25
    sub x16, x16, #424
    str x15, [x28, x16]
    // 0x7d8c5: MOV [RBP+0xffffff50], R13
    mov x16, x25
    sub x16, x16, #176
    str x13, [x28, x16]
    // 0x7d8cc: MOV [RBP+0xfffffd68], RCX
    mov x16, x25
    sub x16, x16, #664
    str x21, [x28, x16]
    // 0x7d8d3: MOV [RBP+0xfffffdf8], EAX
    mov x16, x25
    sub x16, x16, #520
    str w19, [x28, x16]
    // 0x7d8d9: MOV RAX, [RBP+0xfffff9b0]
    mov x16, x25
    sub x16, x16, #1616
    ldr x19, [x28, x16]
    // 0x7d8e0: LEA EAX, [RAX+R13]
    mov x16, x19
    add x16, x16, x13
    mov w19, w16
    // 0x7d8e4: IMUL EAX, R8L
    smull x0, w19, w8
    cmp x0, w0, sxtw
    cset w2, ne
    mov w19, w0
    orr w2, w2, w2, lsl #1
    rmif x2, #0, #3
    // 0x7d8e8: INC EAX
    cset w2, cs
    adds w19, w19, #1
    rmif x2, #63, #2
    // 0x7d8ea: MOV [RBP+0xfffffd60], EAX
    mov x16, x25
    sub x16, x16, #672
    str w19, [x28, x16]
    // 0x7d8f0: MOV RAX, [RBP+0xfffffee8]
    mov x16, x25
    sub x16, x16, #280
    ldr x19, [x28, x16]
    // 0x7d8f7: LEA EAX, [RAX+R13]
    mov x16, x19
    add x16, x16, x13
    mov w19, w16
    // 0x7d8fb: MOV [RBP+0xfffff998], RAX
    mov x16, x25
    sub x16, x16, #1640
    str x19, [x28, x16]
    // 0x7d902: XOR EAX, EAX
    eor w19, w19, w19
    tst w19, w19
    // 0x7d904: MOV [RBP+0xfffffdc8], RAX
    mov x16, x25
    sub x16, x16, #568
    str x19, [x28, x16]
    // 0x7d90b: XOR EAX, EAX
    eor w19, w19, w19
    tst w19, w19
    // 0x7d90d: MOV [RBP+0xfffffe30], RAX
    mov x16, x25
    sub x16, x16, #464
    str x19, [x28, x16]
    // 0x7d914: CMP [RBP-0x74], 0x7
    mov x16, x25
    sub x16, x16, #116
    ldr w17, [x28, x16]
    cmp w17, #7
    // 0x7d918: JG .+156
    b.gt L_fn_0x7b330_loc_0x7d9ba

L_fn_0x7b330_loc_0x7d91e:
    // 0x7d91e: DATA16 NOP
    nop

L_fn_0x7b330_loc_0x7d920:
    // 0x7d920: MOV RCX, [RBP+0xfffffdc8]
    mov x16, x25
    sub x16, x16, #568
    ldr x21, [x28, x16]
    // 0x7d927: CMP ECX, [RBP+0xfffffe40]
    mov x16, x25
    sub x16, x16, #448
    ldr w16, [x28, x16]
    cmp w21, w16
    // 0x7d92d: JG .+7277
    b.gt L_fn_0x7b330_loc_0x7f5a0

L_fn_0x7b330_loc_0x7d933:
    // 0x7d933: MOV EAX, [RBP+0xfffffdf8]
    mov x16, x25
    sub x16, x16, #520
    ldr w19, [x28, x16]
    // 0x7d939: MOV ESI, ECX
    mov w23, w21
    // 0x7d93b: CMOVE ESI, EAX
    csel w23, w19, w23, eq
    // 0x7d93e: CMP EAX, [RBP+0xfffffe40]
    mov x16, x25
    sub x16, x16, #448
    ldr w16, [x28, x16]
    cmp w19, w16
    // 0x7d944: CMOVLE ESI, ECX
    csel w23, w21, w23, le
    // 0x7d947: MOV ECX, R13L
    mov w21, w13
    // 0x7d94a: SUB ECX, ESI
    subs w21, w21, w23
    // 0x7d94c: CMP ECX, [RBP-0x80]
    mov x16, x25
    sub x16, x16, #128
    ldr w16, [x28, x16]
    cmp w21, w16
    // 0x7d94f: MOV [RBP-0x70], RSI
    mov x16, x25
    sub x16, x16, #112
    str x23, [x28, x16]
    // 0x7d953: JL .+7239
    b.lt L_fn_0x7b330_loc_0x7f5a0

L_fn_0x7b330_loc_0x7d959:
    // 0x7d959: MOVSXD RSI, ECX
    sxtw x23, w21
    // 0x7d95c: LEA RDI, [RSI+2*RSI]
    mov x16, x23
    add x16, x16, x23, lsl #1
    mov x24, x16
    // 0x7d960: SHL RDI, 0x4
    lsl x0, x24, #4
    ubfx x2, x24, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x24, x0
    // 0x7d964: MOV EBX, [R14+RDI]
    mov x16, x14
    add x16, x16, x24
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_257
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_257
L_tso_ok_257:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_257:
    // 0x7d968: CMP EBX, 0x7fffffff
    movz w16, #0xffff
    movk w16, #0x7fff, lsl #16
    cmp w20, w16
    // 0x7d96e: JE .+48
    b.eq L_fn_0x7b330_loc_0x7d9a0

L_fn_0x7b330_loc_0x7d970:
    // 0x7d970: MOV [RBP-0x40], ECX
    mov x16, x25
    sub x16, x16, #64
    str w21, [x28, x16]
    // 0x7d973: MOV RCX, [RBP-0x70]
    mov x16, x25
    sub x16, x16, #112
    ldr x21, [x28, x16]
    // 0x7d977: MOV EAX, [RBP+0xffffff68]
    mov x16, x25
    sub x16, x16, #152
    ldr w19, [x28, x16]
    // 0x7d97d: CMP ECX, [RBP+0xfffffdf8]
    mov x16, x25
    sub x16, x16, #520
    ldr w16, [x28, x16]
    cmp w21, w16
    // 0x7d983: JE .+266
    b.eq L_fn_0x7b330_loc_0x7da93

L_fn_0x7b330_loc_0x7d989:
    // 0x7d989: MOVSXD RCX, [R14+RDI+0x4]
    mov x16, x14
    add x16, x16, x24
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_258
    ldrsw x21, [x28, x16]
    dmb ishld
    b L_tso_done_258
L_tso_ok_258:
    add x7, x28, x16
    ldapr w21, [x7]
    sxtw x21, w21
L_tso_done_258:
    // 0x7d98e: JMP .+234
    b L_fn_0x7b330_loc_0x7da7d

L_fn_0x7b330_loc_0x7d9a0:
    // 0x7d9a0: MOV RAX, [RBP+0xfffffdc8]
    mov x16, x25
    sub x16, x16, #568
    ldr x19, [x28, x16]
    // 0x7d9a7: INC EAX
    cset w2, cs
    adds w19, w19, #1
    rmif x2, #63, #2
    // 0x7d9a9: MOV [RBP+0xfffffdc8], RAX
    mov x16, x25
    sub x16, x16, #568
    str x19, [x28, x16]
    // 0x7d9b0: CMP [RBP-0x74], 0x7
    mov x16, x25
    sub x16, x16, #116
    ldr w17, [x28, x16]
    cmp w17, #7
    // 0x7d9b4: JLE .-154
    b.le L_fn_0x7b330_loc_0x7d920

L_fn_0x7b330_loc_0x7d9ba:
    // 0x7d9ba: MOV RSI, [RBP+0xfffffdc8]
    mov x16, x25
    sub x16, x16, #568
    ldr x23, [x28, x16]
    // 0x7d9c1: CMP ESI, R8L
    cmp w23, w8
    // 0x7d9c4: JGE .+106
    b.ge L_fn_0x7b330_loc_0x7da30

L_fn_0x7b330_loc_0x7d9c6:
    // 0x7d9c6: MOV RCX, [RBP+0xfffffdd8]
    mov x16, x25
    sub x16, x16, #552
    ldr x21, [x28, x16]
    // 0x7d9cd: MOVSXD RAX, ESI
    sxtw x19, w23
    // 0x7d9d0: LEA RAX, [RAX+2*RAX]
    mov x16, x19
    add x16, x16, x19, lsl #1
    mov x19, x16
    // 0x7d9d4: SHL RAX, 0x4
    lsl x0, x19, #4
    ubfx x2, x19, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x19, x0
    // 0x7d9d8: MOV EAX, [RCX+RAX]
    mov x16, x21
    add x16, x16, x19
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_259
    ldr w19, [x28, x16]
    dmb ishld
    b L_tso_done_259
L_tso_ok_259:
    add x7, x28, x16
    ldapr w19, [x7]
L_tso_done_259:
    // 0x7d9db: CMP EAX, 0x7fffffff
    movz w16, #0xffff
    movk w16, #0x7fff, lsl #16
    cmp w19, w16
    // 0x7d9e0: MOV [RBP-0x5c], EAX
    mov x16, x25
    sub x16, x16, #92
    str w19, [x28, x16]
    // 0x7d9e3: JE .-69
    b.eq L_fn_0x7b330_loc_0x7d9a0

L_fn_0x7b330_loc_0x7d9e5:
    // 0x7d9e5: CMP ESI, [RBP+0xfffffe18]
    mov x16, x25
    sub x16, x16, #488
    ldr w16, [x28, x16]
    cmp w23, w16
    // 0x7d9eb: MOV EAX, ESI
    mov w19, w23
    // 0x7d9ed: MOV [RBP-0x70], RAX
    mov x16, x25
    sub x16, x16, #112
    str x19, [x28, x16]
    // 0x7d9f1: JNE .+21
    b.ne L_fn_0x7b330_loc_0x7da08

L_fn_0x7b330_loc_0x7d9f3:
    // 0x7d9f3: MOV RAX, [RBP+0xfffffef0]
    mov x16, x25
    sub x16, x16, #272
    ldr x19, [x28, x16]
    // 0x7d9fa: MOV RCX, [RBP+0xfffffec0]
    mov x16, x25
    sub x16, x16, #320
    ldr x21, [x28, x16]
    // 0x7da01: MOV EAX, [RAX+4*RCX]
    mov x16, x19
    add x16, x16, x21, lsl #2
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_260
    ldr w19, [x28, x16]
    dmb ishld
    b L_tso_done_260
L_tso_ok_260:
    add x7, x28, x16
    ldapr w19, [x7]
L_tso_done_260:
    // 0x7da04: MOV [RBP-0x70], RAX
    mov x16, x25
    sub x16, x16, #112
    str x19, [x28, x16]

L_fn_0x7b330_loc_0x7da08:
    // 0x7da08: MOV RAX, [RBP+0xfffff9a8]
    mov x16, x25
    sub x16, x16, #1624
    ldr x19, [x28, x16]
    // 0x7da0f: LEA EAX, [RSI+RAX]
    mov x16, x23
    add x16, x16, x19
    mov w19, w16
    // 0x7da12: MOV [RBP-0x40], EAX
    mov x16, x25
    sub x16, x16, #64
    str w19, [x28, x16]
    // 0x7da15: MOV RDX, [RBP-0x70]
    mov x16, x25
    sub x16, x16, #112
    ldr x22, [x28, x16]
    // 0x7da19: CMP EDX, 0x3
    cmp w22, #3
    // 0x7da1c: JGE .+131
    b.ge L_fn_0x7b330_loc_0x7daa5

L_fn_0x7b330_loc_0x7da22:
    // 0x7da22: MOV EAX, EDX
    mov w19, w22
    // 0x7da24: JMP .+200
    b L_fn_0x7b330_loc_0x7daf1

L_fn_0x7b330_loc_0x7da30:
    // 0x7da30: CMP ESI, [RBP+0xfffffe40]
    mov x16, x25
    sub x16, x16, #448
    ldr w16, [x28, x16]
    cmp w23, w16
    // 0x7da36: JG .+7012
    b.gt L_fn_0x7b330_loc_0x7f5a0

L_fn_0x7b330_loc_0x7da3c:
    // 0x7da3c: LEA ECX, [RSI-0x1]
    mov x16, x23
    sub x16, x16, #1
    mov w21, w16
    // 0x7da3f: MOV EAX, R13L
    mov w19, w13
    // 0x7da42: SUB EAX, ECX
    subs w19, w19, w21
    // 0x7da44: CMP EAX, [RBP-0x80]
    mov x16, x25
    sub x16, x16, #128
    ldr w16, [x28, x16]
    cmp w19, w16
    // 0x7da47: MOV [RBP-0x70], RCX
    mov x16, x25
    sub x16, x16, #112
    str x21, [x28, x16]
    // 0x7da4b: JL .+6991
    b.lt L_fn_0x7b330_loc_0x7f5a0

L_fn_0x7b330_loc_0x7da51:
    // 0x7da51: MOV ESI, EAX
    mov w23, w19
    // 0x7da53: IMUL ESI, R8L
    smull x0, w23, w8
    cmp x0, w0, sxtw
    cset w2, ne
    mov w23, w0
    orr w2, w2, w2, lsl #1
    rmif x2, #0, #3
    // 0x7da57: MOVSXD RCX, ESI
    sxtw x21, w23
    // 0x7da5a: LEA RCX, [RCX+2*RCX]
    mov x16, x21
    add x16, x16, x21, lsl #1
    mov x21, x16
    // 0x7da5e: SHL RCX, 0x4
    lsl x0, x21, #4
    ubfx x2, x21, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x21, x0
    // 0x7da62: MOV EBX, [R14+RCX]
    mov x16, x14
    add x16, x16, x21
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_261
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_261
L_tso_ok_261:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_261:
    // 0x7da66: CMP EBX, 0x7fffffff
    movz w16, #0xffff
    movk w16, #0x7fff, lsl #16
    cmp w20, w16
    // 0x7da6c: JE .-210
    b.eq L_fn_0x7b330_loc_0x7d9a0

L_fn_0x7b330_loc_0x7da72:
    // 0x7da72: MOVSXD RCX, [R14+RCX+0x4]
    mov x16, x14
    add x16, x16, x21
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_262
    ldrsw x21, [x28, x16]
    dmb ishld
    b L_tso_done_262
L_tso_ok_262:
    add x7, x28, x16
    ldapr w21, [x7]
    sxtw x21, w21
L_tso_done_262:
    // 0x7da77: MOV [RBP-0x40], ESI
    mov x16, x25
    sub x16, x16, #64
    str w23, [x28, x16]
    // 0x7da7a: MOVSXD RSI, EAX
    sxtw x23, w19

L_fn_0x7b330_loc_0x7da7d:
    // 0x7da7d: MOV RDX, [RBP-0x70]
    mov x16, x25
    sub x16, x16, #112
    ldr x22, [x28, x16]
    // 0x7da81: MOV RDI, R12
    mov x24, x12
    // 0x7da84: MOV R8, R11
    mov x8, x11
    // 0x7da87: XOR R9L, R9L
    eor w9, w9, w9
    tst w9, w9
    // 0x7da8a: CALL .+55233
    sub x26, x26, #8
    movz x16, #0xda8f, lsl #0
    movk x16, #0x7, lsl #16
    str x16, [x28, x26]
    bl _fn_0x8b250
    // 0x7da8f: MOV R11, [RBP-0x48]
    mov x16, x25
    sub x16, x16, #72
    ldr x11, [x28, x16]

L_fn_0x7b330_loc_0x7da93:
    // 0x7da93: ADD EAX, EBX
    adds w19, w19, w20
    // 0x7da95: MOV [RBP-0x5c], EAX
    mov x16, x25
    sub x16, x16, #92
    str w19, [x28, x16]
    // 0x7da98: MOV RDX, [RBP-0x70]
    mov x16, x25
    sub x16, x16, #112
    ldr x22, [x28, x16]
    // 0x7da9c: CMP EDX, 0x3
    cmp w22, #3
    // 0x7da9f: JL .-131
    b.lt L_fn_0x7b330_loc_0x7da22

L_fn_0x7b330_loc_0x7daa5:
    // 0x7daa5: LEA EAX, [RDX-0x3]
    mov x16, x22
    sub x16, x16, #3
    mov w19, w16
    // 0x7daa8: CMP EAX, 0xfe
    cmp w19, #254
    // 0x7daad: JG .+17
    b.gt L_fn_0x7b330_loc_0x7dac0

L_fn_0x7b330_loc_0x7daaf:
    // 0x7daaf: CDQE
    sxtw x19, w19
    // 0x7dab1: MOV EAX, [R11+4*RAX+0x6c0c]
    mov x16, x11
    add x16, x16, x19, lsl #2
    movz x7, #0x6c0c
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_263
    ldr w19, [x28, x16]
    dmb ishld
    b L_tso_done_263
L_tso_ok_263:
    add x6, x28, x16
    ldapr w19, [x6]
L_tso_done_263:
    // 0x7dab9: JMP .+37
    b L_fn_0x7b330_loc_0x7dae0

L_fn_0x7b330_loc_0x7dac0:
    // 0x7dac0: LEA EAX, [RDX+0xfffffefe]
    mov x16, x22
    sub x16, x16, #258
    mov w19, w16
    // 0x7dac6: SHR EAX, 0x6
    mov w4, w19
    lsr x0, x4, #6
    ubfx x2, x4, #5, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w19, w0
    // 0x7dac9: INC EAX
    cset w2, cs
    adds w19, w19, #1
    rmif x2, #63, #2
    // 0x7dacb: LZCNT ECX, EAX
    mov w0, w19
    clz w1, w0
    cmp w0, #0
    ccmp w1, #0, #0, ne
    mov w21, w1
    // 0x7dacf: MOV EAX, 0x8a0
    mov w19, #0x8a0
    // 0x7dad4: SHL ECX, 0x6
    mov w4, w21
    lsl x0, x4, #6
    ubfx x2, x0, #32, #1
    eor x3, x0, x0, lsr #1
    ubfx x3, x3, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x7dad7: SUB EAX, ECX
    subs w19, w19, w21
    // 0x7dad9: ADD EAX, [R11+0x7008]
    mov x16, x11
    movz x7, #0x7008
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_264
    ldr w16, [x28, x16]
    dmb ishld
    b L_tso_done_264
L_tso_ok_264:
    add x6, x28, x16
    ldapr w16, [x6]
L_tso_done_264:
    adds w19, w19, w16
    cfinv

L_fn_0x7b330_loc_0x7dae0:
    // 0x7dae0: MOV ECX, [RBP-0x5c]
    mov x16, x25
    sub x16, x16, #92
    ldr w21, [x28, x16]
    // 0x7dae3: MOV RDX, [RBP-0x70]
    mov x16, x25
    sub x16, x16, #112
    ldr x22, [x28, x16]
    // 0x7dae7: ADD ECX, EAX
    adds w21, w21, w19
    // 0x7dae9: MOV EAX, 0x3
    mov w19, #0x3
    // 0x7daee: MOV [RBP-0x5c], ECX
    mov x16, x25
    sub x16, x16, #92
    str w21, [x28, x16]
    cfinv

L_fn_0x7b330_loc_0x7daf1:
    // 0x7daf1: MOVSXD RCX, [RBP-0x40]
    mov x16, x25
    sub x16, x16, #64
    ldrsw x21, [x28, x16]
    // 0x7daf5: MOV ESI, R13L
    mov w23, w13
    // 0x7daf8: XOR R9L, R9L
    eor w9, w9, w9
    tst w9, w9
    // 0x7dafb: XOR R10L, R10L
    eor w10, w10, w10
    tst w10, w10
    // 0x7dafe: SUB ESI, EDX
    subs w23, w23, w22
    // 0x7db00: LEA EDX, [8*RAX]
    lsl x16, x19, #3
    mov w22, w16
    // 0x7db07: MOV [RBP+0xffffff4c], ESI
    mov x16, x25
    sub x16, x16, #180
    str w23, [x28, x16]
    // 0x7db0d: MOV [RBP+0xfffffdb8], RDX
    mov x16, x25
    sub x16, x16, #584
    str x22, [x28, x16]
    // 0x7db14: LEA EDX, [8*RAX+0xfffffffe]
    lsl x16, x19, #3
    sub x16, x16, #2
    mov w22, w16
    // 0x7db1b: LEA EAX, [8*RAX+0x7]
    lsl x16, x19, #3
    add x16, x16, #7
    mov w19, w16
    // 0x7db22: LEA R8, [RCX+2*RCX]
    mov x16, x21
    add x16, x16, x21, lsl #1
    mov x8, x16
    // 0x7db26: MOV [RBP+0xfffffd70], RAX
    mov x16, x25
    sub x16, x16, #656
    str x19, [x28, x16]
    // 0x7db2d: MOV [RBP+0xfffffb88], RDX
    mov x16, x25
    sub x16, x16, #1144
    str x22, [x28, x16]
    // 0x7db34: SHL R8, 0x4
    lsl x0, x8, #4
    ubfx x2, x8, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x8, x0
    // 0x7db38: LEA RAX, [R14+R8+0x4]
    mov x16, x14
    add x16, x16, x8
    add x16, x16, #4
    mov x19, x16
    // 0x7db3d: MOV [RBP+0xfffffdc0], R8
    mov x16, x25
    sub x16, x16, #576
    str x8, [x28, x16]
    // 0x7db44: MOV [RBP+0xffffff78], RAX
    mov x16, x25
    sub x16, x16, #136
    str x19, [x28, x16]
    // 0x7db4b: JMP .+416
    cfinv
    b L_fn_0x7b330_loc_0x7dcf0

L_fn_0x7b330_loc_0x7db50:
    // 0x7db50: LEA ECX, [RDX+RDI-0x2]
    mov x16, x22
    add x16, x16, x24
    sub x16, x16, #2
    mov w21, w16
    // 0x7db54: MOV EDX, [R11+0x6004]
    mov x16, x11
    movz x7, #0x6004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_265
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_265
L_tso_ok_265:
    add x6, x28, x16
    ldapr w22, [x6]
L_tso_done_265:
    // 0x7db5b: MOVSXD RCX, ECX
    sxtw x21, w21
    // 0x7db5e: AND EDX, R13L
    ands w22, w22, w13
    // 0x7db61: SHL RDX, 0xa
    lsl x0, x22, #10
    ubfx x2, x22, #54, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x22, x0
    // 0x7db65: ADD RDX, R11
    adds x22, x22, x11
    // 0x7db68: MOV ECX, [RDX+4*RCX+0x4004]
    mov x16, x22
    add x16, x16, x21, lsl #2
    movz x7, #0x4004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_266
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_266
L_tso_ok_266:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_266:
    // 0x7db6f: JMP .+34
    cfinv
    b L_fn_0x7b330_loc_0x7db93

L_fn_0x7b330_loc_0x7db71:
    // 0x7db71: LEA ECX, [RDI+0xfffffef8]
    mov x16, x24
    sub x16, x16, #264
    mov w21, w16
    // 0x7db77: SHR ECX, 0x6
    mov w4, w21
    lsr x0, x4, #6
    ubfx x2, x4, #5, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x7db7a: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7db7c: LZCNT ESI, ECX
    mov w0, w21
    clz w1, w0
    cmp w0, #0
    ccmp w1, #0, #0, ne
    mov w23, w1
    // 0x7db80: MOV ECX, 0x8a0
    mov w21, #0x8a0
    // 0x7db85: SHL ESI, 0x6
    mov w4, w23
    lsl x0, x4, #6
    ubfx x2, x0, #32, #1
    eor x3, x0, x0, lsr #1
    ubfx x3, x3, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w23, w0
    // 0x7db88: SUB ECX, ESI
    subs w21, w21, w23
    // 0x7db8a: ADD ECX, [R11+0x6c08]
    mov x16, x11
    movz x7, #0x6c08
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_267
    ldr w16, [x28, x16]
    dmb ishld
    b L_tso_done_267
L_tso_ok_267:
    add x6, x28, x16
    ldapr w16, [x6]
L_tso_done_267:
    adds w21, w21, w16
    cfinv

L_fn_0x7b330_loc_0x7db91:
    // 0x7db91: ADD ECX, EDX
    adds w21, w21, w22
    cfinv

L_fn_0x7b330_loc_0x7db93:
    // 0x7db93: MOV EDX, [RBP-0x4c]
    mov x16, x25
    sub x16, x16, #76
    ldr w22, [x28, x16]
    // 0x7db96: ADD R13L, R12L
    adds w13, w13, w12
    // 0x7db99: ADD ECX, EAX
    adds w21, w21, w19
    // 0x7db9b: ADD R13L, EDI
    adds w13, w13, w24
    // 0x7db9e: CMP EDX, R13L
    cmp w22, w13
    // 0x7dba1: CMOVL EDX, R13L
    csel w22, w13, w22, lt
    // 0x7dba5: IMUL R13L, [RBP-0x58]
    mov x16, x25
    sub x16, x16, #88
    ldr w1, [x28, x16]
    smull x0, w13, w1
    cmp x0, w0, sxtw
    cset w2, ne
    mov w13, w0
    orr w2, w2, w2, lsl #1
    rmif x2, #0, #3
    // 0x7dbaa: MOV [RBP-0x4c], EDX
    mov x16, x25
    sub x16, x16, #76
    str w22, [x28, x16]
    // 0x7dbad: MOVSXD RAX, R13L
    sxtw x19, w13
    // 0x7dbb0: LEA RAX, [RAX+2*RAX]
    mov x16, x19
    add x16, x16, x19, lsl #1
    mov x19, x16
    // 0x7dbb4: SHL RAX, 0x4
    lsl x0, x19, #4
    ubfx x2, x19, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x19, x0
    // 0x7dbb8: CMP ECX, [R14+RAX]
    mov x16, x14
    add x16, x16, x19
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_268
    ldr w16, [x28, x16]
    dmb ishld
    b L_tso_done_268
L_tso_ok_268:
    add x7, x28, x16
    ldapr w16, [x7]
L_tso_done_268:
    cmp w21, w16
    // 0x7dbbc: JGE .+245
    b.ge L_fn_0x7b330_loc_0x7dcb7

L_fn_0x7b330_loc_0x7dbc2:
    // 0x7dbc2: LEA RDX, [R14+RAX]
    mov x16, x14
    add x16, x16, x19
    mov x22, x16
    // 0x7dbc6: MOV RSI, [RBP+0xfffffef8]
    mov x16, x25
    sub x16, x16, #264
    ldr x23, [x28, x16]
    // 0x7dbcd: SHL EDI, 0x8
    mov w4, w24
    lsl x0, x4, #8
    ubfx x2, x0, #32, #1
    eor x3, x0, x0, lsr #1
    ubfx x3, x3, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7dbd0: MOV [RDX], ECX
    mov x16, x22
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_269
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_269
L_tso_ok_269:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_269:
    // 0x7dbd2: MOV RCX, [RBP-0x70]
    mov x16, x25
    sub x16, x16, #112
    ldr x21, [x28, x16]
    // 0x7dbd6: MOV RDX, [RBP+0xffffff78]
    mov x16, x25
    sub x16, x16, #136
    ldr x22, [x28, x16]
    // 0x7dbdd: OR EDI, R12L
    orr w24, w24, w12
    tst w24, w24
    // 0x7dbe0: MOV [R14+RAX+0x20], ESI
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #32
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_270
    dmb ish
    str w23, [x28, x16]
    b L_tso_done_270
L_tso_ok_270:
    add x7, x28, x16
    stlr w23, [x7]
L_tso_done_270:
    // 0x7dbe5: MOV R10L, ESI
    mov w10, w23
    // 0x7dbe8: MOV [R14+RAX+0x24], ECX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #36
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_271
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_271
L_tso_ok_271:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_271:
    // 0x7dbed: MOV ECX, [RDX]
    mov x16, x22
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_272
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_272
L_tso_ok_272:
    add x7, x28, x16
    ldapr w21, [x7]
L_tso_done_272:
    // 0x7dbef: MOV [RBP+0xffffff28], ECX
    mov x16, x25
    sub x16, x16, #216
    str w21, [x28, x16]
    // 0x7dbf5: MOV ECX, [RDX+0x4]
    mov x16, x22
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_273
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_273
L_tso_ok_273:
    add x7, x28, x16
    ldapr w21, [x7]
L_tso_done_273:
    // 0x7dbf8: MOV [RBP+0xffffff2c], ECX
    mov x16, x25
    sub x16, x16, #212
    str w21, [x28, x16]
    // 0x7dbfe: MOV ECX, [RDX+0x8]
    mov x16, x22
    add x16, x16, #8
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_274
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_274
L_tso_ok_274:
    add x7, x28, x16
    ldapr w21, [x7]
L_tso_done_274:
    // 0x7dc01: MOV [RBP+0xffffff30], ECX
    mov x16, x25
    sub x16, x16, #208
    str w21, [x28, x16]
    // 0x7dc07: MOV ECX, [RDX+0xc]
    mov x16, x22
    add x16, x16, #12
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_275
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_275
L_tso_ok_275:
    add x7, x28, x16
    ldapr w21, [x7]
L_tso_done_275:
    // 0x7dc0a: MOV [RBP+0xffffff34], ECX
    mov x16, x25
    sub x16, x16, #204
    str w21, [x28, x16]
    // 0x7dc10: MOV ECX, [RDX+0x10]
    mov x16, x22
    add x16, x16, #16
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_276
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_276
L_tso_ok_276:
    add x7, x28, x16
    ldapr w21, [x7]
L_tso_done_276:
    // 0x7dc13: MOV [RBP+0xffffff38], ECX
    mov x16, x25
    sub x16, x16, #200
    str w21, [x28, x16]
    // 0x7dc19: MOV ECX, [RDX+0x14]
    mov x16, x22
    add x16, x16, #20
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_277
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_277
L_tso_ok_277:
    add x7, x28, x16
    ldapr w21, [x7]
L_tso_done_277:
    // 0x7dc1c: MOV [RBP+0xffffff3c], ECX
    mov x16, x25
    sub x16, x16, #196
    str w21, [x28, x16]
    // 0x7dc22: MOV ECX, [RDX+0x18]
    mov x16, x22
    add x16, x16, #24
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_278
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_278
L_tso_ok_278:
    add x7, x28, x16
    ldapr w21, [x7]
L_tso_done_278:
    // 0x7dc25: MOV EDX, [RBP-0x40]
    mov x16, x25
    sub x16, x16, #64
    ldr w22, [x28, x16]
    // 0x7dc28: MOV [RBP+0xffffff40], ECX
    mov x16, x25
    sub x16, x16, #192
    str w21, [x28, x16]
    // 0x7dc2e: MOV ECX, [RBP+4*R9+0xffffff28]
    mov x16, x25
    add x16, x16, x9, lsl #2
    sub x16, x16, #216
    ldr w21, [x28, x16]
    // 0x7dc36: Prefix(0xc4) Prefix(0xa1) Prefix(0x78) VMOVUPS X0, [RBP+4*R9-0xf8]
    mov x16, x25
    add x16, x16, x9, lsl #2
    sub x16, x16, #248
    ldr q0, [x28, x16]
    movi v16.16b, #0
    // 0x7dc40: Prefix(0xc4) Prefix(0xa1) Prefix(0x78) VMOVUPS X1, [RBP+4*R9-0xe8]
    mov x16, x25
    add x16, x16, x9, lsl #2
    sub x16, x16, #232
    ldr q1, [x28, x16]
    movi v17.16b, #0
    // 0x7dc4a: Prefix(0xc4) Prefix(0xa1) Prefix(0x78) VMOVUPS [RBP+4*R9-0xf4], X0
    mov x16, x25
    add x16, x16, x9, lsl #2
    sub x16, x16, #244
    str q0, [x28, x16]
    // 0x7dc54: Prefix(0xc4) Prefix(0xa1) Prefix(0x78) VMOVUPS [RBP+4*R9-0xe4], X1
    mov x16, x25
    add x16, x16, x9, lsl #2
    sub x16, x16, #228
    str q1, [x28, x16]
    // 0x7dc5e: MOV [RBP+0xffffff28], ECX
    mov x16, x25
    sub x16, x16, #216
    str w21, [x28, x16]
    // 0x7dc64: MOV [R14+RAX+0x4], ECX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_279
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_279
L_tso_ok_279:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_279:
    // 0x7dc69: MOV ECX, [RBP+0xffffff2c]
    mov x16, x25
    sub x16, x16, #212
    ldr w21, [x28, x16]
    // 0x7dc6f: MOV [R14+RAX+0x8], ECX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #8
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_280
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_280
L_tso_ok_280:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_280:
    // 0x7dc74: MOV ECX, [RBP+0xffffff30]
    mov x16, x25
    sub x16, x16, #208
    ldr w21, [x28, x16]
    // 0x7dc7a: MOV [R14+RAX+0xc], ECX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #12
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_281
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_281
L_tso_ok_281:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_281:
    // 0x7dc7f: MOV ECX, [RBP+0xffffff34]
    mov x16, x25
    sub x16, x16, #204
    ldr w21, [x28, x16]
    // 0x7dc85: MOV [R14+RAX+0x10], ECX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #16
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_282
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_282
L_tso_ok_282:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_282:
    // 0x7dc8a: MOV ECX, [RBP+0xffffff38]
    mov x16, x25
    sub x16, x16, #200
    ldr w21, [x28, x16]
    // 0x7dc90: MOV [R14+RAX+0x14], ECX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #20
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_283
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_283
L_tso_ok_283:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_283:
    // 0x7dc95: MOV ECX, [RBP+0xffffff3c]
    mov x16, x25
    sub x16, x16, #196
    ldr w21, [x28, x16]
    // 0x7dc9b: MOV [R14+RAX+0x18], ECX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #24
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_284
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_284
L_tso_ok_284:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_284:
    // 0x7dca0: MOV ECX, [RBP+0xffffff40]
    mov x16, x25
    sub x16, x16, #192
    ldr w21, [x28, x16]
    // 0x7dca6: MOV [R14+RAX+0x1c], ECX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #28
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_285
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_285
L_tso_ok_285:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_285:
    // 0x7dcab: MOV [R14+RAX+0x28], EDI
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #40
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_286
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_286
L_tso_ok_286:
    add x7, x28, x16
    stlr w24, [x7]
L_tso_done_286:
    // 0x7dcb0: MOV [R14+RAX+0x2c], EDX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #44
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_287
    dmb ish
    str w22, [x28, x16]
    b L_tso_done_287
L_tso_ok_287:
    add x7, x28, x16
    stlr w22, [x7]
L_tso_done_287:
    // 0x7dcb5: JMP .+10
    cfinv
    b L_fn_0x7b330_loc_0x7dcc1

L_fn_0x7b330_loc_0x7dcb7:
    // 0x7dcb7: MOV RAX, [RBP+0xfffffef8]
    mov x16, x25
    sub x16, x16, #264
    ldr x19, [x28, x16]
    // 0x7dcbe: MOV R10L, EAX
    mov w10, w19

L_fn_0x7b330_loc_0x7dcc1:
    // 0x7dcc1: MOV RDX, [RBP-0x38]
    mov x16, x25
    sub x16, x16, #56
    ldr x22, [x28, x16]
    // 0x7dcc5: MOV R12, [RBP+0xffffff70]
    mov x16, x25
    sub x16, x16, #144
    ldr x12, [x28, x16]
    // 0x7dccc: INC R9
    cset w2, cs
    adds x9, x9, #1
    rmif x2, #63, #2
    // 0x7dccf: CMP R9, 0x7
    cmp x9, #7
    // 0x7dcd3: JNE .+27
    b.ne L_fn_0x7b330_loc_0x7dcf0

L_fn_0x7b330_loc_0x7dcd5:
    // 0x7dcd5: JMP .+3522
    b L_fn_0x7b330_loc_0x7ea9c

L_fn_0x7b330_loc_0x7dcda:
    // 0x7dcda: MOV RBX, [RBP+0xfffffee0]
    mov x16, x25
    sub x16, x16, #288
    ldr x20, [x28, x16]
    // 0x7dce1: JMP .+100
    b L_fn_0x7b330_loc_0x7dd47

L_fn_0x7b330_loc_0x7dcf0:
    // 0x7dcf0: LEA RAX, [R14+R8]
    mov x16, x14
    add x16, x16, x8
    mov x19, x16
    // 0x7dcf4: MOV RDX, R15
    mov x22, x15
    // 0x7dcf7: MOVSXD RCX, [RAX+4*R9+0x4]
    mov x16, x19
    add x16, x16, x9, lsl #2
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_288
    ldrsw x21, [x28, x16]
    dmb ishld
    b L_tso_done_288
L_tso_ok_288:
    add x7, x28, x16
    ldapr w21, [x7]
    sxtw x21, w21
L_tso_done_288:
    // 0x7dcfc: SUB RDX, RCX
    subs x22, x22, x21
    // 0x7dcff: MOV [RBP+0xfffffe70], RCX
    mov x16, x25
    sub x16, x16, #400
    str x21, [x28, x16]
    // 0x7dd06: MOV ESI, [RDX]
    mov x16, x22
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_289
    ldr w23, [x28, x16]
    dmb ishld
    b L_tso_done_289
L_tso_ok_289:
    add x7, x28, x16
    ldapr w23, [x7]
L_tso_done_289:
    // 0x7dd08: XOR ESI, [RBP+0xfffffe98]
    mov x16, x25
    sub x16, x16, #360
    ldr w16, [x28, x16]
    eor w23, w23, w16
    tst w23, w23
    // 0x7dd0e: JE .+32
    cfinv
    b.eq L_fn_0x7b330_loc_0x7dd30

L_fn_0x7b330_loc_0x7dd10:
    // 0x7dd10: XOR ECX, ECX
    eor w21, w21, w21
    tst w21, w21
    // 0x7dd12: TEST SI, SI
    and w17, w23, #0xffff
    and w16, w23, #0xffff
    lsl w17, w17, #16
    ands w17, w17, w16, lsl #16
    // 0x7dd15: JNE .+200
    cfinv
    b.ne L_fn_0x7b330_loc_0x7dde3

L_fn_0x7b330_loc_0x7dd1b:
    // 0x7dd1b: XOR ECX, ECX
    eor w21, w21, w21
    tst w21, w21
    // 0x7dd1d: TEST ESI, 0xffffff
    movz w16, #0xffff
    movk w16, #0xff, lsl #16
    tst w23, w16
    // 0x7dd23: SETE CL
    cset w16, eq
    bfi x21, x16, #0, #8
    // 0x7dd26: OR ECX, 0x2
    mov w16, #0x2
    orr w21, w21, w16
    tst w21, w21
    // 0x7dd29: JMP .+181
    cfinv
    b L_fn_0x7b330_loc_0x7dde3

L_fn_0x7b330_loc_0x7dd30:
    // 0x7dd30: MOV RBX, [RBP+0xfffffee0]
    mov x16, x25
    sub x16, x16, #288
    ldr x20, [x28, x16]
    // 0x7dd37: ADD RDX, 0x4
    adds x22, x22, #4
    // 0x7dd3b: CMP [RBP+0xfffffeb0], RBX
    mov x16, x25
    sub x16, x16, #336
    ldr x17, [x28, x16]
    cmp x17, x20
    // 0x7dd42: MOV RCX, RBX
    mov x21, x20
    // 0x7dd45: JAE .+61
    b.cs L_fn_0x7b330_loc_0x7dd84

L_fn_0x7b330_loc_0x7dd47:
    // 0x7dd47: SUB RCX, RBX
    subs x21, x21, x20
    // 0x7dd4a: MOVSXD RSI, ECX
    sxtw x23, w21
    // 0x7dd4d: LEA RDI, [RBX+RSI]
    mov x16, x20
    add x16, x16, x23
    mov x24, x16
    // 0x7dd51: CMP RDI, [RBP+0xfffffed8]
    mov x16, x25
    sub x16, x16, #296
    ldr x16, [x28, x16]
    cmp x24, x16
    // 0x7dd58: JAE .+130
    b.cs L_fn_0x7b330_loc_0x7dde0

L_fn_0x7b330_loc_0x7dd5e:
    // 0x7dd5e: DATA16 NOP
    nop

L_fn_0x7b330_loc_0x7dd60:
    // 0x7dd60: MOVZX ECX, [RDI]
    mov x16, x24
    add x7, x28, x16
    ldaprb w21, [x7]
    // 0x7dd63: CMP CL, [RDX+RSI]
    and w17, w21, #0xff
    mov x16, x22
    add x16, x16, x23
    add x7, x28, x16
    ldaprb w16, [x7]
    lsl w17, w17, #24
    subs w17, w17, w16, lsl #24
    // 0x7dd66: JNE .+107
    b.ne L_fn_0x7b330_loc_0x7ddd3

L_fn_0x7b330_loc_0x7dd68:
    // 0x7dd68: MOV RDI, [RBP+0xfffffee0]
    mov x16, x25
    sub x16, x16, #288
    ldr x24, [x28, x16]
    // 0x7dd6f: LEA ECX, [RSI+0x1]
    mov x16, x23
    add x16, x16, #1
    mov w21, w16
    // 0x7dd72: MOVSXD RSI, ECX
    sxtw x23, w21
    // 0x7dd75: LEA RDI, [RDI+RSI]
    mov x16, x24
    add x16, x16, x23
    mov x24, x16
    // 0x7dd79: CMP RDI, [RBP+0xfffffed8]
    mov x16, x25
    sub x16, x16, #296
    ldr x16, [x28, x16]
    cmp x24, x16
    // 0x7dd80: JB .-34
    b.cc L_fn_0x7b330_loc_0x7dd60

L_fn_0x7b330_loc_0x7dd82:
    // 0x7dd82: JMP .+92
    b L_fn_0x7b330_loc_0x7dde0

L_fn_0x7b330_loc_0x7dd84:
    // 0x7dd84: MOV RSI, [RDX]
    mov x16, x22
    add x7, x16, #7
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_290
    ldr x23, [x28, x16]
    dmb ishld
    b L_tso_done_290
L_tso_ok_290:
    add x7, x28, x16
    ldapr x23, [x7]
L_tso_done_290:
    // 0x7dd87: MOV RCX, RBX
    mov x21, x20
    // 0x7dd8a: XOR RSI, [RBX]
    mov x16, x20
    add x7, x16, #7
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_291
    ldr x16, [x28, x16]
    dmb ishld
    b L_tso_done_291
L_tso_ok_291:
    add x7, x28, x16
    ldapr x16, [x7]
L_tso_done_291:
    eor x23, x23, x16
    tst x23, x23
    // 0x7dd8d: JNE .+54
    cfinv
    b.ne L_fn_0x7b330_loc_0x7ddc5

L_fn_0x7b330_loc_0x7dd8f:
    // 0x7dd8f: MOV RCX, [RBP+0xfffffd78]
    mov x16, x25
    sub x16, x16, #648
    ldr x21, [x28, x16]
    // 0x7dd96: MOV RDI, RDX
    mov x24, x22
    // 0x7dd99: SUB RDI, RBX
    subs x24, x24, x20
    // 0x7dd9c: NOP [RAX]
    nop

L_fn_0x7b330_loc_0x7dda0:
    // 0x7dda0: CMP RCX, [RBP+0xfffffeb0]
    mov x16, x25
    sub x16, x16, #336
    ldr x16, [x28, x16]
    cmp x21, x16
    // 0x7dda7: JA .-211
    b.hi L_fn_0x7b330_loc_0x7dcda

L_fn_0x7b330_loc_0x7ddad:
    // 0x7ddad: MOV RSI, [RCX+RDI]
    mov x16, x21
    add x16, x16, x24
    add x7, x16, #7
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_292
    ldr x23, [x28, x16]
    dmb ishld
    b L_tso_done_292
L_tso_ok_292:
    add x7, x28, x16
    ldapr x23, [x7]
L_tso_done_292:
    // 0x7ddb1: XOR RSI, [RCX]
    mov x16, x21
    add x7, x16, #7
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_293
    ldr x16, [x28, x16]
    dmb ishld
    b L_tso_done_293
L_tso_ok_293:
    add x7, x28, x16
    ldapr x16, [x7]
L_tso_done_293:
    eor x23, x23, x16
    tst x23, x23
    // 0x7ddb4: LEA RCX, [RCX+0x8]
    mov x16, x21
    add x16, x16, #8
    mov x21, x16
    // 0x7ddb8: JE .-26
    cfinv
    b.eq L_fn_0x7b330_loc_0x7dda0

L_fn_0x7b330_loc_0x7ddba:
    // 0x7ddba: MOV RBX, [RBP+0xfffffee0]
    mov x16, x25
    sub x16, x16, #288
    ldr x20, [x28, x16]
    // 0x7ddc1: ADD RCX, -0x8
    movz x16, #0xfff8, lsl #0
    movk x16, #0xffff, lsl #16
    movk x16, #0xffff, lsl #32
    movk x16, #0xffff, lsl #48
    adds x21, x21, x16
    cfinv

L_fn_0x7b330_loc_0x7ddc5:
    // 0x7ddc5: TZCNT RDX, RSI
    mov x0, x23
    rbit x1, x0
    clz x1, x1
    cmp x0, #0
    ccmp x1, #0, #0, ne
    mov x22, x1
    // 0x7ddca: SUB ECX, EBX
    subs w21, w21, w20
    // 0x7ddcc: SHR EDX, 0x3
    mov w4, w22
    lsr x0, x4, #3
    ubfx x2, x4, #2, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w22, w0
    // 0x7ddcf: ADD ECX, EDX
    adds w21, w21, w22
    // 0x7ddd1: JMP .+13
    cfinv
    b L_fn_0x7b330_loc_0x7dde0

L_fn_0x7b330_loc_0x7ddd3:
    // 0x7ddd3: MOV ECX, ESI
    mov w21, w23
    // 0x7ddd5: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7dde0:
    // 0x7dde0: ADD ECX, 0x4
    adds w21, w21, #4
    cfinv

L_fn_0x7b330_loc_0x7dde3:
    // 0x7dde3: MOV RSI, [RBP+0xfffffe70]
    mov x16, x25
    sub x16, x16, #400
    ldr x23, [x28, x16]
    // 0x7ddea: CMP ECX, ESI
    cmp w21, w23
    // 0x7ddec: MOV EDX, ESI
    mov w22, w23
    // 0x7ddee: CMOVLE EDX, ECX
    csel w22, w21, w22, le
    // 0x7ddf1: CMP ESI, 0x8
    cmp w23, #8
    // 0x7ddf4: CMOVGE EDX, ECX
    csel w22, w21, w22, ge
    // 0x7ddf7: CMP EDX, R10L
    cmp w22, w10
    // 0x7ddfa: JLE .+116
    b.le L_fn_0x7b330_loc_0x7de70

L_fn_0x7b330_loc_0x7ddfc:
    // 0x7ddfc: MOV RCX, [RBP+0xffffff50]
    mov x16, x25
    sub x16, x16, #176
    ldr x21, [x28, x16]
    // 0x7de03: MOV ESI, [RBP-0x4c]
    mov x16, x25
    sub x16, x16, #76
    ldr w23, [x28, x16]
    // 0x7de06: MOV R8, R9
    mov x8, x9
    // 0x7de09: LEA R13L, [RDX+RCX]
    mov x16, x22
    add x16, x16, x21
    mov w13, w16
    // 0x7de0d: CMP ESI, R13L
    cmp w23, w13
    // 0x7de10: CMOVL ESI, R13L
    csel w23, w13, w23, lt
    // 0x7de14: SHL R8, 0x5
    lsl x0, x8, #5
    ubfx x2, x8, #59, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x8, x0
    // 0x7de18: MOV [RBP-0x4c], ESI
    mov x16, x25
    sub x16, x16, #76
    str w23, [x28, x16]
    // 0x7de1b: MOV RSI, RDX
    mov x23, x22
    // 0x7de1e: ADD EDX, -0x9
    movz w16, #0xfff7
    movk w16, #0xffff, lsl #16
    adds w22, w22, w16
    // 0x7de21: MOV [RBP+0xfffffef8], RSI
    mov x16, x25
    sub x16, x16, #264
    str x23, [x28, x16]
    // 0x7de28: JS .+92
    cfinv
    b.mi L_fn_0x7b330_loc_0x7de86

L_fn_0x7b330_loc_0x7de2a:
    // 0x7de2a: MOV ESI, [R11+0x6004]
    mov x16, x11
    movz x7, #0x6004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_294
    ldr w23, [x28, x16]
    dmb ishld
    b L_tso_done_294
L_tso_ok_294:
    add x6, x28, x16
    ldapr w23, [x6]
L_tso_done_294:
    // 0x7de31: MOV RCX, [RBP+0xfffffd70]
    mov x16, x25
    sub x16, x16, #656
    ldr x21, [x28, x16]
    // 0x7de38: MOV R15, [RBP-0x70]
    mov x16, x25
    sub x16, x16, #112
    ldr x15, [x28, x16]
    // 0x7de3c: AND ESI, [RBP+0xffffff4c]
    mov x16, x25
    sub x16, x16, #180
    ldr w16, [x28, x16]
    ands w23, w23, w16
    // 0x7de42: LEA ECX, [RCX+R8]
    mov x16, x21
    add x16, x16, x8
    mov w21, w16
    // 0x7de46: MOVSXD RCX, ECX
    sxtw x21, w21
    // 0x7de49: SHL RSI, 0xa
    lsl x0, x23, #10
    ubfx x2, x23, #54, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x23, x0
    // 0x7de4d: ADD RSI, R11
    adds x23, x23, x11
    // 0x7de50: CMP EDX, 0xfe
    cmp w22, #254
    // 0x7de56: MOV ECX, [RSI+4*RCX+0x4004]
    mov x16, x23
    add x16, x16, x21, lsl #2
    movz x7, #0x4004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_295
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_295
L_tso_ok_295:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_295:
    // 0x7de5d: JG .+92
    b.gt L_fn_0x7b330_loc_0x7debb

L_fn_0x7b330_loc_0x7de5f:
    // 0x7de5f: MOVSXD RDX, EDX
    sxtw x22, w22
    // 0x7de62: MOV ESI, [R11+4*RDX+0x680c]
    mov x16, x11
    add x16, x16, x22, lsl #2
    movz x7, #0x680c
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_296
    ldr w23, [x28, x16]
    dmb ishld
    b L_tso_done_296
L_tso_ok_296:
    add x6, x28, x16
    ldapr w23, [x6]
L_tso_done_296:
    // 0x7de6a: JMP .+118
    b L_fn_0x7b330_loc_0x7dee2

L_fn_0x7b330_loc_0x7de70:
    // 0x7de70: MOV RDX, [RBP-0x38]
    mov x16, x25
    sub x16, x16, #56
    ldr x22, [x28, x16]
    // 0x7de74: INC R9
    cset w2, cs
    adds x9, x9, #1
    rmif x2, #63, #2
    // 0x7de77: CMP R9, 0x7
    cmp x9, #7
    // 0x7de7b: JNE .-401
    b.ne L_fn_0x7b330_loc_0x7dcf0

L_fn_0x7b330_loc_0x7de81:
    // 0x7de81: JMP .+3094
    b L_fn_0x7b330_loc_0x7ea9c

L_fn_0x7b330_loc_0x7de86:
    // 0x7de86: MOV EDX, [R11+0x6004]
    mov x16, x11
    movz x7, #0x6004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_297
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_297
L_tso_ok_297:
    add x6, x28, x16
    ldapr w22, [x6]
L_tso_done_297:
    // 0x7de8d: MOV RCX, [RBP+0xfffffb88]
    mov x16, x25
    sub x16, x16, #1144
    ldr x21, [x28, x16]
    // 0x7de94: MOV R15, [RBP-0x70]
    mov x16, x25
    sub x16, x16, #112
    ldr x15, [x28, x16]
    // 0x7de98: AND EDX, [RBP+0xffffff4c]
    mov x16, x25
    sub x16, x16, #180
    ldr w16, [x28, x16]
    ands w22, w22, w16
    // 0x7de9e: LEA ECX, [RCX+R8]
    mov x16, x21
    add x16, x16, x8
    mov w21, w16
    // 0x7dea2: ADD ECX, ESI
    adds w21, w21, w23
    // 0x7dea4: MOVSXD RCX, ECX
    sxtw x21, w21
    // 0x7dea7: SHL RDX, 0xa
    lsl x0, x22, #10
    ubfx x2, x22, #54, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x22, x0
    // 0x7deab: ADD RDX, R11
    adds x22, x22, x11
    // 0x7deae: MOV ESI, [RDX+4*RCX+0x4004]
    mov x16, x22
    add x16, x16, x21, lsl #2
    movz x7, #0x4004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_298
    ldr w23, [x28, x16]
    dmb ishld
    b L_tso_done_298
L_tso_ok_298:
    add x6, x28, x16
    ldapr w23, [x6]
L_tso_done_298:
    // 0x7deb5: MOV RDX, [RBP-0x38]
    mov x16, x25
    sub x16, x16, #56
    ldr x22, [x28, x16]
    // 0x7deb9: JMP .+45
    cfinv
    b L_fn_0x7b330_loc_0x7dee8

L_fn_0x7b330_loc_0x7debb:
    // 0x7debb: MOV RDX, [RBP+0xfffffef8]
    mov x16, x25
    sub x16, x16, #264
    ldr x22, [x28, x16]
    // 0x7dec2: MOV ESI, 0x8a0
    mov w23, #0x8a0
    // 0x7dec7: LEA EDX, [RDX+0xfffffef8]
    mov x16, x22
    sub x16, x16, #264
    mov w22, w16
    // 0x7decd: SHR EDX, 0x6
    mov w4, w22
    lsr x0, x4, #6
    ubfx x2, x4, #5, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w22, w0
    // 0x7ded0: INC EDX
    cset w2, cs
    adds w22, w22, #1
    rmif x2, #63, #2
    // 0x7ded2: LZCNT EDX, EDX
    mov w0, w22
    clz w1, w0
    cmp w0, #0
    ccmp w1, #0, #0, ne
    mov w22, w1
    // 0x7ded6: SHL EDX, 0x6
    mov w4, w22
    lsl x0, x4, #6
    ubfx x2, x0, #32, #1
    eor x3, x0, x0, lsr #1
    ubfx x3, x3, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w22, w0
    // 0x7ded9: SUB ESI, EDX
    subs w23, w23, w22
    // 0x7dedb: ADD ESI, [R11+0x6c08]
    mov x16, x11
    movz x7, #0x6c08
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_299
    ldr w16, [x28, x16]
    dmb ishld
    b L_tso_done_299
L_tso_ok_299:
    add x6, x28, x16
    ldapr w16, [x6]
L_tso_done_299:
    adds w23, w23, w16
    cfinv

L_fn_0x7b330_loc_0x7dee2:
    // 0x7dee2: MOV RDX, [RBP-0x38]
    mov x16, x25
    sub x16, x16, #56
    ldr x22, [x28, x16]
    // 0x7dee6: ADD ESI, ECX
    adds w23, w23, w21
    cfinv

L_fn_0x7b330_loc_0x7dee8:
    // 0x7dee8: ADD ESI, [RBP-0x5c]
    mov x16, x25
    sub x16, x16, #92
    ldr w16, [x28, x16]
    adds w23, w23, w16
    // 0x7deeb: CMP [RBP-0x74], 0x7
    mov x16, x25
    sub x16, x16, #116
    ldr w17, [x28, x16]
    cmp w17, #7
    // 0x7deef: LEA RAX, [RAX+4*R9+0x4]
    mov x16, x19
    add x16, x16, x9, lsl #2
    add x16, x16, #4
    mov x19, x16
    // 0x7def4: MOV [RBP-0x68], R9
    mov x16, x25
    sub x16, x16, #104
    str x9, [x28, x16]
    // 0x7def8: MOV [RBP+0xfffffe00], RAX
    mov x16, x25
    sub x16, x16, #512
    str x19, [x28, x16]
    // 0x7deff: MOV [RBP+0xffffff04], ESI
    mov x16, x25
    sub x16, x16, #252
    str w23, [x28, x16]
    // 0x7df05: JLE .+773
    b.le L_fn_0x7b330_loc_0x7e210

L_fn_0x7b330_loc_0x7df0b:
    // 0x7df0b: MOV EAX, R13L
    mov w19, w13
    // 0x7df0e: IMUL EAX, [RBP-0x58]
    mov x16, x25
    sub x16, x16, #88
    ldr w1, [x28, x16]
    smull x0, w19, w1
    cmp x0, w0, sxtw
    cset w2, ne
    mov w19, w0
    orr w2, w2, w2, lsl #1
    rmif x2, #0, #3
    // 0x7df12: MOV R9, [RBP+0xfffffe70]
    mov x16, x25
    sub x16, x16, #400
    ldr x9, [x28, x16]
    // 0x7df19: CDQE
    sxtw x19, w19
    // 0x7df1b: LEA RAX, [RAX+2*RAX]
    mov x16, x19
    add x16, x16, x19, lsl #1
    mov x19, x16
    // 0x7df1f: SHL RAX, 0x4
    lsl x0, x19, #4
    ubfx x2, x19, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x19, x0
    // 0x7df23: CMP ESI, [R14+RAX]
    mov x16, x14
    add x16, x16, x19
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_300
    ldr w16, [x28, x16]
    dmb ishld
    b L_tso_done_300
L_tso_ok_300:
    add x7, x28, x16
    ldapr w16, [x7]
L_tso_done_300:
    cmp w23, w16
    // 0x7df27: JGE .+243
    b.ge L_fn_0x7b330_loc_0x7e020

L_fn_0x7b330_loc_0x7df2d:
    // 0x7df2d: LEA RCX, [R14+RAX]
    mov x16, x14
    add x16, x16, x19
    mov x21, x16
    // 0x7df31: MOV RDX, [RBP+0xffffff78]
    mov x16, x25
    sub x16, x16, #136
    ldr x22, [x28, x16]
    // 0x7df38: MOV [RCX], ESI
    mov x16, x21
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_301
    dmb ish
    str w23, [x28, x16]
    b L_tso_done_301
L_tso_ok_301:
    add x7, x28, x16
    stlr w23, [x7]
L_tso_done_301:
    // 0x7df3a: MOV RCX, [RBP+0xfffffef8]
    mov x16, x25
    sub x16, x16, #264
    ldr x21, [x28, x16]
    // 0x7df41: MOV [R14+RAX+0x20], ECX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #32
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_302
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_302
L_tso_ok_302:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_302:
    // 0x7df46: MOV [R14+RAX+0x24], R15L
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #36
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_303
    dmb ish
    str w15, [x28, x16]
    b L_tso_done_303
L_tso_ok_303:
    add x7, x28, x16
    stlr w15, [x7]
L_tso_done_303:
    // 0x7df4b: MOV ECX, [RDX]
    mov x16, x22
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_304
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_304
L_tso_ok_304:
    add x7, x28, x16
    ldapr w21, [x7]
L_tso_done_304:
    // 0x7df4d: MOV [RBP+0xffffff28], ECX
    mov x16, x25
    sub x16, x16, #216
    str w21, [x28, x16]
    // 0x7df53: MOV ECX, [RDX+0x4]
    mov x16, x22
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_305
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_305
L_tso_ok_305:
    add x7, x28, x16
    ldapr w21, [x7]
L_tso_done_305:
    // 0x7df56: MOV [RBP+0xffffff2c], ECX
    mov x16, x25
    sub x16, x16, #212
    str w21, [x28, x16]
    // 0x7df5c: MOV ECX, [RDX+0x8]
    mov x16, x22
    add x16, x16, #8
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_306
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_306
L_tso_ok_306:
    add x7, x28, x16
    ldapr w21, [x7]
L_tso_done_306:
    // 0x7df5f: MOV [RBP+0xffffff30], ECX
    mov x16, x25
    sub x16, x16, #208
    str w21, [x28, x16]
    // 0x7df65: MOV ECX, [RDX+0xc]
    mov x16, x22
    add x16, x16, #12
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_307
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_307
L_tso_ok_307:
    add x7, x28, x16
    ldapr w21, [x7]
L_tso_done_307:
    // 0x7df68: MOV [RBP+0xffffff34], ECX
    mov x16, x25
    sub x16, x16, #204
    str w21, [x28, x16]
    // 0x7df6e: MOV ECX, [RDX+0x10]
    mov x16, x22
    add x16, x16, #16
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_308
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_308
L_tso_ok_308:
    add x7, x28, x16
    ldapr w21, [x7]
L_tso_done_308:
    // 0x7df71: MOV [RBP+0xffffff38], ECX
    mov x16, x25
    sub x16, x16, #200
    str w21, [x28, x16]
    // 0x7df77: MOV ECX, [RDX+0x14]
    mov x16, x22
    add x16, x16, #20
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_309
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_309
L_tso_ok_309:
    add x7, x28, x16
    ldapr w21, [x7]
L_tso_done_309:
    // 0x7df7a: MOV [RBP+0xffffff3c], ECX
    mov x16, x25
    sub x16, x16, #196
    str w21, [x28, x16]
    // 0x7df80: MOV ECX, [RDX+0x18]
    mov x16, x22
    add x16, x16, #24
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_310
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_310
L_tso_ok_310:
    add x7, x28, x16
    ldapr w21, [x7]
L_tso_done_310:
    // 0x7df83: MOV RDX, [RBP-0x68]
    mov x16, x25
    sub x16, x16, #104
    ldr x22, [x28, x16]
    // 0x7df87: MOV [RBP+0xffffff40], ECX
    mov x16, x25
    sub x16, x16, #192
    str w21, [x28, x16]
    // 0x7df8d: MOV ECX, [RBP+4*RDX+0xffffff28]
    mov x16, x25
    add x16, x16, x22, lsl #2
    sub x16, x16, #216
    ldr w21, [x28, x16]
    // 0x7df94: Prefix(0xc5) Prefix(0xf8) VMOVUPS X0, [RBP+4*RDX-0xf8]
    mov x16, x25
    add x16, x16, x22, lsl #2
    sub x16, x16, #248
    ldr q0, [x28, x16]
    movi v16.16b, #0
    // 0x7df9d: Prefix(0xc5) Prefix(0xf8) VMOVUPS X1, [RBP+4*RDX-0xe8]
    mov x16, x25
    add x16, x16, x22, lsl #2
    sub x16, x16, #232
    ldr q1, [x28, x16]
    movi v17.16b, #0
    // 0x7dfa6: Prefix(0xc5) Prefix(0xf8) VMOVUPS [RBP+4*RDX-0xf4], X0
    mov x16, x25
    add x16, x16, x22, lsl #2
    sub x16, x16, #244
    str q0, [x28, x16]
    // 0x7dfaf: Prefix(0xc5) Prefix(0xf8) VMOVUPS [RBP+4*RDX-0xe4], X1
    mov x16, x25
    add x16, x16, x22, lsl #2
    sub x16, x16, #228
    str q1, [x28, x16]
    // 0x7dfb8: MOV [RBP+0xffffff28], ECX
    mov x16, x25
    sub x16, x16, #216
    str w21, [x28, x16]
    // 0x7dfbe: MOV [R14+RAX+0x4], ECX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_311
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_311
L_tso_ok_311:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_311:
    // 0x7dfc3: MOV EDX, [RBP-0x40]
    mov x16, x25
    sub x16, x16, #64
    ldr w22, [x28, x16]
    // 0x7dfc6: MOV ECX, [RBP+0xffffff2c]
    mov x16, x25
    sub x16, x16, #212
    ldr w21, [x28, x16]
    // 0x7dfcc: MOV [R14+RAX+0x8], ECX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #8
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_312
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_312
L_tso_ok_312:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_312:
    // 0x7dfd1: MOV ECX, [RBP+0xffffff30]
    mov x16, x25
    sub x16, x16, #208
    ldr w21, [x28, x16]
    // 0x7dfd7: MOV [R14+RAX+0xc], ECX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #12
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_313
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_313
L_tso_ok_313:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_313:
    // 0x7dfdc: MOV ECX, [RBP+0xffffff34]
    mov x16, x25
    sub x16, x16, #204
    ldr w21, [x28, x16]
    // 0x7dfe2: MOV [R14+RAX+0x10], ECX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #16
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_314
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_314
L_tso_ok_314:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_314:
    // 0x7dfe7: MOV ECX, [RBP+0xffffff38]
    mov x16, x25
    sub x16, x16, #200
    ldr w21, [x28, x16]
    // 0x7dfed: MOV [R14+RAX+0x14], ECX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #20
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_315
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_315
L_tso_ok_315:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_315:
    // 0x7dff2: MOV ECX, [RBP+0xffffff3c]
    mov x16, x25
    sub x16, x16, #196
    ldr w21, [x28, x16]
    // 0x7dff8: MOV [R14+RAX+0x18], ECX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #24
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_316
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_316
L_tso_ok_316:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_316:
    // 0x7dffd: MOV ECX, [RBP+0xffffff40]
    mov x16, x25
    sub x16, x16, #192
    ldr w21, [x28, x16]
    // 0x7e003: MOV [R14+RAX+0x1c], ECX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #28
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_317
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_317
L_tso_ok_317:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_317:
    // 0x7e008: MOV RCX, [RBP+0xfffffe00]
    mov x16, x25
    sub x16, x16, #512
    ldr x21, [x28, x16]
    // 0x7e00f: MOV [R14+RAX+0x28], 0x0
    mov w17, #0x0
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #40
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_318
    dmb ish
    str w17, [x28, x16]
    b L_tso_done_318
L_tso_ok_318:
    add x7, x28, x16
    stlr w17, [x7]
L_tso_done_318:
    // 0x7e018: MOV [R14+RAX+0x2c], EDX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #44
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_319
    dmb ish
    str w22, [x28, x16]
    b L_tso_done_319
L_tso_ok_319:
    add x7, x28, x16
    stlr w22, [x7]
L_tso_done_319:
    // 0x7e01d: MOVSXD R9, [RCX]
    mov x16, x21
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_320
    ldrsw x9, [x28, x16]
    dmb ishld
    b L_tso_done_320
L_tso_ok_320:
    add x7, x28, x16
    ldapr w9, [x7]
    sxtw x9, w9
L_tso_done_320:

L_fn_0x7b330_loc_0x7e020:
    // 0x7e020: MOV RAX, [RBP+0xfffffd68]
    mov x16, x25
    sub x16, x16, #664
    ldr x19, [x28, x16]
    // 0x7e027: MOV RCX, [RBP+0xfffffef8]
    mov x16, x25
    sub x16, x16, #264
    ldr x21, [x28, x16]
    // 0x7e02e: MOV EDX, ESI
    mov w22, w23
    // 0x7e030: MOV EDI, 0x1
    mov w24, #0x1
    // 0x7e035: LEA ESI, [RAX+RCX]
    mov x16, x19
    add x16, x16, x21
    mov w23, w16
    // 0x7e038: IMUL ESI, [RBP-0x58]
    mov x16, x25
    sub x16, x16, #88
    ldr w1, [x28, x16]
    smull x0, w23, w1
    cmp x0, w0, sxtw
    cset w2, ne
    mov w23, w0
    orr w2, w2, w2, lsl #1
    rmif x2, #0, #3
    // 0x7e03c: MOV ECX, EDX
    mov w21, w22
    // 0x7e03e: INC ESI
    cset w2, cs
    adds w23, w23, #1
    rmif x2, #63, #2
    cfinv

L_fn_0x7b330_loc_0x7e040:
    // 0x7e040: MOV EDX, [R11]
    mov x16, x11
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_321
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_321
L_tso_ok_321:
    add x7, x28, x16
    ldapr w22, [x7]
L_tso_done_321:
    // 0x7e043: LEA R10, [R13+RDI]
    mov x16, x13
    add x16, x16, x24
    mov x10, x16
    // 0x7e048: CMP RDX, 0x5
    cmp x22, #5
    // 0x7e04c: JA .+39
    b.hi L_fn_0x7b330_loc_0x7e075

L_fn_0x7b330_loc_0x7e04e:
    // 0x7e04e: LEA EAX, [R10-0x1]
    mov x16, x10
    sub x16, x16, #1
    mov w19, w16
    // 0x7e052: MOVSXD RBX, EAX
    sxtw x20, w19
    // 0x7e055: LEA RAX, [RIP+0x1c8698c]
    movz x16, #0x49e8, lsl #0
    movk x16, #0x1d0, lsl #16
    mov x19, x16
    // 0x7e05c: MOVSXD RDX, [RAX+4*RDX]
    mov x16, x19
    add x16, x16, x22, lsl #2
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_322
    ldrsw x22, [x28, x16]
    dmb ishld
    b L_tso_done_322
L_tso_ok_322:
    add x7, x28, x16
    ldapr w22, [x7]
    sxtw x22, w22
L_tso_done_322:
    // 0x7e060: ADD RDX, RAX
    adds x22, x22, x19
    // 0x7e063: JMP RDX
    mov x0, x22
    cfinv
    mrs x17, nzcv
    movz x16, #0xb330, lsl #0
    movk x16, #0x7, lsl #16
    cmp x0, x16
    b.lo L_fn_0x7b330_outside_0x7e063
    movz x16, #0x132a, lsl #0
    movk x16, #0x8, lsl #16
    cmp x0, x16
    b.hs L_fn_0x7b330_outside_0x7e063
    msr nzcv, x17
    movz x16, #0xe065, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7e065
    movz x16, #0xe079, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7e079
    movz x16, #0xe082, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7e082
    movz x16, #0xe099, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7e099
    movz x16, #0xe0a6, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7e0a6
    movz x16, #0xe0b7, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7e0b7
    b L_fn_0x7b330_not_local_0x7e063
L_fn_0x7b330_outside_0x7e063:
    msr nzcv, x17
L_fn_0x7b330_not_local_0x7e063:
    ldr x30, [sp], #16
    b _recomp_indirect_jump

L_fn_0x7b330_loc_0x7e065:
    // 0x7e065: MOVZX EDX, [R12+RBX]
    mov x16, x12
    add x16, x16, x20
    add x7, x28, x16
    ldaprb w22, [x7]
    // 0x7e06a: SUB RBX, R9
    subs x20, x20, x9
    // 0x7e06d: SUB DL, [R12+RBX]
    and w17, w22, #0xff
    mov x16, x12
    add x16, x16, x20
    add x7, x28, x16
    ldaprb w16, [x7]
    lsl w17, w17, #24
    subs w17, w17, w16, lsl #24
    lsr w17, w17, #24
    bfi x22, x17, #0, #8
    // 0x7e071: XOR EBX, EBX
    eor w20, w20, w20
    tst w20, w20
    // 0x7e073: JMP .+84
    cfinv
    b L_fn_0x7b330_loc_0x7e0c9

L_fn_0x7b330_loc_0x7e075:
    // 0x7e075: XOR EAX, EAX
    eor w19, w19, w19
    tst w19, w19
    // 0x7e077: JMP .+94
    cfinv
    b L_fn_0x7b330_loc_0x7e0d7

L_fn_0x7b330_loc_0x7e079:
    // 0x7e079: MOVZX EDX, [R12+RBX]
    mov x16, x12
    add x16, x16, x20
    add x7, x28, x16
    ldaprb w22, [x7]
    // 0x7e07e: XOR EBX, EBX
    eor w20, w20, w20
    tst w20, w20
    // 0x7e080: JMP .+71
    cfinv
    b L_fn_0x7b330_loc_0x7e0c9

L_fn_0x7b330_loc_0x7e082:
    // 0x7e082: MOVZX EDX, [R12+RBX]
    mov x16, x12
    add x16, x16, x20
    add x7, x28, x16
    ldaprb w22, [x7]
    // 0x7e087: SUB RBX, R9
    subs x20, x20, x9
    // 0x7e08a: SUB DL, [R12+RBX]
    and w17, w22, #0xff
    mov x16, x12
    add x16, x16, x20
    add x7, x28, x16
    ldaprb w16, [x7]
    lsl w17, w17, #24
    subs w17, w17, w16, lsl #24
    lsr w17, w17, #24
    bfi x22, x17, #0, #8
    // 0x7e08e: XOR EBX, EBX
    eor w20, w20, w20
    tst w20, w20
    // 0x7e090: CMP RDI, 0x1
    cmp x24, #1
    // 0x7e094: SETNE BL
    cset w16, ne
    bfi x20, x16, #0, #8
    // 0x7e097: JMP .+48
    b L_fn_0x7b330_loc_0x7e0c9

L_fn_0x7b330_loc_0x7e099:
    // 0x7e099: MOV RAX, RBX
    mov x19, x20
    // 0x7e09c: MOVZX EDX, [R12+RBX]
    mov x16, x12
    add x16, x16, x20
    add x7, x28, x16
    ldaprb w22, [x7]
    // 0x7e0a1: AND EBX, 0x3
    mov w16, #0x3
    ands w20, w20, w16
    // 0x7e0a4: JMP .+28
    cfinv
    b L_fn_0x7b330_loc_0x7e0c2

L_fn_0x7b330_loc_0x7e0a6:
    // 0x7e0a6: MOVZX EDX, [R12+RBX]
    mov x16, x12
    add x16, x16, x20
    add x7, x28, x16
    ldaprb w22, [x7]
    // 0x7e0ab: MOVZX EBX, [R12+RBX-0x1]
    mov x16, x12
    add x16, x16, x20
    sub x16, x16, #1
    add x7, x28, x16
    ldaprb w20, [x7]
    // 0x7e0b1: SHR RBX, 0x4
    lsr x0, x20, #4
    ubfx x2, x20, #3, #1
    ubfx x3, x20, #63, #1
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x20, x0
    // 0x7e0b5: JMP .+18
    cfinv
    b L_fn_0x7b330_loc_0x7e0c9

L_fn_0x7b330_loc_0x7e0b7:
    // 0x7e0b7: MOV RAX, RBX
    mov x19, x20
    // 0x7e0ba: MOVZX EDX, [R12+RBX]
    mov x16, x12
    add x16, x16, x20
    add x7, x28, x16
    ldaprb w22, [x7]
    // 0x7e0bf: AND EBX, 0xf
    mov w16, #0xf
    ands w20, w20, w16
    cfinv

L_fn_0x7b330_loc_0x7e0c2:
    // 0x7e0c2: SUB RAX, R9
    subs x19, x19, x9
    // 0x7e0c5: SUB DL, [R12+RAX]
    and w17, w22, #0xff
    mov x16, x12
    add x16, x16, x19
    add x7, x28, x16
    ldaprb w16, [x7]
    lsl w17, w17, #24
    subs w17, w17, w16, lsl #24
    lsr w17, w17, #24
    bfi x22, x17, #0, #8

L_fn_0x7b330_loc_0x7e0c9:
    // 0x7e0c9: SHL RBX, 0xa
    lsl x0, x20, #10
    ubfx x2, x20, #54, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x20, x0
    // 0x7e0cd: MOVZX EAX, DL
    uxtb w19, w22
    // 0x7e0d0: ADD RBX, R11
    adds x20, x20, x11
    // 0x7e0d3: MOV EAX, [RBX+4*RAX+0x4]
    mov x16, x20
    add x16, x16, x19, lsl #2
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_323
    ldr w19, [x28, x16]
    dmb ishld
    b L_tso_done_323
L_tso_ok_323:
    add x7, x28, x16
    ldapr w19, [x7]
L_tso_done_323:
    cfinv

L_fn_0x7b330_loc_0x7e0d7:
    // 0x7e0d7: ADD ECX, EAX
    adds w21, w21, w19
    // 0x7e0d9: MOVSXD RAX, ESI
    sxtw x19, w23
    // 0x7e0dc: LEA RAX, [RAX+2*RAX]
    mov x16, x19
    add x16, x16, x19, lsl #1
    mov x19, x16
    // 0x7e0e0: SHL RAX, 0x4
    lsl x0, x19, #4
    ubfx x2, x19, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x19, x0
    // 0x7e0e4: CMP ECX, [R14+RAX]
    mov x16, x14
    add x16, x16, x19
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_324
    ldr w16, [x28, x16]
    dmb ishld
    b L_tso_done_324
L_tso_ok_324:
    add x7, x28, x16
    ldapr w16, [x7]
L_tso_done_324:
    cmp w21, w16
    // 0x7e0e8: JGE .+262
    b.ge L_fn_0x7b330_loc_0x7e1f4

L_fn_0x7b330_loc_0x7e0ee:
    // 0x7e0ee: LEA RDX, [R14+RAX]
    mov x16, x14
    add x16, x16, x19
    mov x22, x16
    // 0x7e0f2: MOV RBX, [RBP+0xffffff78]
    mov x16, x25
    sub x16, x16, #136
    ldr x20, [x28, x16]
    // 0x7e0f9: CMP [RBP+0xfffffe90], RDI
    mov x16, x25
    sub x16, x16, #368
    ldr x17, [x28, x16]
    cmp x17, x24
    // 0x7e100: MOV [RDX], ECX
    mov x16, x22
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_325
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_325
L_tso_ok_325:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_325:
    // 0x7e102: MOV RDX, [RBP+0xfffffef8]
    mov x16, x25
    sub x16, x16, #264
    ldr x22, [x28, x16]
    // 0x7e109: MOV [R14+RAX+0x20], EDX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #32
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_326
    dmb ish
    str w22, [x28, x16]
    b L_tso_done_326
L_tso_ok_326:
    add x7, x28, x16
    stlr w22, [x7]
L_tso_done_326:
    // 0x7e10e: MOV [R14+RAX+0x24], R15L
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #36
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_327
    dmb ish
    str w15, [x28, x16]
    b L_tso_done_327
L_tso_ok_327:
    add x7, x28, x16
    stlr w15, [x7]
L_tso_done_327:
    // 0x7e113: MOV EDX, [RBX]
    mov x16, x20
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_328
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_328
L_tso_ok_328:
    add x7, x28, x16
    ldapr w22, [x7]
L_tso_done_328:
    // 0x7e115: MOV [RBP+0xffffff28], EDX
    mov x16, x25
    sub x16, x16, #216
    str w22, [x28, x16]
    // 0x7e11b: MOV EDX, [RBX+0x4]
    mov x16, x20
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_329
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_329
L_tso_ok_329:
    add x7, x28, x16
    ldapr w22, [x7]
L_tso_done_329:
    // 0x7e11e: MOV [RBP+0xffffff2c], EDX
    mov x16, x25
    sub x16, x16, #212
    str w22, [x28, x16]
    // 0x7e124: MOV EDX, [RBX+0x8]
    mov x16, x20
    add x16, x16, #8
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_330
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_330
L_tso_ok_330:
    add x7, x28, x16
    ldapr w22, [x7]
L_tso_done_330:
    // 0x7e127: MOV [RBP+0xffffff30], EDX
    mov x16, x25
    sub x16, x16, #208
    str w22, [x28, x16]
    // 0x7e12d: MOV EDX, [RBX+0xc]
    mov x16, x20
    add x16, x16, #12
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_331
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_331
L_tso_ok_331:
    add x7, x28, x16
    ldapr w22, [x7]
L_tso_done_331:
    // 0x7e130: MOV [RBP+0xffffff34], EDX
    mov x16, x25
    sub x16, x16, #204
    str w22, [x28, x16]
    // 0x7e136: MOV EDX, [RBX+0x10]
    mov x16, x20
    add x16, x16, #16
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_332
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_332
L_tso_ok_332:
    add x7, x28, x16
    ldapr w22, [x7]
L_tso_done_332:
    // 0x7e139: MOV [RBP+0xffffff38], EDX
    mov x16, x25
    sub x16, x16, #200
    str w22, [x28, x16]
    // 0x7e13f: MOV EDX, [RBX+0x14]
    mov x16, x20
    add x16, x16, #20
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_333
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_333
L_tso_ok_333:
    add x7, x28, x16
    ldapr w22, [x7]
L_tso_done_333:
    // 0x7e142: MOV [RBP+0xffffff3c], EDX
    mov x16, x25
    sub x16, x16, #196
    str w22, [x28, x16]
    // 0x7e148: MOV EDX, [RBX+0x18]
    mov x16, x20
    add x16, x16, #24
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_334
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_334
L_tso_ok_334:
    add x7, x28, x16
    ldapr w22, [x7]
L_tso_done_334:
    // 0x7e14b: MOV RBX, [RBP-0x68]
    mov x16, x25
    sub x16, x16, #104
    ldr x20, [x28, x16]
    // 0x7e14f: MOV [RBP+0xffffff40], EDX
    mov x16, x25
    sub x16, x16, #192
    str w22, [x28, x16]
    // 0x7e155: MOV EDX, [RBP+4*RBX+0xffffff28]
    mov x16, x25
    add x16, x16, x20, lsl #2
    sub x16, x16, #216
    ldr w22, [x28, x16]
    // 0x7e15c: Prefix(0xc5) Prefix(0xf8) VMOVUPS X0, [RBP+4*RBX-0xf8]
    mov x16, x25
    add x16, x16, x20, lsl #2
    sub x16, x16, #248
    ldr q0, [x28, x16]
    movi v16.16b, #0
    // 0x7e165: Prefix(0xc5) Prefix(0xf8) VMOVUPS X1, [RBP+4*RBX-0xe8]
    mov x16, x25
    add x16, x16, x20, lsl #2
    sub x16, x16, #232
    ldr q1, [x28, x16]
    movi v17.16b, #0
    // 0x7e16e: Prefix(0xc5) Prefix(0xf8) VMOVUPS [RBP+4*RBX-0xf4], X0
    mov x16, x25
    add x16, x16, x20, lsl #2
    sub x16, x16, #244
    str q0, [x28, x16]
    // 0x7e177: Prefix(0xc5) Prefix(0xf8) VMOVUPS [RBP+4*RBX-0xe4], X1
    mov x16, x25
    add x16, x16, x20, lsl #2
    sub x16, x16, #228
    str q1, [x28, x16]
    // 0x7e180: MOV [RBP+0xffffff28], EDX
    mov x16, x25
    sub x16, x16, #216
    str w22, [x28, x16]
    // 0x7e186: MOV [R14+RAX+0x4], EDX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_335
    dmb ish
    str w22, [x28, x16]
    b L_tso_done_335
L_tso_ok_335:
    add x7, x28, x16
    stlr w22, [x7]
L_tso_done_335:
    // 0x7e18b: MOV EBX, [RBP-0x40]
    mov x16, x25
    sub x16, x16, #64
    ldr w20, [x28, x16]
    // 0x7e18e: MOV EDX, [RBP+0xffffff2c]
    mov x16, x25
    sub x16, x16, #212
    ldr w22, [x28, x16]
    // 0x7e194: MOV [R14+RAX+0x8], EDX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #8
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_336
    dmb ish
    str w22, [x28, x16]
    b L_tso_done_336
L_tso_ok_336:
    add x7, x28, x16
    stlr w22, [x7]
L_tso_done_336:
    // 0x7e199: MOV EDX, [RBP+0xffffff30]
    mov x16, x25
    sub x16, x16, #208
    ldr w22, [x28, x16]
    // 0x7e19f: MOV [R14+RAX+0xc], EDX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #12
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_337
    dmb ish
    str w22, [x28, x16]
    b L_tso_done_337
L_tso_ok_337:
    add x7, x28, x16
    stlr w22, [x7]
L_tso_done_337:
    // 0x7e1a4: MOV EDX, [RBP+0xffffff34]
    mov x16, x25
    sub x16, x16, #204
    ldr w22, [x28, x16]
    // 0x7e1aa: MOV [R14+RAX+0x10], EDX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #16
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_338
    dmb ish
    str w22, [x28, x16]
    b L_tso_done_338
L_tso_ok_338:
    add x7, x28, x16
    stlr w22, [x7]
L_tso_done_338:
    // 0x7e1af: MOV EDX, [RBP+0xffffff38]
    mov x16, x25
    sub x16, x16, #200
    ldr w22, [x28, x16]
    // 0x7e1b5: MOV [R14+RAX+0x14], EDX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #20
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_339
    dmb ish
    str w22, [x28, x16]
    b L_tso_done_339
L_tso_ok_339:
    add x7, x28, x16
    stlr w22, [x7]
L_tso_done_339:
    // 0x7e1ba: MOV EDX, [RBP+0xffffff3c]
    mov x16, x25
    sub x16, x16, #196
    ldr w22, [x28, x16]
    // 0x7e1c0: MOV [R14+RAX+0x18], EDX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #24
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_340
    dmb ish
    str w22, [x28, x16]
    b L_tso_done_340
L_tso_ok_340:
    add x7, x28, x16
    stlr w22, [x7]
L_tso_done_340:
    // 0x7e1c5: MOV EDX, [RBP+0xffffff40]
    mov x16, x25
    sub x16, x16, #192
    ldr w22, [x28, x16]
    // 0x7e1cb: MOV [R14+RAX+0x1c], EDX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #28
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_341
    dmb ish
    str w22, [x28, x16]
    b L_tso_done_341
L_tso_ok_341:
    add x7, x28, x16
    stlr w22, [x7]
L_tso_done_341:
    // 0x7e1d0: MOV [R14+RAX+0x28], 0x0
    mov w17, #0x0
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #40
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_342
    dmb ish
    str w17, [x28, x16]
    b L_tso_done_342
L_tso_ok_342:
    add x7, x28, x16
    stlr w17, [x7]
L_tso_done_342:
    // 0x7e1d9: MOV [R14+RAX+0x2c], EBX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #44
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_343
    dmb ish
    str w20, [x28, x16]
    b L_tso_done_343
L_tso_ok_343:
    add x7, x28, x16
    stlr w20, [x7]
L_tso_done_343:
    // 0x7e1de: JNE .+20
    b.ne L_fn_0x7b330_loc_0x7e1f4

L_fn_0x7b330_loc_0x7e1e0:
    // 0x7e1e0: MOV RDX, [RBP+0xfffffef0]
    mov x16, x25
    sub x16, x16, #272
    ldr x22, [x28, x16]
    // 0x7e1e7: MOV RBX, [RBP+0xfffffe90]
    mov x16, x25
    sub x16, x16, #368
    ldr x20, [x28, x16]
    // 0x7e1ee: MOVSXD RAX, R10L
    sxtw x19, w10
    // 0x7e1f1: MOV [RDX+4*RAX], EBX
    mov x16, x22
    add x16, x16, x19, lsl #2
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_344
    dmb ish
    str w20, [x28, x16]
    b L_tso_done_344
L_tso_ok_344:
    add x7, x28, x16
    stlr w20, [x7]
L_tso_done_344:

L_fn_0x7b330_loc_0x7e1f4:
    // 0x7e1f4: MOV RDX, [RBP-0x38]
    mov x16, x25
    sub x16, x16, #56
    ldr x22, [x28, x16]
    // 0x7e1f8: ADD ESI, [RBP+0xfffffe68]
    mov x16, x25
    sub x16, x16, #408
    ldr w16, [x28, x16]
    adds w23, w23, w16
    // 0x7e1fe: INC RDI
    cset w2, cs
    adds x24, x24, #1
    rmif x2, #63, #2
    // 0x7e201: CMP RDI, RDX
    cmp x24, x22
    // 0x7e204: JB .-458
    b.cc L_fn_0x7b330_loc_0x7e040

L_fn_0x7b330_loc_0x7e20a:
    // 0x7e20a: JMP .+261
    b L_fn_0x7b330_loc_0x7e314

L_fn_0x7b330_loc_0x7e210:
    // 0x7e210: MOVSXD RAX, R13L
    sxtw x19, w13
    // 0x7e213: LEA RAX, [RAX+2*RAX]
    mov x16, x19
    add x16, x16, x19, lsl #1
    mov x19, x16
    // 0x7e217: SHL RAX, 0x4
    lsl x0, x19, #4
    ubfx x2, x19, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x19, x0
    // 0x7e21b: CMP ESI, [R14+RAX]
    mov x16, x14
    add x16, x16, x19
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_345
    ldr w16, [x28, x16]
    dmb ishld
    b L_tso_done_345
L_tso_ok_345:
    add x7, x28, x16
    ldapr w16, [x7]
L_tso_done_345:
    cmp w23, w16
    // 0x7e21f: JGE .+239
    b.ge L_fn_0x7b330_loc_0x7e314

L_fn_0x7b330_loc_0x7e225:
    // 0x7e225: MOV ESI, [RBP+0xffffff04]
    mov x16, x25
    sub x16, x16, #252
    ldr w23, [x28, x16]
    // 0x7e22b: LEA RCX, [R14+RAX]
    mov x16, x14
    add x16, x16, x19
    mov x21, x16
    // 0x7e22f: MOV [RCX], ESI
    mov x16, x21
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_346
    dmb ish
    str w23, [x28, x16]
    b L_tso_done_346
L_tso_ok_346:
    add x7, x28, x16
    stlr w23, [x7]
L_tso_done_346:
    // 0x7e231: MOV RCX, [RBP+0xfffffef8]
    mov x16, x25
    sub x16, x16, #264
    ldr x21, [x28, x16]
    // 0x7e238: MOV RSI, [RBP+0xffffff78]
    mov x16, x25
    sub x16, x16, #136
    ldr x23, [x28, x16]
    // 0x7e23f: MOV [R14+RAX+0x20], ECX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #32
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_347
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_347
L_tso_ok_347:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_347:
    // 0x7e244: MOV [R14+RAX+0x24], R15L
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #36
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_348
    dmb ish
    str w15, [x28, x16]
    b L_tso_done_348
L_tso_ok_348:
    add x7, x28, x16
    stlr w15, [x7]
L_tso_done_348:
    // 0x7e249: MOV ECX, [RSI]
    mov x16, x23
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_349
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_349
L_tso_ok_349:
    add x7, x28, x16
    ldapr w21, [x7]
L_tso_done_349:
    // 0x7e24b: MOV [RBP+0xffffff28], ECX
    mov x16, x25
    sub x16, x16, #216
    str w21, [x28, x16]
    // 0x7e251: MOV ECX, [RSI+0x4]
    mov x16, x23
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_350
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_350
L_tso_ok_350:
    add x7, x28, x16
    ldapr w21, [x7]
L_tso_done_350:
    // 0x7e254: MOV [RBP+0xffffff2c], ECX
    mov x16, x25
    sub x16, x16, #212
    str w21, [x28, x16]
    // 0x7e25a: MOV ECX, [RSI+0x8]
    mov x16, x23
    add x16, x16, #8
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_351
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_351
L_tso_ok_351:
    add x7, x28, x16
    ldapr w21, [x7]
L_tso_done_351:
    // 0x7e25d: MOV [RBP+0xffffff30], ECX
    mov x16, x25
    sub x16, x16, #208
    str w21, [x28, x16]
    // 0x7e263: MOV ECX, [RSI+0xc]
    mov x16, x23
    add x16, x16, #12
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_352
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_352
L_tso_ok_352:
    add x7, x28, x16
    ldapr w21, [x7]
L_tso_done_352:
    // 0x7e266: MOV [RBP+0xffffff34], ECX
    mov x16, x25
    sub x16, x16, #204
    str w21, [x28, x16]
    // 0x7e26c: MOV ECX, [RSI+0x10]
    mov x16, x23
    add x16, x16, #16
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_353
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_353
L_tso_ok_353:
    add x7, x28, x16
    ldapr w21, [x7]
L_tso_done_353:
    // 0x7e26f: MOV [RBP+0xffffff38], ECX
    mov x16, x25
    sub x16, x16, #200
    str w21, [x28, x16]
    // 0x7e275: MOV ECX, [RSI+0x14]
    mov x16, x23
    add x16, x16, #20
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_354
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_354
L_tso_ok_354:
    add x7, x28, x16
    ldapr w21, [x7]
L_tso_done_354:
    // 0x7e278: MOV [RBP+0xffffff3c], ECX
    mov x16, x25
    sub x16, x16, #196
    str w21, [x28, x16]
    // 0x7e27e: MOV ECX, [RSI+0x18]
    mov x16, x23
    add x16, x16, #24
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_355
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_355
L_tso_ok_355:
    add x7, x28, x16
    ldapr w21, [x7]
L_tso_done_355:
    // 0x7e281: MOV RSI, [RBP-0x68]
    mov x16, x25
    sub x16, x16, #104
    ldr x23, [x28, x16]
    // 0x7e285: MOV [RBP+0xffffff40], ECX
    mov x16, x25
    sub x16, x16, #192
    str w21, [x28, x16]
    // 0x7e28b: MOV ECX, [RBP+4*RSI+0xffffff28]
    mov x16, x25
    add x16, x16, x23, lsl #2
    sub x16, x16, #216
    ldr w21, [x28, x16]
    // 0x7e292: Prefix(0xc5) Prefix(0xf8) VMOVUPS X0, [RBP+4*RSI-0xf8]
    mov x16, x25
    add x16, x16, x23, lsl #2
    sub x16, x16, #248
    ldr q0, [x28, x16]
    movi v16.16b, #0
    // 0x7e29b: Prefix(0xc5) Prefix(0xf8) VMOVUPS X1, [RBP+4*RSI-0xe8]
    mov x16, x25
    add x16, x16, x23, lsl #2
    sub x16, x16, #232
    ldr q1, [x28, x16]
    movi v17.16b, #0
    // 0x7e2a4: Prefix(0xc5) Prefix(0xf8) VMOVUPS [RBP+4*RSI-0xf4], X0
    mov x16, x25
    add x16, x16, x23, lsl #2
    sub x16, x16, #244
    str q0, [x28, x16]
    // 0x7e2ad: Prefix(0xc5) Prefix(0xf8) VMOVUPS [RBP+4*RSI-0xe4], X1
    mov x16, x25
    add x16, x16, x23, lsl #2
    sub x16, x16, #228
    str q1, [x28, x16]
    // 0x7e2b6: MOV [RBP+0xffffff28], ECX
    mov x16, x25
    sub x16, x16, #216
    str w21, [x28, x16]
    // 0x7e2bc: MOV [R14+RAX+0x4], ECX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_356
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_356
L_tso_ok_356:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_356:
    // 0x7e2c1: MOV ESI, [RBP-0x40]
    mov x16, x25
    sub x16, x16, #64
    ldr w23, [x28, x16]
    // 0x7e2c4: MOV ECX, [RBP+0xffffff2c]
    mov x16, x25
    sub x16, x16, #212
    ldr w21, [x28, x16]
    // 0x7e2ca: MOV [R14+RAX+0x8], ECX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #8
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_357
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_357
L_tso_ok_357:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_357:
    // 0x7e2cf: MOV ECX, [RBP+0xffffff30]
    mov x16, x25
    sub x16, x16, #208
    ldr w21, [x28, x16]
    // 0x7e2d5: MOV [R14+RAX+0xc], ECX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #12
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_358
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_358
L_tso_ok_358:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_358:
    // 0x7e2da: MOV ECX, [RBP+0xffffff34]
    mov x16, x25
    sub x16, x16, #204
    ldr w21, [x28, x16]
    // 0x7e2e0: MOV [R14+RAX+0x10], ECX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #16
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_359
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_359
L_tso_ok_359:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_359:
    // 0x7e2e5: MOV ECX, [RBP+0xffffff38]
    mov x16, x25
    sub x16, x16, #200
    ldr w21, [x28, x16]
    // 0x7e2eb: MOV [R14+RAX+0x14], ECX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #20
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_360
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_360
L_tso_ok_360:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_360:
    // 0x7e2f0: MOV ECX, [RBP+0xffffff3c]
    mov x16, x25
    sub x16, x16, #196
    ldr w21, [x28, x16]
    // 0x7e2f6: MOV [R14+RAX+0x18], ECX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #24
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_361
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_361
L_tso_ok_361:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_361:
    // 0x7e2fb: MOV ECX, [RBP+0xffffff40]
    mov x16, x25
    sub x16, x16, #192
    ldr w21, [x28, x16]
    // 0x7e301: MOV [R14+RAX+0x1c], ECX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #28
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_362
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_362
L_tso_ok_362:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_362:
    // 0x7e306: MOV [R14+RAX+0x28], 0x0
    mov w17, #0x0
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #40
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_363
    dmb ish
    str w17, [x28, x16]
    b L_tso_done_363
L_tso_ok_363:
    add x7, x28, x16
    stlr w17, [x7]
L_tso_done_363:
    // 0x7e30f: MOV [R14+RAX+0x2c], ESI
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #44
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_364
    dmb ish
    str w23, [x28, x16]
    b L_tso_done_364
L_tso_ok_364:
    add x7, x28, x16
    stlr w23, [x7]
L_tso_done_364:

L_fn_0x7b330_loc_0x7e314:
    // 0x7e314: MOV RAX, [RBP+0xfffffef8]
    mov x16, x25
    sub x16, x16, #264
    ldr x19, [x28, x16]
    // 0x7e31b: SUB EAX, [RBP+0xfffffd54]
    mov x16, x25
    sub x16, x16, #684
    ldr w16, [x28, x16]
    subs w19, w19, w16
    // 0x7e321: CMP EAX, [RBP+0xfffffd50]
    mov x16, x25
    sub x16, x16, #688
    ldr w16, [x28, x16]
    cmp w19, w16
    // 0x7e327: JAE .+1395
    b.cs L_fn_0x7b330_loc_0x7e8a0

L_fn_0x7b330_loc_0x7e32d:
    // 0x7e32d: CMP [RBP+0xfffffef8], 0x3
    mov x16, x25
    sub x16, x16, #264
    ldr w17, [x28, x16]
    cmp w17, #3
    // 0x7e334: JL .+1382
    b.lt L_fn_0x7b330_loc_0x7e8a0

L_fn_0x7b330_loc_0x7e33a:
    // 0x7e33a: MOV RAX, [RBP+0xfffffb88]
    mov x16, x25
    sub x16, x16, #1144
    ldr x19, [x28, x16]
    // 0x7e341: MOV R15L, 0x2
    mov w15, #0x2
    // 0x7e347: MOV [RBP+0xfffffed0], R13
    mov x16, x25
    sub x16, x16, #304
    str x13, [x28, x16]
    // 0x7e34e: LEA EAX, [RAX+R8]
    mov x16, x19
    add x16, x16, x8
    mov w19, w16
    // 0x7e352: ADD R8L, [RBP+0xfffffd70]
    mov x16, x25
    sub x16, x16, #656
    ldr w16, [x28, x16]
    adds w8, w8, w16
    // 0x7e359: MOV [RBP+0xfffffe50], RAX
    mov x16, x25
    sub x16, x16, #432
    str x19, [x28, x16]
    // 0x7e360: MOVSXD RAX, R8L
    sxtw x19, w8
    // 0x7e363: MOV [RBP+0xfffffe28], RAX
    mov x16, x25
    sub x16, x16, #472
    str x19, [x28, x16]
    // 0x7e36a: MOV EAX, [RBP+0xfffffef8]
    mov x16, x25
    sub x16, x16, #264
    ldr w19, [x28, x16]
    // 0x7e370: MOV [RBP+0xfffffe48], RAX
    mov x16, x25
    sub x16, x16, #440
    str x19, [x28, x16]
    // 0x7e377: NOP [RAX+RAX]
    nop
    cfinv

L_fn_0x7b330_loc_0x7e380:
    // 0x7e380: CMP R15, 0x8
    cmp x15, #8
    // 0x7e384: JA .+58
    b.hi L_fn_0x7b330_loc_0x7e3c0

L_fn_0x7b330_loc_0x7e386:
    // 0x7e386: MOV EDX, [R11+0x6004]
    mov x16, x11
    movz x7, #0x6004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_365
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_365
L_tso_ok_365:
    add x6, x28, x16
    ldapr w22, [x6]
L_tso_done_365:
    // 0x7e38d: MOV RAX, [RBP+0xfffffe50]
    mov x16, x25
    sub x16, x16, #432
    ldr x19, [x28, x16]
    // 0x7e394: AND EDX, [RBP+0xffffff4c]
    mov x16, x25
    sub x16, x16, #180
    ldr w16, [x28, x16]
    ands w22, w22, w16
    // 0x7e39a: LEA ECX, [RAX+R15]
    mov x16, x19
    add x16, x16, x15
    mov w21, w16
    // 0x7e39e: MOV EAX, [RBP-0x5c]
    mov x16, x25
    sub x16, x16, #92
    ldr w19, [x28, x16]
    // 0x7e3a1: MOVSXD RCX, ECX
    sxtw x21, w21
    // 0x7e3a4: SHL RDX, 0xa
    lsl x0, x22, #10
    ubfx x2, x22, #54, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x22, x0
    // 0x7e3a8: ADD RDX, R11
    adds x22, x22, x11
    // 0x7e3ab: MOV ESI, [RDX+4*RCX+0x4004]
    mov x16, x22
    add x16, x16, x21, lsl #2
    movz x7, #0x4004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_366
    ldr w23, [x28, x16]
    dmb ishld
    b L_tso_done_366
L_tso_ok_366:
    add x6, x28, x16
    ldapr w23, [x6]
L_tso_done_366:
    // 0x7e3b2: JMP .+114
    cfinv
    b L_fn_0x7b330_loc_0x7e426

L_fn_0x7b330_loc_0x7e3c0:
    // 0x7e3c0: MOV ECX, [R11+0x6004]
    mov x16, x11
    movz x7, #0x6004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_367
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_367
L_tso_ok_367:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_367:
    // 0x7e3c7: MOV RAX, [RBP+0xfffffe28]
    mov x16, x25
    sub x16, x16, #472
    ldr x19, [x28, x16]
    // 0x7e3ce: AND ECX, [RBP+0xffffff4c]
    mov x16, x25
    sub x16, x16, #180
    ldr w16, [x28, x16]
    ands w21, w21, w16
    // 0x7e3d4: SHL RCX, 0xa
    lsl x0, x21, #10
    ubfx x2, x21, #54, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x21, x0
    // 0x7e3d8: ADD RCX, R11
    adds x21, x21, x11
    // 0x7e3db: CMP R15, 0x107
    cmp x15, #263
    // 0x7e3e2: MOV ECX, [RCX+4*RAX+0x4004]
    mov x16, x21
    add x16, x16, x19, lsl #2
    movz x7, #0x4004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_368
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_368
L_tso_ok_368:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_368:
    // 0x7e3e9: JA .+21
    b.hi L_fn_0x7b330_loc_0x7e400

L_fn_0x7b330_loc_0x7e3eb:
    // 0x7e3eb: MOV ESI, [R11+4*R15+0x67e8]
    mov x16, x11
    add x16, x16, x15, lsl #2
    movz x7, #0x67e8
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_369
    ldr w23, [x28, x16]
    dmb ishld
    b L_tso_done_369
L_tso_ok_369:
    add x6, x28, x16
    ldapr w23, [x6]
L_tso_done_369:
    // 0x7e3f3: JMP .+44
    b L_fn_0x7b330_loc_0x7e421

L_fn_0x7b330_loc_0x7e400:
    // 0x7e400: LEA EDX, [R15+0xfffffef8]
    mov x16, x15
    sub x16, x16, #264
    mov w22, w16
    // 0x7e407: MOV ESI, 0x8a0
    mov w23, #0x8a0
    // 0x7e40c: SHR EDX, 0x6
    mov w4, w22
    lsr x0, x4, #6
    ubfx x2, x4, #5, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w22, w0
    // 0x7e40f: INC EDX
    cset w2, cs
    adds w22, w22, #1
    rmif x2, #63, #2
    // 0x7e411: LZCNT EDX, EDX
    mov w0, w22
    clz w1, w0
    cmp w0, #0
    ccmp w1, #0, #0, ne
    mov w22, w1
    // 0x7e415: SHL EDX, 0x6
    mov w4, w22
    lsl x0, x4, #6
    ubfx x2, x0, #32, #1
    eor x3, x0, x0, lsr #1
    ubfx x3, x3, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w22, w0
    // 0x7e418: SUB ESI, EDX
    subs w23, w23, w22
    // 0x7e41a: ADD ESI, [R11+0x6c08]
    mov x16, x11
    movz x7, #0x6c08
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_370
    ldr w16, [x28, x16]
    dmb ishld
    b L_tso_done_370
L_tso_ok_370:
    add x6, x28, x16
    ldapr w16, [x6]
L_tso_done_370:
    adds w23, w23, w16
    cfinv

L_fn_0x7b330_loc_0x7e421:
    // 0x7e421: MOV EAX, [RBP-0x5c]
    mov x16, x25
    sub x16, x16, #92
    ldr w19, [x28, x16]
    // 0x7e424: ADD ESI, ECX
    adds w23, w23, w21
    cfinv

L_fn_0x7b330_loc_0x7e426:
    // 0x7e426: ADD ESI, EAX
    adds w23, w23, w19
    // 0x7e428: MOV RAX, [RBP+0xffffff50]
    mov x16, x25
    sub x16, x16, #176
    ldr x19, [x28, x16]
    // 0x7e42f: CMP [RBP-0x74], 0x7
    mov x16, x25
    sub x16, x16, #116
    ldr w17, [x28, x16]
    cmp w17, #7
    // 0x7e433: LEA R13L, [R15+RAX]
    mov x16, x15
    add x16, x16, x19
    mov w13, w16
    // 0x7e437: JLE .+835
    b.le L_fn_0x7b330_loc_0x7e780

L_fn_0x7b330_loc_0x7e43d:
    // 0x7e43d: MOV R9, [RBP-0x58]
    mov x16, x25
    sub x16, x16, #88
    ldr x9, [x28, x16]
    // 0x7e441: MOV ECX, R13L
    mov w21, w13
    // 0x7e444: IMUL ECX, R9L
    smull x0, w21, w9
    cmp x0, w0, sxtw
    cset w2, ne
    mov w21, w0
    orr w2, w2, w2, lsl #1
    rmif x2, #0, #3
    // 0x7e448: MOVSXD RCX, ECX
    sxtw x21, w21
    // 0x7e44b: LEA RCX, [RCX+2*RCX]
    mov x16, x21
    add x16, x16, x21, lsl #1
    mov x21, x16
    // 0x7e44f: SHL RCX, 0x4
    lsl x0, x21, #4
    ubfx x2, x21, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x21, x0
    // 0x7e453: CMP ESI, [R14+RCX]
    mov x16, x14
    add x16, x16, x21
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_371
    ldr w16, [x28, x16]
    dmb ishld
    b L_tso_done_371
L_tso_ok_371:
    add x7, x28, x16
    ldapr w16, [x7]
L_tso_done_371:
    cmp w23, w16
    // 0x7e457: JGE .+233
    b.ge L_fn_0x7b330_loc_0x7e546

L_fn_0x7b330_loc_0x7e45d:
    // 0x7e45d: LEA RDI, [R14+RCX]
    mov x16, x14
    add x16, x16, x21
    mov x24, x16
    // 0x7e461: MOV RDX, [RBP+0xffffff78]
    mov x16, x25
    sub x16, x16, #136
    ldr x22, [x28, x16]
    // 0x7e468: MOV RBX, [RBP-0x68]
    mov x16, x25
    sub x16, x16, #104
    ldr x20, [x28, x16]
    // 0x7e46c: MOV RAX, R14
    mov x19, x14
    // 0x7e46f: MOV EAX, [RBP-0x40]
    mov x16, x25
    sub x16, x16, #64
    ldr w19, [x28, x16]
    // 0x7e472: MOV [RDI], ESI
    mov x16, x24
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_372
    dmb ish
    str w23, [x28, x16]
    b L_tso_done_372
L_tso_ok_372:
    add x7, x28, x16
    stlr w23, [x7]
L_tso_done_372:
    // 0x7e474: MOV RDI, [RBP-0x70]
    mov x16, x25
    sub x16, x16, #112
    ldr x24, [x28, x16]
    // 0x7e478: MOV [R14+RCX+0x20], R15L
    mov x16, x14
    add x16, x16, x21
    add x16, x16, #32
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_373
    dmb ish
    str w15, [x28, x16]
    b L_tso_done_373
L_tso_ok_373:
    add x7, x28, x16
    stlr w15, [x7]
L_tso_done_373:
    // 0x7e47d: MOV [R14+RCX+0x24], EDI
    mov x16, x14
    add x16, x16, x21
    add x16, x16, #36
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_374
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_374
L_tso_ok_374:
    add x7, x28, x16
    stlr w24, [x7]
L_tso_done_374:
    // 0x7e482: MOV EDI, [RDX]
    mov x16, x22
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_375
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_375
L_tso_ok_375:
    add x7, x28, x16
    ldapr w24, [x7]
L_tso_done_375:
    // 0x7e484: MOV [RBP+0xffffff28], EDI
    mov x16, x25
    sub x16, x16, #216
    str w24, [x28, x16]
    // 0x7e48a: MOV EDI, [RDX+0x4]
    mov x16, x22
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_376
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_376
L_tso_ok_376:
    add x7, x28, x16
    ldapr w24, [x7]
L_tso_done_376:
    // 0x7e48d: MOV [RBP+0xffffff2c], EDI
    mov x16, x25
    sub x16, x16, #212
    str w24, [x28, x16]
    // 0x7e493: MOV EDI, [RDX+0x8]
    mov x16, x22
    add x16, x16, #8
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_377
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_377
L_tso_ok_377:
    add x7, x28, x16
    ldapr w24, [x7]
L_tso_done_377:
    // 0x7e496: MOV [RBP+0xffffff30], EDI
    mov x16, x25
    sub x16, x16, #208
    str w24, [x28, x16]
    // 0x7e49c: MOV EDI, [RDX+0xc]
    mov x16, x22
    add x16, x16, #12
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_378
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_378
L_tso_ok_378:
    add x7, x28, x16
    ldapr w24, [x7]
L_tso_done_378:
    // 0x7e49f: MOV [RBP+0xffffff34], EDI
    mov x16, x25
    sub x16, x16, #204
    str w24, [x28, x16]
    // 0x7e4a5: MOV EDI, [RDX+0x10]
    mov x16, x22
    add x16, x16, #16
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_379
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_379
L_tso_ok_379:
    add x7, x28, x16
    ldapr w24, [x7]
L_tso_done_379:
    // 0x7e4a8: MOV [RBP+0xffffff38], EDI
    mov x16, x25
    sub x16, x16, #200
    str w24, [x28, x16]
    // 0x7e4ae: MOV EDI, [RDX+0x14]
    mov x16, x22
    add x16, x16, #20
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_380
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_380
L_tso_ok_380:
    add x7, x28, x16
    ldapr w24, [x7]
L_tso_done_380:
    // 0x7e4b1: MOV [RBP+0xffffff3c], EDI
    mov x16, x25
    sub x16, x16, #196
    str w24, [x28, x16]
    // 0x7e4b7: MOV EDI, [RDX+0x18]
    mov x16, x22
    add x16, x16, #24
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_381
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_381
L_tso_ok_381:
    add x7, x28, x16
    ldapr w24, [x7]
L_tso_done_381:
    // 0x7e4ba: MOV [RBP+0xffffff40], EDI
    mov x16, x25
    sub x16, x16, #192
    str w24, [x28, x16]
    // 0x7e4c0: MOV EDI, [RBP+4*RBX+0xffffff28]
    mov x16, x25
    add x16, x16, x20, lsl #2
    sub x16, x16, #216
    ldr w24, [x28, x16]
    // 0x7e4c7: Prefix(0xc5) Prefix(0xf8) VMOVUPS X0, [RBP+4*RBX-0xf8]
    mov x16, x25
    add x16, x16, x20, lsl #2
    sub x16, x16, #248
    ldr q0, [x28, x16]
    movi v16.16b, #0
    // 0x7e4d0: Prefix(0xc5) Prefix(0xf8) VMOVUPS X1, [RBP+4*RBX-0xe8]
    mov x16, x25
    add x16, x16, x20, lsl #2
    sub x16, x16, #232
    ldr q1, [x28, x16]
    movi v17.16b, #0
    // 0x7e4d9: Prefix(0xc5) Prefix(0xf8) VMOVUPS [RBP+4*RBX-0xf4], X0
    mov x16, x25
    add x16, x16, x20, lsl #2
    sub x16, x16, #244
    str q0, [x28, x16]
    // 0x7e4e2: Prefix(0xc5) Prefix(0xf8) VMOVUPS [RBP+4*RBX-0xe4], X1
    mov x16, x25
    add x16, x16, x20, lsl #2
    sub x16, x16, #228
    str q1, [x28, x16]
    // 0x7e4eb: MOV [RBP+0xffffff28], EDI
    mov x16, x25
    sub x16, x16, #216
    str w24, [x28, x16]
    // 0x7e4f1: MOV [R14+RCX+0x4], EDI
    mov x16, x14
    add x16, x16, x21
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_382
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_382
L_tso_ok_382:
    add x7, x28, x16
    stlr w24, [x7]
L_tso_done_382:
    // 0x7e4f6: MOV EDI, [RBP+0xffffff2c]
    mov x16, x25
    sub x16, x16, #212
    ldr w24, [x28, x16]
    // 0x7e4fc: MOV [R14+RCX+0x8], EDI
    mov x16, x14
    add x16, x16, x21
    add x16, x16, #8
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_383
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_383
L_tso_ok_383:
    add x7, x28, x16
    stlr w24, [x7]
L_tso_done_383:
    // 0x7e501: MOV EDI, [RBP+0xffffff30]
    mov x16, x25
    sub x16, x16, #208
    ldr w24, [x28, x16]
    // 0x7e507: MOV [R14+RCX+0xc], EDI
    mov x16, x14
    add x16, x16, x21
    add x16, x16, #12
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_384
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_384
L_tso_ok_384:
    add x7, x28, x16
    stlr w24, [x7]
L_tso_done_384:
    // 0x7e50c: MOV EDI, [RBP+0xffffff34]
    mov x16, x25
    sub x16, x16, #204
    ldr w24, [x28, x16]
    // 0x7e512: MOV [R14+RCX+0x10], EDI
    mov x16, x14
    add x16, x16, x21
    add x16, x16, #16
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_385
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_385
L_tso_ok_385:
    add x7, x28, x16
    stlr w24, [x7]
L_tso_done_385:
    // 0x7e517: MOV EDI, [RBP+0xffffff38]
    mov x16, x25
    sub x16, x16, #200
    ldr w24, [x28, x16]
    // 0x7e51d: MOV [R14+RCX+0x14], EDI
    mov x16, x14
    add x16, x16, x21
    add x16, x16, #20
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_386
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_386
L_tso_ok_386:
    add x7, x28, x16
    stlr w24, [x7]
L_tso_done_386:
    // 0x7e522: MOV EDI, [RBP+0xffffff3c]
    mov x16, x25
    sub x16, x16, #196
    ldr w24, [x28, x16]
    // 0x7e528: MOV [R14+RCX+0x18], EDI
    mov x16, x14
    add x16, x16, x21
    add x16, x16, #24
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_387
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_387
L_tso_ok_387:
    add x7, x28, x16
    stlr w24, [x7]
L_tso_done_387:
    // 0x7e52d: MOV EDI, [RBP+0xffffff40]
    mov x16, x25
    sub x16, x16, #192
    ldr w24, [x28, x16]
    // 0x7e533: MOV [R14+RCX+0x1c], EDI
    mov x16, x14
    add x16, x16, x21
    add x16, x16, #28
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_388
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_388
L_tso_ok_388:
    add x7, x28, x16
    stlr w24, [x7]
L_tso_done_388:
    // 0x7e538: MOV [R14+RCX+0x28], 0x0
    mov w17, #0x0
    mov x16, x14
    add x16, x16, x21
    add x16, x16, #40
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_389
    dmb ish
    str w17, [x28, x16]
    b L_tso_done_389
L_tso_ok_389:
    add x7, x28, x16
    stlr w17, [x7]
L_tso_done_389:
    // 0x7e541: MOV [R14+RCX+0x2c], EAX
    mov x16, x14
    add x16, x16, x21
    add x16, x16, #44
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_390
    dmb ish
    str w19, [x28, x16]
    b L_tso_done_390
L_tso_ok_390:
    add x7, x28, x16
    stlr w19, [x7]
L_tso_done_390:

L_fn_0x7b330_loc_0x7e546:
    // 0x7e546: MOV RCX, [RBP+0xfffffd68]
    mov x16, x25
    sub x16, x16, #664
    ldr x21, [x28, x16]
    // 0x7e54d: MOV RAX, [RBP+0xfffffe00]
    mov x16, x25
    sub x16, x16, #512
    ldr x19, [x28, x16]
    // 0x7e554: LEA R8L, [RCX+R15]
    mov x16, x21
    add x16, x16, x15
    mov w8, w16
    // 0x7e558: MOVSXD R12, [RAX]
    mov x16, x19
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_391
    ldrsw x12, [x28, x16]
    dmb ishld
    b L_tso_done_391
L_tso_ok_391:
    add x7, x28, x16
    ldapr w12, [x7]
    sxtw x12, w12
L_tso_done_391:
    // 0x7e55b: IMUL R8L, R9L
    smull x0, w8, w9
    cmp x0, w0, sxtw
    cset w2, ne
    mov w8, w0
    orr w2, w2, w2, lsl #1
    rmif x2, #0, #3
    // 0x7e55f: MOV R9L, 0x1
    mov w9, #0x1
    // 0x7e565: INC R8L
    cset w2, cs
    adds w8, w8, #1
    rmif x2, #63, #2
    // 0x7e568: NOP [RAX+RAX]
    nop
    cfinv

L_fn_0x7b330_loc_0x7e570:
    // 0x7e570: MOV EBX, [R11]
    mov x16, x11
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_392
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_392
L_tso_ok_392:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_392:
    // 0x7e573: LEA RCX, [R13+R9]
    mov x16, x13
    add x16, x16, x9
    mov x21, x16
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
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_393
    ldrsw x24, [x28, x16]
    dmb ishld
    b L_tso_done_393
L_tso_ok_393:
    add x7, x28, x16
    ldapr w24, [x7]
    sxtw x24, w24
L_tso_done_393:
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
    // 0x7e597: MOV RDI, [RBP+0xffffff70]
    mov x16, x25
    sub x16, x16, #144
    ldr x24, [x28, x16]
    // 0x7e59e: MOVZX R11L, [RDI+R10]
    mov x16, x24
    add x16, x16, x10
    add x7, x28, x16
    ldaprb w11, [x7]
    // 0x7e5a3: SUB R10, R12
    subs x10, x10, x12
    // 0x7e5a6: SUB R11B, [RDI+R10]
    and w17, w11, #0xff
    mov x16, x24
    add x16, x16, x10
    add x7, x28, x16
    ldaprb w16, [x7]
    lsl w17, w17, #24
    subs w17, w17, w16, lsl #24
    lsr w17, w17, #24
    bfi x11, x17, #0, #8
    // 0x7e5aa: XOR R10L, R10L
    eor w10, w10, w10
    tst w10, w10
    // 0x7e5ad: JMP .+130
    cfinv
    b L_fn_0x7b330_loc_0x7e634

L_fn_0x7b330_loc_0x7e5b2:
    // 0x7e5b2: XOR EBX, EBX
    eor w20, w20, w20
    tst w20, w20
    // 0x7e5b4: JMP .+143
    cfinv
    b L_fn_0x7b330_loc_0x7e648

L_fn_0x7b330_loc_0x7e5b9:
    // 0x7e5b9: MOV RDI, [RBP+0xffffff70]
    mov x16, x25
    sub x16, x16, #144
    ldr x24, [x28, x16]
    // 0x7e5c0: MOVZX R11L, [RDI+R10]
    mov x16, x24
    add x16, x16, x10
    add x7, x28, x16
    ldaprb w11, [x7]
    // 0x7e5c5: XOR R10L, R10L
    eor w10, w10, w10
    tst w10, w10
    // 0x7e5c8: JMP .+106
    cfinv
    b L_fn_0x7b330_loc_0x7e634

L_fn_0x7b330_loc_0x7e5ca:
    // 0x7e5ca: MOV RDI, [RBP+0xffffff70]
    mov x16, x25
    sub x16, x16, #144
    ldr x24, [x28, x16]
    // 0x7e5d1: MOVZX R11L, [RDI+R10]
    mov x16, x24
    add x16, x16, x10
    add x7, x28, x16
    ldaprb w11, [x7]
    // 0x7e5d6: SUB R10, R12
    subs x10, x10, x12
    // 0x7e5d9: SUB R11B, [RDI+R10]
    and w17, w11, #0xff
    mov x16, x24
    add x16, x16, x10
    add x7, x28, x16
    ldaprb w16, [x7]
    lsl w17, w17, #24
    subs w17, w17, w16, lsl #24
    lsr w17, w17, #24
    bfi x11, x17, #0, #8
    // 0x7e5dd: XOR R10L, R10L
    eor w10, w10, w10
    tst w10, w10
    // 0x7e5e0: CMP R9, 0x1
    cmp x9, #1
    // 0x7e5e4: SETNE R10B
    cset w16, ne
    bfi x10, x16, #0, #8
    // 0x7e5e8: JMP .+74
    b L_fn_0x7b330_loc_0x7e634

L_fn_0x7b330_loc_0x7e5ea:
    // 0x7e5ea: MOV RBX, [RBP+0xffffff70]
    mov x16, x25
    sub x16, x16, #144
    ldr x20, [x28, x16]
    // 0x7e5f1: MOV RDI, R10
    mov x24, x10
    // 0x7e5f4: SUB RDI, R12
    subs x24, x24, x12
    // 0x7e5f7: MOVZX R11L, [RBX+R10]
    mov x16, x20
    add x16, x16, x10
    add x7, x28, x16
    ldaprb w11, [x7]
    // 0x7e5fc: AND R10L, 0x3
    mov w16, #0x3
    ands w10, w10, w16
    // 0x7e600: JMP .+46
    cfinv
    b L_fn_0x7b330_loc_0x7e630

L_fn_0x7b330_loc_0x7e602:
    // 0x7e602: MOV RDI, [RBP+0xffffff70]
    mov x16, x25
    sub x16, x16, #144
    ldr x24, [x28, x16]
    // 0x7e609: MOVZX R11L, [RDI+R10]
    mov x16, x24
    add x16, x16, x10
    add x7, x28, x16
    ldaprb w11, [x7]
    // 0x7e60e: MOVZX R10L, [RDI+R10-0x1]
    mov x16, x24
    add x16, x16, x10
    sub x16, x16, #1
    add x7, x28, x16
    ldaprb w10, [x7]
    // 0x7e614: SHR R10, 0x4
    lsr x0, x10, #4
    ubfx x2, x10, #3, #1
    ubfx x3, x10, #63, #1
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x10, x0
    // 0x7e618: JMP .+26
    cfinv
    b L_fn_0x7b330_loc_0x7e634

L_fn_0x7b330_loc_0x7e61a:
    // 0x7e61a: MOV RBX, [RBP+0xffffff70]
    mov x16, x25
    sub x16, x16, #144
    ldr x20, [x28, x16]
    // 0x7e621: MOV RDI, R10
    mov x24, x10
    // 0x7e624: SUB RDI, R12
    subs x24, x24, x12
    // 0x7e627: MOVZX R11L, [RBX+R10]
    mov x16, x20
    add x16, x16, x10
    add x7, x28, x16
    ldaprb w11, [x7]
    // 0x7e62c: AND R10L, 0xf
    mov w16, #0xf
    ands w10, w10, w16
    cfinv

L_fn_0x7b330_loc_0x7e630:
    // 0x7e630: SUB R11B, [RBX+RDI]
    and w17, w11, #0xff
    mov x16, x20
    add x16, x16, x24
    add x7, x28, x16
    ldaprb w16, [x7]
    lsl w17, w17, #24
    subs w17, w17, w16, lsl #24
    lsr w17, w17, #24
    bfi x11, x17, #0, #8

L_fn_0x7b330_loc_0x7e634:
    // 0x7e634: MOVZX EDI, R11B
    uxtb w24, w11
    // 0x7e638: MOV R11, [RBP-0x48]
    mov x16, x25
    sub x16, x16, #72
    ldr x11, [x28, x16]
    // 0x7e63c: SHL R10, 0xa
    lsl x0, x10, #10
    ubfx x2, x10, #54, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x10, x0
    // 0x7e640: ADD R10, R11
    adds x10, x10, x11
    // 0x7e643: MOV EBX, [R10+4*RDI+0x4]
    mov x16, x10
    add x16, x16, x24, lsl #2
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_394
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_394
L_tso_ok_394:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_394:
    cfinv

L_fn_0x7b330_loc_0x7e648:
    // 0x7e648: MOVSXD RDI, R8L
    sxtw x24, w8
    // 0x7e64b: ADD ESI, EBX
    adds w23, w23, w20
    // 0x7e64d: LEA RBX, [RDI+2*RDI]
    mov x16, x24
    add x16, x16, x24, lsl #1
    mov x20, x16
    // 0x7e651: SHL RBX, 0x4
    lsl x0, x20, #4
    ubfx x2, x20, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x20, x0
    // 0x7e655: CMP ESI, [R14+RBX]
    mov x16, x14
    add x16, x16, x20
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_395
    ldr w16, [x28, x16]
    dmb ishld
    b L_tso_done_395
L_tso_ok_395:
    add x7, x28, x16
    ldapr w16, [x7]
L_tso_done_395:
    cmp w23, w16
    // 0x7e659: JGE .+262
    b.ge L_fn_0x7b330_loc_0x7e765

L_fn_0x7b330_loc_0x7e65f:
    // 0x7e65f: LEA RDI, [R14+RBX]
    mov x16, x14
    add x16, x16, x20
    mov x24, x16
    // 0x7e663: MOV RDX, [RBP+0xffffff78]
    mov x16, x25
    sub x16, x16, #136
    ldr x22, [x28, x16]
    // 0x7e66a: MOV RAX, R14
    mov x19, x14
    // 0x7e66d: MOV EAX, [RBP-0x40]
    mov x16, x25
    sub x16, x16, #64
    ldr w19, [x28, x16]
    // 0x7e670: CMP [RBP+0xfffffe90], R9
    mov x16, x25
    sub x16, x16, #368
    ldr x17, [x28, x16]
    cmp x17, x9
    // 0x7e677: MOV [RDI], ESI
    mov x16, x24
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_396
    dmb ish
    str w23, [x28, x16]
    b L_tso_done_396
L_tso_ok_396:
    add x7, x28, x16
    stlr w23, [x7]
L_tso_done_396:
    // 0x7e679: MOV RDI, [RBP-0x70]
    mov x16, x25
    sub x16, x16, #112
    ldr x24, [x28, x16]
    // 0x7e67d: MOV [R14+RBX+0x20], R15L
    mov x16, x14
    add x16, x16, x20
    add x16, x16, #32
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_397
    dmb ish
    str w15, [x28, x16]
    b L_tso_done_397
L_tso_ok_397:
    add x7, x28, x16
    stlr w15, [x7]
L_tso_done_397:
    // 0x7e682: MOV [R14+RBX+0x24], EDI
    mov x16, x14
    add x16, x16, x20
    add x16, x16, #36
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_398
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_398
L_tso_ok_398:
    add x7, x28, x16
    stlr w24, [x7]
L_tso_done_398:
    // 0x7e687: MOV EDI, [RDX]
    mov x16, x22
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_399
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_399
L_tso_ok_399:
    add x7, x28, x16
    ldapr w24, [x7]
L_tso_done_399:
    // 0x7e689: MOV [RBP+0xffffff28], EDI
    mov x16, x25
    sub x16, x16, #216
    str w24, [x28, x16]
    // 0x7e68f: MOV EDI, [RDX+0x4]
    mov x16, x22
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_400
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_400
L_tso_ok_400:
    add x7, x28, x16
    ldapr w24, [x7]
L_tso_done_400:
    // 0x7e692: MOV [RBP+0xffffff2c], EDI
    mov x16, x25
    sub x16, x16, #212
    str w24, [x28, x16]
    // 0x7e698: MOV EDI, [RDX+0x8]
    mov x16, x22
    add x16, x16, #8
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_401
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_401
L_tso_ok_401:
    add x7, x28, x16
    ldapr w24, [x7]
L_tso_done_401:
    // 0x7e69b: MOV [RBP+0xffffff30], EDI
    mov x16, x25
    sub x16, x16, #208
    str w24, [x28, x16]
    // 0x7e6a1: MOV EDI, [RDX+0xc]
    mov x16, x22
    add x16, x16, #12
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_402
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_402
L_tso_ok_402:
    add x7, x28, x16
    ldapr w24, [x7]
L_tso_done_402:
    // 0x7e6a4: MOV [RBP+0xffffff34], EDI
    mov x16, x25
    sub x16, x16, #204
    str w24, [x28, x16]
    // 0x7e6aa: MOV EDI, [RDX+0x10]
    mov x16, x22
    add x16, x16, #16
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_403
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_403
L_tso_ok_403:
    add x7, x28, x16
    ldapr w24, [x7]
L_tso_done_403:
    // 0x7e6ad: MOV [RBP+0xffffff38], EDI
    mov x16, x25
    sub x16, x16, #200
    str w24, [x28, x16]
    // 0x7e6b3: MOV EDI, [RDX+0x14]
    mov x16, x22
    add x16, x16, #20
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_404
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_404
L_tso_ok_404:
    add x7, x28, x16
    ldapr w24, [x7]
L_tso_done_404:
    // 0x7e6b6: MOV [RBP+0xffffff3c], EDI
    mov x16, x25
    sub x16, x16, #196
    str w24, [x28, x16]
    // 0x7e6bc: MOV EDI, [RDX+0x18]
    mov x16, x22
    add x16, x16, #24
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_405
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_405
L_tso_ok_405:
    add x7, x28, x16
    ldapr w24, [x7]
L_tso_done_405:
    // 0x7e6bf: MOV RDX, [RBP-0x68]
    mov x16, x25
    sub x16, x16, #104
    ldr x22, [x28, x16]
    // 0x7e6c3: MOV [RBP+0xffffff40], EDI
    mov x16, x25
    sub x16, x16, #192
    str w24, [x28, x16]
    // 0x7e6c9: MOV EDI, [RBP+4*RDX+0xffffff28]
    mov x16, x25
    add x16, x16, x22, lsl #2
    sub x16, x16, #216
    ldr w24, [x28, x16]
    // 0x7e6d0: Prefix(0xc5) Prefix(0xf8) VMOVUPS X0, [RBP+4*RDX-0xf8]
    mov x16, x25
    add x16, x16, x22, lsl #2
    sub x16, x16, #248
    ldr q0, [x28, x16]
    movi v16.16b, #0
    // 0x7e6d9: Prefix(0xc5) Prefix(0xf8) VMOVUPS X1, [RBP+4*RDX-0xe8]
    mov x16, x25
    add x16, x16, x22, lsl #2
    sub x16, x16, #232
    ldr q1, [x28, x16]
    movi v17.16b, #0
    // 0x7e6e2: Prefix(0xc5) Prefix(0xf8) VMOVUPS [RBP+4*RDX-0xf4], X0
    mov x16, x25
    add x16, x16, x22, lsl #2
    sub x16, x16, #244
    str q0, [x28, x16]
    // 0x7e6eb: Prefix(0xc5) Prefix(0xf8) VMOVUPS [RBP+4*RDX-0xe4], X1
    mov x16, x25
    add x16, x16, x22, lsl #2
    sub x16, x16, #228
    str q1, [x28, x16]
    // 0x7e6f4: MOV [RBP+0xffffff28], EDI
    mov x16, x25
    sub x16, x16, #216
    str w24, [x28, x16]
    // 0x7e6fa: MOV [R14+RBX+0x4], EDI
    mov x16, x14
    add x16, x16, x20
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_406
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_406
L_tso_ok_406:
    add x7, x28, x16
    stlr w24, [x7]
L_tso_done_406:
    // 0x7e6ff: MOV EDI, [RBP+0xffffff2c]
    mov x16, x25
    sub x16, x16, #212
    ldr w24, [x28, x16]
    // 0x7e705: MOV [R14+RBX+0x8], EDI
    mov x16, x14
    add x16, x16, x20
    add x16, x16, #8
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_407
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_407
L_tso_ok_407:
    add x7, x28, x16
    stlr w24, [x7]
L_tso_done_407:
    // 0x7e70a: MOV EDI, [RBP+0xffffff30]
    mov x16, x25
    sub x16, x16, #208
    ldr w24, [x28, x16]
    // 0x7e710: MOV [R14+RBX+0xc], EDI
    mov x16, x14
    add x16, x16, x20
    add x16, x16, #12
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_408
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_408
L_tso_ok_408:
    add x7, x28, x16
    stlr w24, [x7]
L_tso_done_408:
    // 0x7e715: MOV EDI, [RBP+0xffffff34]
    mov x16, x25
    sub x16, x16, #204
    ldr w24, [x28, x16]
    // 0x7e71b: MOV [R14+RBX+0x10], EDI
    mov x16, x14
    add x16, x16, x20
    add x16, x16, #16
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_409
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_409
L_tso_ok_409:
    add x7, x28, x16
    stlr w24, [x7]
L_tso_done_409:
    // 0x7e720: MOV EDI, [RBP+0xffffff38]
    mov x16, x25
    sub x16, x16, #200
    ldr w24, [x28, x16]
    // 0x7e726: MOV [R14+RBX+0x14], EDI
    mov x16, x14
    add x16, x16, x20
    add x16, x16, #20
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_410
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_410
L_tso_ok_410:
    add x7, x28, x16
    stlr w24, [x7]
L_tso_done_410:
    // 0x7e72b: MOV EDI, [RBP+0xffffff3c]
    mov x16, x25
    sub x16, x16, #196
    ldr w24, [x28, x16]
    // 0x7e731: MOV [R14+RBX+0x18], EDI
    mov x16, x14
    add x16, x16, x20
    add x16, x16, #24
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_411
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_411
L_tso_ok_411:
    add x7, x28, x16
    stlr w24, [x7]
L_tso_done_411:
    // 0x7e736: MOV EDI, [RBP+0xffffff40]
    mov x16, x25
    sub x16, x16, #192
    ldr w24, [x28, x16]
    // 0x7e73c: MOV [R14+RBX+0x1c], EDI
    mov x16, x14
    add x16, x16, x20
    add x16, x16, #28
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_412
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_412
L_tso_ok_412:
    add x7, x28, x16
    stlr w24, [x7]
L_tso_done_412:
    // 0x7e741: MOV [R14+RBX+0x28], 0x0
    mov w17, #0x0
    mov x16, x14
    add x16, x16, x20
    add x16, x16, #40
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_413
    dmb ish
    str w17, [x28, x16]
    b L_tso_done_413
L_tso_ok_413:
    add x7, x28, x16
    stlr w17, [x7]
L_tso_done_413:
    // 0x7e74a: MOV [R14+RBX+0x2c], EAX
    mov x16, x14
    add x16, x16, x20
    add x16, x16, #44
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_414
    dmb ish
    str w19, [x28, x16]
    b L_tso_done_414
L_tso_ok_414:
    add x7, x28, x16
    stlr w19, [x7]
L_tso_done_414:
    // 0x7e74f: JNE .+20
    b.ne L_fn_0x7b330_loc_0x7e765

L_fn_0x7b330_loc_0x7e751:
    // 0x7e751: MOV RDI, [RBP+0xfffffef0]
    mov x16, x25
    sub x16, x16, #272
    ldr x24, [x28, x16]
    // 0x7e758: MOV RBX, [RBP+0xfffffe90]
    mov x16, x25
    sub x16, x16, #368
    ldr x20, [x28, x16]
    // 0x7e75f: MOVSXD RCX, ECX
    sxtw x21, w21
    // 0x7e762: MOV [RDI+4*RCX], EBX
    mov x16, x24
    add x16, x16, x21, lsl #2
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_415
    dmb ish
    str w20, [x28, x16]
    b L_tso_done_415
L_tso_ok_415:
    add x7, x28, x16
    stlr w20, [x7]
L_tso_done_415:

L_fn_0x7b330_loc_0x7e765:
    // 0x7e765: INC R9
    cset w2, cs
    adds x9, x9, #1
    rmif x2, #63, #2
    // 0x7e768: ADD R8L, [RBP+0xfffffe68]
    mov x16, x25
    sub x16, x16, #408
    ldr w16, [x28, x16]
    adds w8, w8, w16
    // 0x7e76f: CMP R9, [RBP-0x38]
    mov x16, x25
    sub x16, x16, #56
    ldr x16, [x28, x16]
    cmp x9, x16
    // 0x7e773: JB .-521
    b.cc L_fn_0x7b330_loc_0x7e570

L_fn_0x7b330_loc_0x7e779:
    // 0x7e779: JMP .+256
    b L_fn_0x7b330_loc_0x7e87e

L_fn_0x7b330_loc_0x7e780:
    // 0x7e780: MOVSXD RCX, R13L
    sxtw x21, w13
    // 0x7e783: LEA RCX, [RCX+2*RCX]
    mov x16, x21
    add x16, x16, x21, lsl #1
    mov x21, x16
    // 0x7e787: SHL RCX, 0x4
    lsl x0, x21, #4
    ubfx x2, x21, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x21, x0
    // 0x7e78b: CMP ESI, [R14+RCX]
    mov x16, x14
    add x16, x16, x21
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_416
    ldr w16, [x28, x16]
    dmb ishld
    b L_tso_done_416
L_tso_ok_416:
    add x7, x28, x16
    ldapr w16, [x7]
L_tso_done_416:
    cmp w23, w16
    // 0x7e78f: JGE .+233
    b.ge L_fn_0x7b330_loc_0x7e87e

L_fn_0x7b330_loc_0x7e795:
    // 0x7e795: LEA RDX, [R14+RCX]
    mov x16, x14
    add x16, x16, x21
    mov x22, x16
    // 0x7e799: MOV RAX, R14
    mov x19, x14
    // 0x7e79c: MOV EAX, [RBP-0x40]
    mov x16, x25
    sub x16, x16, #64
    ldr w19, [x28, x16]
    // 0x7e79f: MOV [RDX], ESI
    mov x16, x22
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_417
    dmb ish
    str w23, [x28, x16]
    b L_tso_done_417
L_tso_ok_417:
    add x7, x28, x16
    stlr w23, [x7]
L_tso_done_417:
    // 0x7e7a1: MOV RDX, [RBP-0x70]
    mov x16, x25
    sub x16, x16, #112
    ldr x22, [x28, x16]
    // 0x7e7a5: MOV RSI, [RBP+0xffffff78]
    mov x16, x25
    sub x16, x16, #136
    ldr x23, [x28, x16]
    // 0x7e7ac: MOV [R14+RCX+0x20], R15L
    mov x16, x14
    add x16, x16, x21
    add x16, x16, #32
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_418
    dmb ish
    str w15, [x28, x16]
    b L_tso_done_418
L_tso_ok_418:
    add x7, x28, x16
    stlr w15, [x7]
L_tso_done_418:
    // 0x7e7b1: MOV [R14+RCX+0x24], EDX
    mov x16, x14
    add x16, x16, x21
    add x16, x16, #36
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_419
    dmb ish
    str w22, [x28, x16]
    b L_tso_done_419
L_tso_ok_419:
    add x7, x28, x16
    stlr w22, [x7]
L_tso_done_419:
    // 0x7e7b6: MOV EDX, [RSI]
    mov x16, x23
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_420
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_420
L_tso_ok_420:
    add x7, x28, x16
    ldapr w22, [x7]
L_tso_done_420:
    // 0x7e7b8: MOV [RBP+0xffffff28], EDX
    mov x16, x25
    sub x16, x16, #216
    str w22, [x28, x16]
    // 0x7e7be: MOV EDX, [RSI+0x4]
    mov x16, x23
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_421
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_421
L_tso_ok_421:
    add x7, x28, x16
    ldapr w22, [x7]
L_tso_done_421:
    // 0x7e7c1: MOV [RBP+0xffffff2c], EDX
    mov x16, x25
    sub x16, x16, #212
    str w22, [x28, x16]
    // 0x7e7c7: MOV EDX, [RSI+0x8]
    mov x16, x23
    add x16, x16, #8
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_422
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_422
L_tso_ok_422:
    add x7, x28, x16
    ldapr w22, [x7]
L_tso_done_422:
    // 0x7e7ca: MOV [RBP+0xffffff30], EDX
    mov x16, x25
    sub x16, x16, #208
    str w22, [x28, x16]
    // 0x7e7d0: MOV EDX, [RSI+0xc]
    mov x16, x23
    add x16, x16, #12
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_423
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_423
L_tso_ok_423:
    add x7, x28, x16
    ldapr w22, [x7]
L_tso_done_423:
    // 0x7e7d3: MOV [RBP+0xffffff34], EDX
    mov x16, x25
    sub x16, x16, #204
    str w22, [x28, x16]
    // 0x7e7d9: MOV EDX, [RSI+0x10]
    mov x16, x23
    add x16, x16, #16
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_424
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_424
L_tso_ok_424:
    add x7, x28, x16
    ldapr w22, [x7]
L_tso_done_424:
    // 0x7e7dc: MOV [RBP+0xffffff38], EDX
    mov x16, x25
    sub x16, x16, #200
    str w22, [x28, x16]
    // 0x7e7e2: MOV EDX, [RSI+0x14]
    mov x16, x23
    add x16, x16, #20
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_425
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_425
L_tso_ok_425:
    add x7, x28, x16
    ldapr w22, [x7]
L_tso_done_425:
    // 0x7e7e5: MOV [RBP+0xffffff3c], EDX
    mov x16, x25
    sub x16, x16, #196
    str w22, [x28, x16]
    // 0x7e7eb: MOV EDX, [RSI+0x18]
    mov x16, x23
    add x16, x16, #24
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_426
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_426
L_tso_ok_426:
    add x7, x28, x16
    ldapr w22, [x7]
L_tso_done_426:
    // 0x7e7ee: MOV RSI, [RBP-0x68]
    mov x16, x25
    sub x16, x16, #104
    ldr x23, [x28, x16]
    // 0x7e7f2: MOV [RBP+0xffffff40], EDX
    mov x16, x25
    sub x16, x16, #192
    str w22, [x28, x16]
    // 0x7e7f8: MOV EDX, [RBP+4*RSI+0xffffff28]
    mov x16, x25
    add x16, x16, x23, lsl #2
    sub x16, x16, #216
    ldr w22, [x28, x16]
    // 0x7e7ff: Prefix(0xc5) Prefix(0xf8) VMOVUPS X0, [RBP+4*RSI-0xf8]
    mov x16, x25
    add x16, x16, x23, lsl #2
    sub x16, x16, #248
    ldr q0, [x28, x16]
    movi v16.16b, #0
    // 0x7e808: Prefix(0xc5) Prefix(0xf8) VMOVUPS X1, [RBP+4*RSI-0xe8]
    mov x16, x25
    add x16, x16, x23, lsl #2
    sub x16, x16, #232
    ldr q1, [x28, x16]
    movi v17.16b, #0
    // 0x7e811: Prefix(0xc5) Prefix(0xf8) VMOVUPS [RBP+4*RSI-0xf4], X0
    mov x16, x25
    add x16, x16, x23, lsl #2
    sub x16, x16, #244
    str q0, [x28, x16]
    // 0x7e81a: Prefix(0xc5) Prefix(0xf8) VMOVUPS [RBP+4*RSI-0xe4], X1
    mov x16, x25
    add x16, x16, x23, lsl #2
    sub x16, x16, #228
    str q1, [x28, x16]
    // 0x7e823: MOV [RBP+0xffffff28], EDX
    mov x16, x25
    sub x16, x16, #216
    str w22, [x28, x16]
    // 0x7e829: MOV [R14+RCX+0x4], EDX
    mov x16, x14
    add x16, x16, x21
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_427
    dmb ish
    str w22, [x28, x16]
    b L_tso_done_427
L_tso_ok_427:
    add x7, x28, x16
    stlr w22, [x7]
L_tso_done_427:
    // 0x7e82e: MOV EDX, [RBP+0xffffff2c]
    mov x16, x25
    sub x16, x16, #212
    ldr w22, [x28, x16]
    // 0x7e834: MOV [R14+RCX+0x8], EDX
    mov x16, x14
    add x16, x16, x21
    add x16, x16, #8
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_428
    dmb ish
    str w22, [x28, x16]
    b L_tso_done_428
L_tso_ok_428:
    add x7, x28, x16
    stlr w22, [x7]
L_tso_done_428:
    // 0x7e839: MOV EDX, [RBP+0xffffff30]
    mov x16, x25
    sub x16, x16, #208
    ldr w22, [x28, x16]
    // 0x7e83f: MOV [R14+RCX+0xc], EDX
    mov x16, x14
    add x16, x16, x21
    add x16, x16, #12
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_429
    dmb ish
    str w22, [x28, x16]
    b L_tso_done_429
L_tso_ok_429:
    add x7, x28, x16
    stlr w22, [x7]
L_tso_done_429:
    // 0x7e844: MOV EDX, [RBP+0xffffff34]
    mov x16, x25
    sub x16, x16, #204
    ldr w22, [x28, x16]
    // 0x7e84a: MOV [R14+RCX+0x10], EDX
    mov x16, x14
    add x16, x16, x21
    add x16, x16, #16
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_430
    dmb ish
    str w22, [x28, x16]
    b L_tso_done_430
L_tso_ok_430:
    add x7, x28, x16
    stlr w22, [x7]
L_tso_done_430:
    // 0x7e84f: MOV EDX, [RBP+0xffffff38]
    mov x16, x25
    sub x16, x16, #200
    ldr w22, [x28, x16]
    // 0x7e855: MOV [R14+RCX+0x14], EDX
    mov x16, x14
    add x16, x16, x21
    add x16, x16, #20
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_431
    dmb ish
    str w22, [x28, x16]
    b L_tso_done_431
L_tso_ok_431:
    add x7, x28, x16
    stlr w22, [x7]
L_tso_done_431:
    // 0x7e85a: MOV EDX, [RBP+0xffffff3c]
    mov x16, x25
    sub x16, x16, #196
    ldr w22, [x28, x16]
    // 0x7e860: MOV [R14+RCX+0x18], EDX
    mov x16, x14
    add x16, x16, x21
    add x16, x16, #24
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_432
    dmb ish
    str w22, [x28, x16]
    b L_tso_done_432
L_tso_ok_432:
    add x7, x28, x16
    stlr w22, [x7]
L_tso_done_432:
    // 0x7e865: MOV EDX, [RBP+0xffffff40]
    mov x16, x25
    sub x16, x16, #192
    ldr w22, [x28, x16]
    // 0x7e86b: MOV [R14+RCX+0x1c], EDX
    mov x16, x14
    add x16, x16, x21
    add x16, x16, #28
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_433
    dmb ish
    str w22, [x28, x16]
    b L_tso_done_433
L_tso_ok_433:
    add x7, x28, x16
    stlr w22, [x7]
L_tso_done_433:
    // 0x7e870: MOV [R14+RCX+0x28], 0x0
    mov w17, #0x0
    mov x16, x14
    add x16, x16, x21
    add x16, x16, #40
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_434
    dmb ish
    str w17, [x28, x16]
    b L_tso_done_434
L_tso_ok_434:
    add x7, x28, x16
    stlr w17, [x7]
L_tso_done_434:
    // 0x7e879: MOV [R14+RCX+0x2c], EAX
    mov x16, x14
    add x16, x16, x21
    add x16, x16, #44
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_435
    dmb ish
    str w19, [x28, x16]
    b L_tso_done_435
L_tso_ok_435:
    add x7, x28, x16
    stlr w19, [x7]
L_tso_done_435:

L_fn_0x7b330_loc_0x7e87e:
    // 0x7e87e: MOV R12, [RBP+0xffffff70]
    mov x16, x25
    sub x16, x16, #144
    ldr x12, [x28, x16]
    // 0x7e885: MOV RDX, [RBP-0x38]
    mov x16, x25
    sub x16, x16, #56
    ldr x22, [x28, x16]
    // 0x7e889: MOV R13, [RBP+0xfffffed0]
    mov x16, x25
    sub x16, x16, #304
    ldr x13, [x28, x16]
    // 0x7e890: INC R15
    cset w2, cs
    adds x15, x15, #1
    rmif x2, #63, #2
    // 0x7e893: CMP R15, [RBP+0xfffffe48]
    mov x16, x25
    sub x16, x16, #440
    ldr x16, [x28, x16]
    cmp x15, x16
    // 0x7e89a: JNE .-1312
    b.ne L_fn_0x7b330_loc_0x7e380

L_fn_0x7b330_loc_0x7e8a0:
    // 0x7e8a0: CMP R13L, [RBP+0xfffffdf4]
    mov x16, x25
    sub x16, x16, #524
    ldr w16, [x28, x16]
    cmp w13, w16
    // 0x7e8a7: JGE .+119
    b.ge L_fn_0x7b330_loc_0x7e920

L_fn_0x7b330_loc_0x7e8a9:
    // 0x7e8a9: MOV R8, [RBP+0xfffffe70]
    mov x16, x25
    sub x16, x16, #400
    ldr x8, [x28, x16]
    // 0x7e8b0: MOV RAX, [RBP+0xfffffb90]
    mov x16, x25
    sub x16, x16, #1136
    ldr x19, [x28, x16]
    // 0x7e8b7: MOVSXD RSI, R13L
    sxtw x23, w13
    // 0x7e8ba: MOV R15, [RBP+0xfffffe58]
    mov x16, x25
    sub x16, x16, #424
    ldr x15, [x28, x16]
    // 0x7e8c1: MOV RDI, R8
    mov x24, x8
    // 0x7e8c4: LEA RAX, [RAX+RSI]
    mov x16, x19
    add x16, x16, x23
    mov x19, x16
    // 0x7e8c8: NEG RDI
    negs x24, x24
    // 0x7e8cb: CMP [RBP+0xfffffeb0], RAX
    mov x16, x25
    sub x16, x16, #336
    ldr x17, [x28, x16]
    cmp x17, x19
    // 0x7e8d2: MOV R9, RAX
    mov x9, x19
    // 0x7e8d5: LEA RDX, [RAX+RDI]
    mov x16, x19
    add x16, x16, x24
    mov x22, x16
    // 0x7e8d9: JAE .+88
    b.cs L_fn_0x7b330_loc_0x7e933

L_fn_0x7b330_loc_0x7e8db:
    // 0x7e8db: SUB R9, RAX
    subs x9, x9, x19
    // 0x7e8de: MOVSXD RDI, R9L
    sxtw x24, w9
    // 0x7e8e1: LEA RBX, [RAX+RDI]
    mov x16, x19
    add x16, x16, x24
    mov x20, x16
    // 0x7e8e5: CMP RBX, [RBP+0xfffffed8]
    mov x16, x25
    sub x16, x16, #296
    ldr x16, [x28, x16]
    cmp x20, x16
    // 0x7e8ec: JAE .+142
    b.cs L_fn_0x7b330_loc_0x7e980

L_fn_0x7b330_loc_0x7e8f2:
    // 0x7e8f2: DATA16 DATA16 DATA16 DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7e900:
    // 0x7e900: MOVZX ECX, [RBX]
    mov x16, x20
    add x7, x28, x16
    ldaprb w21, [x7]
    // 0x7e903: CMP CL, [RDX+RDI]
    and w17, w21, #0xff
    mov x16, x22
    add x16, x16, x24
    add x7, x28, x16
    ldaprb w16, [x7]
    lsl w17, w17, #24
    subs w17, w17, w16, lsl #24
    // 0x7e906: JNE .+114
    b.ne L_fn_0x7b330_loc_0x7e97a

L_fn_0x7b330_loc_0x7e908:
    // 0x7e908: LEA R9L, [RDI+0x1]
    mov x16, x24
    add x16, x16, #1
    mov w9, w16
    // 0x7e90c: MOVSXD RDI, R9L
    sxtw x24, w9
    // 0x7e90f: LEA RBX, [RAX+RDI]
    mov x16, x19
    add x16, x16, x24
    mov x20, x16
    // 0x7e913: CMP RBX, [RBP+0xfffffed8]
    mov x16, x25
    sub x16, x16, #296
    ldr x16, [x28, x16]
    cmp x20, x16
    // 0x7e91a: JB .-28
    b.cc L_fn_0x7b330_loc_0x7e900

L_fn_0x7b330_loc_0x7e91c:
    // 0x7e91c: JMP .+98
    b L_fn_0x7b330_loc_0x7e980

L_fn_0x7b330_loc_0x7e920:
    // 0x7e920: MOV RAX, [RBP+0xfffffef8]
    mov x16, x25
    sub x16, x16, #264
    ldr x19, [x28, x16]
    // 0x7e927: MOV R15, [RBP+0xfffffe58]
    mov x16, x25
    sub x16, x16, #424
    ldr x15, [x28, x16]
    // 0x7e92e: JMP .+334
    b L_fn_0x7b330_loc_0x7ea81

L_fn_0x7b330_loc_0x7e933:
    // 0x7e933: MOV RBX, [RDX]
    mov x16, x22
    add x7, x16, #7
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_436
    ldr x20, [x28, x16]
    dmb ishld
    b L_tso_done_436
L_tso_ok_436:
    add x7, x28, x16
    ldapr x20, [x7]
L_tso_done_436:
    // 0x7e936: MOV R9, RAX
    mov x9, x19
    // 0x7e939: XOR RBX, [RAX]
    mov x16, x19
    add x7, x16, #7
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_437
    ldr x16, [x28, x16]
    dmb ishld
    b L_tso_done_437
L_tso_ok_437:
    add x7, x28, x16
    ldapr x16, [x7]
L_tso_done_437:
    eor x20, x20, x16
    tst x20, x20
    // 0x7e93c: JNE .+44
    cfinv
    b.ne L_fn_0x7b330_loc_0x7e96a

L_fn_0x7b330_loc_0x7e93e:
    // 0x7e93e: MOV RCX, [RBP+0xfffffba0]
    mov x16, x25
    sub x16, x16, #1120
    ldr x21, [x28, x16]
    // 0x7e945: LEA R9, [RCX+RSI]
    mov x16, x21
    add x16, x16, x23
    mov x9, x16
    // 0x7e949: NOP [RAX]
    nop

L_fn_0x7b330_loc_0x7e950:
    // 0x7e950: CMP R9, [RBP+0xfffffeb0]
    mov x16, x25
    sub x16, x16, #336
    ldr x16, [x28, x16]
    cmp x9, x16
    // 0x7e957: JA .-126
    b.hi L_fn_0x7b330_loc_0x7e8db

L_fn_0x7b330_loc_0x7e959:
    // 0x7e959: MOV RBX, [R9+RDI]
    mov x16, x9
    add x16, x16, x24
    add x7, x16, #7
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_438
    ldr x20, [x28, x16]
    dmb ishld
    b L_tso_done_438
L_tso_ok_438:
    add x7, x28, x16
    ldapr x20, [x7]
L_tso_done_438:
    // 0x7e95d: XOR RBX, [R9]
    mov x16, x9
    add x7, x16, #7
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_439
    ldr x16, [x28, x16]
    dmb ishld
    b L_tso_done_439
L_tso_ok_439:
    add x7, x28, x16
    ldapr x16, [x7]
L_tso_done_439:
    eor x20, x20, x16
    tst x20, x20
    // 0x7e960: LEA R9, [R9+0x8]
    mov x16, x9
    add x16, x16, #8
    mov x9, x16
    // 0x7e964: JE .-22
    cfinv
    b.eq L_fn_0x7b330_loc_0x7e950

L_fn_0x7b330_loc_0x7e966:
    // 0x7e966: ADD R9, -0x8
    movz x16, #0xfff8, lsl #0
    movk x16, #0xffff, lsl #16
    movk x16, #0xffff, lsl #32
    movk x16, #0xffff, lsl #48
    adds x9, x9, x16
    cfinv

L_fn_0x7b330_loc_0x7e96a:
    // 0x7e96a: TZCNT RDX, RBX
    mov x0, x20
    rbit x1, x0
    clz x1, x1
    cmp x0, #0
    ccmp x1, #0, #0, ne
    mov x22, x1
    // 0x7e96f: SUB R9L, EAX
    subs w9, w9, w19
    // 0x7e972: SHR EDX, 0x3
    mov w4, w22
    lsr x0, x4, #3
    ubfx x2, x4, #2, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w22, w0
    // 0x7e975: ADD R9L, EDX
    adds w9, w9, w22
    // 0x7e978: JMP .+6
    cfinv
    b L_fn_0x7b330_loc_0x7e980

L_fn_0x7b330_loc_0x7e97a:
    // 0x7e97a: MOV R9L, EDI
    mov w9, w24
    // 0x7e97d: NOP [RAX]
    nop

L_fn_0x7b330_loc_0x7e980:
    // 0x7e980: MOV EDX, -0x2
    movz w22, #0xfffe
    movk w22, #0xffff, lsl #16
    // 0x7e985: MOV RCX, [RBP+0xfffffe70]
    mov x16, x25
    sub x16, x16, #400
    ldr x21, [x28, x16]
    // 0x7e98c: XOR EBX, EBX
    eor w20, w20, w20
    tst w20, w20
    // 0x7e98e: SUB EDX, R8L
    subs w22, w22, w8
    // 0x7e991: MOV R8B, [RAX-0x1]
    mov x16, x19
    sub x16, x16, #1
    add x7, x28, x16
    ldaprb w16, [x7]
    bfi x8, x16, #0, #8
    // 0x7e995: MOVSXD RDI, EDX
    sxtw x24, w22
    // 0x7e998: MOV DL, [RAX-0x2]
    mov x16, x19
    sub x16, x16, #2
    add x7, x28, x16
    ldaprb w16, [x7]
    bfi x22, x16, #0, #8
    // 0x7e99b: CMP DL, [RAX+RDI]
    and w17, w22, #0xff
    mov x16, x19
    add x16, x16, x24
    add x7, x28, x16
    ldaprb w16, [x7]
    lsl w17, w17, #24
    subs w17, w17, w16, lsl #24
    // 0x7e99e: MOV EDX, ECX
    mov w22, w21
    // 0x7e9a0: MOV RCX, [RBP+0xfffffe70]
    mov x16, x25
    sub x16, x16, #400
    ldr x21, [x28, x16]
    // 0x7e9a7: NOT EDX
    mvn w22, w22
    // 0x7e9a9: MOVSXD RDX, EDX
    sxtw x22, w22
    // 0x7e9ac: SETE BL
    cset w16, eq
    bfi x20, x16, #0, #8
    // 0x7e9af: INC EBX
    cset w2, cs
    adds w20, w20, #1
    rmif x2, #63, #2
    // 0x7e9b1: CMP R8B, [RAX+RDX]
    and w17, w8, #0xff
    mov x16, x19
    add x16, x16, x22
    add x7, x28, x16
    ldaprb w16, [x7]
    lsl w17, w17, #24
    subs w17, w17, w16, lsl #24
    // 0x7e9b5: MOV EAX, 0x0
    mov w19, #0x0
    // 0x7e9ba: CMOVNE EBX, EAX
    csel w20, w19, w20, ne
    // 0x7e9bd: MOV EAX, ECX
    mov w19, w21
    // 0x7e9bf: ADD R9L, EBX
    adds w9, w9, w20
    // 0x7e9c2: CMP R9L, ECX
    cmp w9, w21
    // 0x7e9c5: CMOVLE EAX, R9L
    csel w19, w9, w19, le
    // 0x7e9c9: CMP ECX, 0x8
    cmp w21, #8
    // 0x7e9cc: CMOVGE EAX, R9L
    csel w19, w9, w19, ge
    // 0x7e9d0: CMP EAX, 0x2
    cmp w19, #2
    // 0x7e9d3: JL .+157
    b.lt L_fn_0x7b330_loc_0x7ea76

L_fn_0x7b330_loc_0x7e9d9:
    // 0x7e9d9: MOV RDI, R12
    mov x24, x12
    // 0x7e9dc: MOV R12L, EBX
    mov w12, w20
    // 0x7e9df: MOV R8, R11
    mov x8, x11
    // 0x7e9e2: MOV [RBP+0xfffffed0], RAX
    mov x16, x25
    sub x16, x16, #304
    str x19, [x28, x16]
    // 0x7e9e9: XOR R9L, R9L
    eor w9, w9, w9
    tst w9, w9
    // 0x7e9ec: MOV R15, R11
    mov x15, x11
    // 0x7e9ef: XOR R12L, 0x3
    mov w16, #0x3
    eor w12, w12, w16
    tst w12, w12
    // 0x7e9f3: MOV EDX, R12L
    mov w22, w12
    // 0x7e9f6: CALL .+51285
    sub x26, x26, #8
    movz x16, #0xe9fb, lsl #0
    movk x16, #0x7, lsl #16
    str x16, [x28, x26]
    bl _fn_0x8b250
    // 0x7e9fb: ADD EAX, [RBP+0xffffff04]
    mov x16, x25
    sub x16, x16, #252
    ldr w16, [x28, x16]
    adds w19, w19, w16
    // 0x7ea01: TEST EBX, EBX
    tst w20, w20
    // 0x7ea03: JNE .+11
    cfinv
    b.ne L_fn_0x7b330_loc_0x7ea10

L_fn_0x7b330_loc_0x7ea05:
    // 0x7ea05: MOV ECX, R12L
    mov w21, w12
    // 0x7ea08: ADD EAX, [R15+4*RCX+0x6c00]
    mov x16, x15
    add x16, x16, x21, lsl #2
    movz x7, #0x6c00
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_440
    ldr w16, [x28, x16]
    dmb ishld
    b L_tso_done_440
L_tso_ok_440:
    add x6, x28, x16
    ldapr w16, [x6]
L_tso_done_440:
    adds w19, w19, w16
    cfinv

L_fn_0x7b330_loc_0x7ea10:
    // 0x7ea10: MOV RDI, [RBP+0xfffffed0]
    mov x16, x25
    sub x16, x16, #304
    ldr x24, [x28, x16]
    // 0x7ea17: MOV R11, R15
    mov x11, x15
    // 0x7ea1a: MOV R15, [RBP+0xfffffe58]
    mov x16, x25
    sub x16, x16, #424
    ldr x15, [x28, x16]
    // 0x7ea21: MOV R8, [RBP+0xfffffdc0]
    mov x16, x25
    sub x16, x16, #576
    ldr x8, [x28, x16]
    // 0x7ea28: MOV R9, [RBP-0x68]
    mov x16, x25
    sub x16, x16, #104
    ldr x9, [x28, x16]
    // 0x7ea2c: LEA EDX, [8*R12]
    lsl x16, x12, #3
    mov w22, w16
    // 0x7ea34: MOV ECX, EDI
    mov w21, w24
    // 0x7ea36: ADD ECX, -0x9
    movz w16, #0xfff7
    movk w16, #0xffff, lsl #16
    adds w21, w21, w16
    // 0x7ea39: JS .-3823
    cfinv
    b.mi L_fn_0x7b330_loc_0x7db50

L_fn_0x7b330_loc_0x7ea3f:
    // 0x7ea3f: MOV ESI, [R11+0x6004]
    mov x16, x11
    movz x7, #0x6004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_441
    ldr w23, [x28, x16]
    dmb ishld
    b L_tso_done_441
L_tso_ok_441:
    add x6, x28, x16
    ldapr w23, [x6]
L_tso_done_441:
    // 0x7ea46: OR EDX, 0x7
    mov w16, #0x7
    orr w22, w22, w16
    tst w22, w22
    // 0x7ea49: AND ESI, R13L
    ands w23, w23, w13
    // 0x7ea4c: SHL RSI, 0xa
    lsl x0, x23, #10
    ubfx x2, x23, #54, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x23, x0
    // 0x7ea50: ADD RSI, R11
    adds x23, x23, x11
    // 0x7ea53: CMP ECX, 0xfe
    cmp w21, #254
    // 0x7ea59: MOV EDX, [RSI+4*RDX+0x4004]
    mov x16, x23
    add x16, x16, x22, lsl #2
    movz x7, #0x4004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_442
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_442
L_tso_ok_442:
    add x6, x28, x16
    ldapr w22, [x6]
L_tso_done_442:
    // 0x7ea60: JG .-3829
    b.gt L_fn_0x7b330_loc_0x7db71

L_fn_0x7b330_loc_0x7ea66:
    // 0x7ea66: MOVSXD RCX, ECX
    sxtw x21, w21
    // 0x7ea69: MOV ECX, [R11+4*RCX+0x680c]
    mov x16, x11
    add x16, x16, x21, lsl #2
    movz x7, #0x680c
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_443
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_443
L_tso_ok_443:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_443:
    // 0x7ea71: JMP .-3813
    b L_fn_0x7b330_loc_0x7db91

L_fn_0x7b330_loc_0x7ea76:
    // 0x7ea76: MOV RAX, [RBP+0xfffffef8]
    mov x16, x25
    sub x16, x16, #264
    ldr x19, [x28, x16]
    // 0x7ea7d: MOV RDX, [RBP-0x38]
    mov x16, x25
    sub x16, x16, #56
    ldr x22, [x28, x16]

L_fn_0x7b330_loc_0x7ea81:
    // 0x7ea81: MOV R10L, EAX
    mov w10, w19
    // 0x7ea84: MOV R8, [RBP+0xfffffdc0]
    mov x16, x25
    sub x16, x16, #576
    ldr x8, [x28, x16]
    // 0x7ea8b: MOV R9, [RBP-0x68]
    mov x16, x25
    sub x16, x16, #104
    ldr x9, [x28, x16]
    // 0x7ea8f: INC R9
    cset w2, cs
    adds x9, x9, #1
    rmif x2, #63, #2
    // 0x7ea92: CMP R9, 0x7
    cmp x9, #7
    // 0x7ea96: JNE .-3500
    b.ne L_fn_0x7b330_loc_0x7dcf0

L_fn_0x7b330_loc_0x7ea9c:
    // 0x7ea9c: MOV RAX, [RBP+0xfffffe30]
    mov x16, x25
    sub x16, x16, #464
    ldr x19, [x28, x16]
    // 0x7eaa3: CMP R10L, EAX
    cmp w10, w19
    // 0x7eaa6: CMOVGE EAX, R10L
    csel w19, w10, w19, ge
    // 0x7eaaa: CMP EAX, [RBP+0xfffffba8]
    mov x16, x25
    sub x16, x16, #1112
    ldr w16, [x28, x16]
    cmp w19, w16
    // 0x7eab0: MOV [RBP+0xfffffe30], RAX
    mov x16, x25
    sub x16, x16, #464
    str x19, [x28, x16]
    // 0x7eab7: JGE .+2819
    b.ge L_fn_0x7b330_loc_0x7f5c0

L_fn_0x7b330_loc_0x7eabd:
    // 0x7eabd: MOV EAX, [RBP-0x5c]
    mov x16, x25
    sub x16, x16, #92
    ldr w19, [x28, x16]
    // 0x7eac0: MOV ECX, [RBP+0xfffffe84]
    mov x16, x25
    sub x16, x16, #380
    ldr w21, [x28, x16]
    // 0x7eac6: CMP EAX, ECX
    cmp w19, w21
    // 0x7eac8: CMOVL ECX, EAX
    csel w21, w19, w21, lt
    // 0x7eacb: MOV [RBP+0xfffffe84], ECX
    mov x16, x25
    sub x16, x16, #380
    str w21, [x28, x16]
    // 0x7ead1: JGE .+2739
    b.ge L_fn_0x7b330_loc_0x7f58a

L_fn_0x7b330_loc_0x7ead7:
    // 0x7ead7: CMP [RBP+0xfffffe78], 0x0
    mov x16, x25
    sub x16, x16, #392
    ldr w17, [x28, x16]
    cmp w17, #0
    // 0x7eade: JLE .+2726
    b.le L_fn_0x7b330_loc_0x7f58a

L_fn_0x7b330_loc_0x7eae4:
    // 0x7eae4: MOV RAX, [RBP+0xfffffdb8]
    mov x16, x25
    sub x16, x16, #584
    ldr x19, [x28, x16]
    // 0x7eaeb: MOV [RBP+0xffffff04], R10L
    mov x16, x25
    sub x16, x16, #252
    str w10, [x28, x16]
    // 0x7eaf2: ADD EAX, 0xde
    adds w19, w19, #222
    // 0x7eaf7: MOV [RBP+0xfffffdb8], RAX
    mov x16, x25
    sub x16, x16, #584
    str x19, [x28, x16]
    // 0x7eafe: MOV RAX, [RBP+0xfffffd70]
    mov x16, x25
    sub x16, x16, #656
    ldr x19, [x28, x16]
    // 0x7eb05: ADD EAX, 0xe0
    adds w19, w19, #224
    // 0x7eb0a: CDQE
    sxtw x19, w19
    // 0x7eb0c: MOV [RBP+0xfffffe00], RAX
    mov x16, x25
    sub x16, x16, #512
    str x19, [x28, x16]
    // 0x7eb13: XOR EAX, EAX
    eor w19, w19, w19
    tst w19, w19
    // 0x7eb15: DATA16 CS NOP [RAX+RAX]
    nop
    cfinv

L_fn_0x7b330_loc_0x7eb20:
    // 0x7eb20: MOV [RBP+0xfffffe28], EAX
    mov x16, x25
    sub x16, x16, #472
    str w19, [x28, x16]
    // 0x7eb26: CDQE
    sxtw x19, w19
    // 0x7eb28: MOV EDI, [RBP+8*RAX+0xfffff950]
    mov x16, x25
    add x16, x16, x19, lsl #3
    sub x16, x16, #1712
    ldr w24, [x28, x16]
    // 0x7eb2f: CMP EDI, R10L
    cmp w24, w10
    // 0x7eb32: JLE .+2633
    b.le L_fn_0x7b330_loc_0x7f581

L_fn_0x7b330_loc_0x7eb38:
    // 0x7eb38: MOV RCX, [RBP+0xffffff50]
    mov x16, x25
    sub x16, x16, #176
    ldr x21, [x28, x16]
    // 0x7eb3f: MOV R15, [RBP+0xfffffe30]
    mov x16, x25
    sub x16, x16, #464
    ldr x15, [x28, x16]
    // 0x7eb46: MOV EDX, [RBP-0x4c]
    mov x16, x25
    sub x16, x16, #76
    ldr w22, [x28, x16]
    // 0x7eb49: MOV R13L, [RBP+8*RAX+0xfffff954]
    mov x16, x25
    add x16, x16, x19, lsl #3
    sub x16, x16, #1708
    ldr w13, [x28, x16]
    // 0x7eb51: MOV EAX, [RBP+4*RAX+0xfffff920]
    mov x16, x25
    add x16, x16, x19, lsl #2
    sub x16, x16, #1760
    ldr w19, [x28, x16]
    // 0x7eb58: CMP EDI, R15L
    cmp w24, w15
    // 0x7eb5b: LEA ECX, [RDI+RCX]
    mov x16, x24
    add x16, x16, x21
    mov w21, w16
    // 0x7eb5e: CMOVGE R15L, EDI
    csel w15, w24, w15, ge
    // 0x7eb62: CMP EDX, ECX
    cmp w22, w21
    // 0x7eb64: MOV [RBP+0xfffffed0], RCX
    mov x16, x25
    sub x16, x16, #304
    str x21, [x28, x16]
    // 0x7eb6b: CMOVL EDX, ECX
    csel w22, w21, w22, lt
    // 0x7eb6e: ADD EAX, [RBP-0x5c]
    mov x16, x25
    sub x16, x16, #92
    ldr w16, [x28, x16]
    adds w19, w19, w16
    // 0x7eb71: MOV ECX, EDI
    mov w21, w24
    // 0x7eb73: ADD ECX, -0x9
    movz w16, #0xfff7
    movk w16, #0xffff, lsl #16
    adds w21, w21, w16
    // 0x7eb76: MOV [RBP+0xfffffe48], EAX
    mov x16, x25
    sub x16, x16, #440
    str w19, [x28, x16]
    // 0x7eb7c: JS .+66
    cfinv
    b.mi L_fn_0x7b330_loc_0x7ebc0

L_fn_0x7b330_loc_0x7eb7e:
    // 0x7eb7e: MOV EAX, [R11+0x6004]
    mov x16, x11
    movz x7, #0x6004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_444
    ldr w19, [x28, x16]
    dmb ishld
    b L_tso_done_444
L_tso_ok_444:
    add x6, x28, x16
    ldapr w19, [x6]
L_tso_done_444:
    // 0x7eb85: MOV RSI, [RBP+0xfffffe00]
    mov x16, x25
    sub x16, x16, #512
    ldr x23, [x28, x16]
    // 0x7eb8c: AND EAX, [RBP+0xffffff4c]
    mov x16, x25
    sub x16, x16, #180
    ldr w16, [x28, x16]
    ands w19, w19, w16
    // 0x7eb92: SHL RAX, 0xa
    lsl x0, x19, #10
    ubfx x2, x19, #54, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x19, x0
    // 0x7eb96: ADD RAX, R11
    adds x19, x19, x11
    // 0x7eb99: CMP ECX, 0xfe
    cmp w21, #254
    // 0x7eb9f: MOV EAX, [RAX+4*RSI+0x4004]
    mov x16, x19
    add x16, x16, x23, lsl #2
    movz x7, #0x4004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_445
    ldr w19, [x28, x16]
    dmb ishld
    b L_tso_done_445
L_tso_ok_445:
    add x6, x28, x16
    ldapr w19, [x6]
L_tso_done_445:
    // 0x7eba6: JG .+72
    b.gt L_fn_0x7b330_loc_0x7ebf0

L_fn_0x7b330_loc_0x7eba8:
    // 0x7eba8: MOVSXD RCX, ECX
    sxtw x21, w21
    // 0x7ebab: MOV EBX, [R11+4*RCX+0x680c]
    mov x16, x11
    add x16, x16, x21, lsl #2
    movz x7, #0x680c
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_446
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_446
L_tso_ok_446:
    add x6, x28, x16
    ldapr w20, [x6]
L_tso_done_446:
    // 0x7ebb3: JMP .+91
    b L_fn_0x7b330_loc_0x7ec10

L_fn_0x7b330_loc_0x7ebc0:
    // 0x7ebc0: MOV ECX, [R11+0x6004]
    mov x16, x11
    movz x7, #0x6004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_447
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_447
L_tso_ok_447:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_447:
    // 0x7ebc7: MOV RAX, [RBP+0xfffffdb8]
    mov x16, x25
    sub x16, x16, #584
    ldr x19, [x28, x16]
    // 0x7ebce: AND ECX, [RBP+0xffffff4c]
    mov x16, x25
    sub x16, x16, #180
    ldr w16, [x28, x16]
    ands w21, w21, w16
    // 0x7ebd4: LEA EAX, [RAX+RDI]
    mov x16, x19
    add x16, x16, x24
    mov w19, w16
    // 0x7ebd7: CDQE
    sxtw x19, w19
    // 0x7ebd9: SHL RCX, 0xa
    lsl x0, x21, #10
    ubfx x2, x21, #54, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x21, x0
    // 0x7ebdd: ADD RCX, R11
    adds x21, x21, x11
    // 0x7ebe0: MOV EBX, [RCX+4*RAX+0x4004]
    mov x16, x21
    add x16, x16, x19, lsl #2
    movz x7, #0x4004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_448
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_448
L_tso_ok_448:
    add x6, x28, x16
    ldapr w20, [x6]
L_tso_done_448:
    // 0x7ebe7: JMP .+41
    cfinv
    b L_fn_0x7b330_loc_0x7ec12

L_fn_0x7b330_loc_0x7ebf0:
    // 0x7ebf0: LEA ECX, [RDI+0xfffffef8]
    mov x16, x24
    sub x16, x16, #264
    mov w21, w16
    // 0x7ebf6: MOV EBX, 0x8a0
    mov w20, #0x8a0
    // 0x7ebfb: SHR ECX, 0x6
    mov w4, w21
    lsr x0, x4, #6
    ubfx x2, x4, #5, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x7ebfe: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7ec00: LZCNT ECX, ECX
    mov w0, w21
    clz w1, w0
    cmp w0, #0
    ccmp w1, #0, #0, ne
    mov w21, w1
    // 0x7ec04: SHL ECX, 0x6
    mov w4, w21
    lsl x0, x4, #6
    ubfx x2, x0, #32, #1
    eor x3, x0, x0, lsr #1
    ubfx x3, x3, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x7ec07: SUB EBX, ECX
    subs w20, w20, w21
    // 0x7ec09: ADD EBX, [R11+0x6c08]
    mov x16, x11
    movz x7, #0x6c08
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_449
    ldr w16, [x28, x16]
    dmb ishld
    b L_tso_done_449
L_tso_ok_449:
    add x6, x28, x16
    ldapr w16, [x6]
L_tso_done_449:
    adds w20, w20, w16
    cfinv

L_fn_0x7b330_loc_0x7ec10:
    // 0x7ec10: ADD EBX, EAX
    adds w20, w20, w19
    cfinv

L_fn_0x7b330_loc_0x7ec12:
    // 0x7ec12: MOV RAX, [RBP+0xfffffed0]
    mov x16, x25
    sub x16, x16, #304
    ldr x19, [x28, x16]
    // 0x7ec19: ADD EBX, [RBP+0xfffffe48]
    mov x16, x25
    sub x16, x16, #440
    ldr w16, [x28, x16]
    adds w20, w20, w16
    // 0x7ec1f: CMP [RBP-0x74], 0x7
    mov x16, x25
    sub x16, x16, #116
    ldr w17, [x28, x16]
    cmp w17, #7
    // 0x7ec23: LEA RCX, [RIP+0x1c85e06]
    movz x16, #0x4a30, lsl #0
    movk x16, #0x1d0, lsl #16
    mov x21, x16
    // 0x7ec2a: MOVSXD RSI, R13L
    sxtw x23, w13
    // 0x7ec2d: MOV [RBP+0xfffffe50], RDI
    mov x16, x25
    sub x16, x16, #432
    str x24, [x28, x16]
    // 0x7ec34: MOV [RBP-0x4c], EDX
    mov x16, x25
    sub x16, x16, #76
    str w22, [x28, x16]
    // 0x7ec37: MOV [RBP-0x68], RSI
    mov x16, x25
    sub x16, x16, #104
    str x23, [x28, x16]
    // 0x7ec3b: MOV [RBP+0xfffffe70], EBX
    mov x16, x25
    sub x16, x16, #400
    str w20, [x28, x16]
    // 0x7ec41: JLE .+505
    b.le L_fn_0x7b330_loc_0x7ee40

L_fn_0x7b330_loc_0x7ec47:
    // 0x7ec47: IMUL EAX, [RBP-0x58]
    mov x16, x25
    sub x16, x16, #88
    ldr w1, [x28, x16]
    smull x0, w19, w1
    cmp x0, w0, sxtw
    cset w2, ne
    mov w19, w0
    orr w2, w2, w2, lsl #1
    rmif x2, #0, #3
    // 0x7ec4b: CDQE
    sxtw x19, w19
    // 0x7ec4d: LEA RAX, [RAX+2*RAX]
    mov x16, x19
    add x16, x16, x19, lsl #1
    mov x19, x16
    // 0x7ec51: SHL RAX, 0x4
    lsl x0, x19, #4
    ubfx x2, x19, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x19, x0
    // 0x7ec55: CMP EBX, [R14+RAX]
    mov x16, x14
    add x16, x16, x19
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_450
    ldr w16, [x28, x16]
    dmb ishld
    b L_tso_done_450
L_tso_ok_450:
    add x7, x28, x16
    ldapr w16, [x7]
L_tso_done_450:
    cmp w20, w16
    // 0x7ec59: JGE .+96
    b.ge L_fn_0x7b330_loc_0x7ecbb

L_fn_0x7b330_loc_0x7ec5b:
    // 0x7ec5b: LEA RDX, [R14+RAX]
    mov x16, x14
    add x16, x16, x19
    mov x22, x16
    // 0x7ec5f: MOV RSI, [RBP+0xffffff78]
    mov x16, x25
    sub x16, x16, #136
    ldr x23, [x28, x16]
    // 0x7ec66: MOV [RDX], EBX
    mov x16, x22
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_451
    dmb ish
    str w20, [x28, x16]
    b L_tso_done_451
L_tso_ok_451:
    add x7, x28, x16
    stlr w20, [x7]
L_tso_done_451:
    // 0x7ec68: MOV RDX, [RBP-0x70]
    mov x16, x25
    sub x16, x16, #112
    ldr x22, [x28, x16]
    // 0x7ec6c: MOV [R14+RAX+0x20], EDI
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #32
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_452
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_452
L_tso_ok_452:
    add x7, x28, x16
    stlr w24, [x7]
L_tso_done_452:
    // 0x7ec71: MOV [R14+RAX+0x24], EDX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #36
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_453
    dmb ish
    str w22, [x28, x16]
    b L_tso_done_453
L_tso_ok_453:
    add x7, x28, x16
    stlr w22, [x7]
L_tso_done_453:
    // 0x7ec76: MOV [R14+RAX+0x4], R13L
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_454
    dmb ish
    str w13, [x28, x16]
    b L_tso_done_454
L_tso_ok_454:
    add x7, x28, x16
    stlr w13, [x7]
L_tso_done_454:
    // 0x7ec7b: MOV EDX, [RSI]
    mov x16, x23
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_455
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_455
L_tso_ok_455:
    add x7, x28, x16
    ldapr w22, [x7]
L_tso_done_455:
    // 0x7ec7d: MOV [R14+RAX+0x8], EDX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #8
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_456
    dmb ish
    str w22, [x28, x16]
    b L_tso_done_456
L_tso_ok_456:
    add x7, x28, x16
    stlr w22, [x7]
L_tso_done_456:
    // 0x7ec82: MOV EDX, [RSI+0x4]
    mov x16, x23
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_457
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_457
L_tso_ok_457:
    add x7, x28, x16
    ldapr w22, [x7]
L_tso_done_457:
    // 0x7ec85: MOV [R14+RAX+0xc], EDX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #12
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_458
    dmb ish
    str w22, [x28, x16]
    b L_tso_done_458
L_tso_ok_458:
    add x7, x28, x16
    stlr w22, [x7]
L_tso_done_458:
    // 0x7ec8a: MOV EDX, [RSI+0x8]
    mov x16, x23
    add x16, x16, #8
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_459
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_459
L_tso_ok_459:
    add x7, x28, x16
    ldapr w22, [x7]
L_tso_done_459:
    // 0x7ec8d: MOV [R14+RAX+0x10], EDX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #16
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_460
    dmb ish
    str w22, [x28, x16]
    b L_tso_done_460
L_tso_ok_460:
    add x7, x28, x16
    stlr w22, [x7]
L_tso_done_460:
    // 0x7ec92: MOV EDX, [RSI+0xc]
    mov x16, x23
    add x16, x16, #12
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_461
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_461
L_tso_ok_461:
    add x7, x28, x16
    ldapr w22, [x7]
L_tso_done_461:
    // 0x7ec95: MOV [R14+RAX+0x14], EDX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #20
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_462
    dmb ish
    str w22, [x28, x16]
    b L_tso_done_462
L_tso_ok_462:
    add x7, x28, x16
    stlr w22, [x7]
L_tso_done_462:
    // 0x7ec9a: MOV EDX, [RSI+0x10]
    mov x16, x23
    add x16, x16, #16
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_463
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_463
L_tso_ok_463:
    add x7, x28, x16
    ldapr w22, [x7]
L_tso_done_463:
    // 0x7ec9d: MOV [R14+RAX+0x18], EDX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #24
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_464
    dmb ish
    str w22, [x28, x16]
    b L_tso_done_464
L_tso_ok_464:
    add x7, x28, x16
    stlr w22, [x7]
L_tso_done_464:
    // 0x7eca2: MOV EDX, [RSI+0x14]
    mov x16, x23
    add x16, x16, #20
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_465
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_465
L_tso_ok_465:
    add x7, x28, x16
    ldapr w22, [x7]
L_tso_done_465:
    // 0x7eca5: MOV ESI, [RBP-0x40]
    mov x16, x25
    sub x16, x16, #64
    ldr w23, [x28, x16]
    // 0x7eca8: MOV [R14+RAX+0x1c], EDX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #28
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_466
    dmb ish
    str w22, [x28, x16]
    b L_tso_done_466
L_tso_ok_466:
    add x7, x28, x16
    stlr w22, [x7]
L_tso_done_466:
    // 0x7ecad: MOV [R14+RAX+0x28], 0x0
    mov w17, #0x0
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #40
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_467
    dmb ish
    str w17, [x28, x16]
    b L_tso_done_467
L_tso_ok_467:
    add x7, x28, x16
    stlr w17, [x7]
L_tso_done_467:
    // 0x7ecb6: MOV [R14+RAX+0x2c], ESI
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #44
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_468
    dmb ish
    str w23, [x28, x16]
    b L_tso_done_468
L_tso_ok_468:
    add x7, x28, x16
    stlr w23, [x7]
L_tso_done_468:

L_fn_0x7b330_loc_0x7ecbb:
    // 0x7ecbb: MOV RAX, [RBP+0xfffffd68]
    mov x16, x25
    sub x16, x16, #664
    ldr x19, [x28, x16]
    // 0x7ecc2: MOV EDX, 0x1
    mov w22, #0x1
    // 0x7ecc7: MOV R10L, EBX
    mov w10, w20
    // 0x7ecca: LEA EAX, [RAX+RDI]
    mov x16, x19
    add x16, x16, x24
    mov w19, w16
    // 0x7eccd: IMUL EAX, [RBP-0x58]
    mov x16, x25
    sub x16, x16, #88
    ldr w1, [x28, x16]
    smull x0, w19, w1
    cmp x0, w0, sxtw
    cset w2, ne
    mov w19, w0
    orr w2, w2, w2, lsl #1
    rmif x2, #0, #3
    // 0x7ecd1: INC EAX
    cset w2, cs
    adds w19, w19, #1
    rmif x2, #63, #2
    // 0x7ecd3: DATA16 DATA16 DATA16 CS NOP [RAX+RAX]
    nop
    cfinv

L_fn_0x7b330_loc_0x7ece0:
    // 0x7ece0: MOV RSI, [RBP+0xfffffed0]
    mov x16, x25
    sub x16, x16, #304
    ldr x23, [x28, x16]
    // 0x7ece7: MOV EBX, [R11]
    mov x16, x11
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_469
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_469
L_tso_ok_469:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_469:
    // 0x7ecea: LEA R8, [RSI+RDX]
    mov x16, x23
    add x16, x16, x22
    mov x8, x16
    // 0x7ecee: CMP RBX, 0x5
    cmp x20, #5
    // 0x7ecf2: JA .+33
    b.hi L_fn_0x7b330_loc_0x7ed15

L_fn_0x7b330_loc_0x7ecf4:
    // 0x7ecf4: MOVSXD RBX, [RCX+4*RBX]
    mov x16, x21
    add x16, x16, x20, lsl #2
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_470
    ldrsw x20, [x28, x16]
    dmb ishld
    b L_tso_done_470
L_tso_ok_470:
    add x7, x28, x16
    ldapr w20, [x7]
    sxtw x20, w20
L_tso_done_470:
    // 0x7ecf8: LEA EDI, [R8-0x1]
    mov x16, x8
    sub x16, x16, #1
    mov w24, w16
    // 0x7ecfc: MOVSXD RSI, EDI
    sxtw x23, w24
    // 0x7ecff: ADD RBX, RCX
    adds x20, x20, x21
    // 0x7ed02: JMP RBX
    mov x0, x20
    cfinv
    mrs x17, nzcv
    movz x16, #0xb330, lsl #0
    movk x16, #0x7, lsl #16
    cmp x0, x16
    b.lo L_fn_0x7b330_outside_0x7ed02
    movz x16, #0x132a, lsl #0
    movk x16, #0x8, lsl #16
    cmp x0, x16
    b.hs L_fn_0x7b330_outside_0x7ed02
    msr nzcv, x17
    movz x16, #0xed04, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7ed04
    movz x16, #0xed19, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7ed19
    movz x16, #0xed22, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7ed22
    movz x16, #0xed3b, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7ed3b
    movz x16, #0xed4c, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7ed4c
    movz x16, #0xed5d, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7ed5d
    b L_fn_0x7b330_not_local_0x7ed02
L_fn_0x7b330_outside_0x7ed02:
    msr nzcv, x17
L_fn_0x7b330_not_local_0x7ed02:
    ldr x30, [sp], #16
    b _recomp_indirect_jump

L_fn_0x7b330_loc_0x7ed04:
    // 0x7ed04: MOVZX R9L, [R12+RSI]
    mov x16, x12
    add x16, x16, x23
    add x7, x28, x16
    ldaprb w9, [x7]
    // 0x7ed09: SUB RSI, [RBP-0x68]
    mov x16, x25
    sub x16, x16, #104
    ldr x16, [x28, x16]
    subs x23, x23, x16
    // 0x7ed0d: SUB R9B, [R12+RSI]
    and w17, w9, #0xff
    mov x16, x12
    add x16, x16, x23
    add x7, x28, x16
    ldaprb w16, [x7]
    lsl w17, w17, #24
    subs w17, w17, w16, lsl #24
    lsr w17, w17, #24
    bfi x9, x17, #0, #8
    // 0x7ed11: XOR ESI, ESI
    eor w23, w23, w23
    tst w23, w23
    // 0x7ed13: JMP .+91
    cfinv
    b L_fn_0x7b330_loc_0x7ed70

L_fn_0x7b330_loc_0x7ed15:
    // 0x7ed15: XOR EDI, EDI
    eor w24, w24, w24
    tst w24, w24
    // 0x7ed17: JMP .+102
    cfinv
    b L_fn_0x7b330_loc_0x7ed7f

L_fn_0x7b330_loc_0x7ed19:
    // 0x7ed19: MOVZX R9L, [R12+RSI]
    mov x16, x12
    add x16, x16, x23
    add x7, x28, x16
    ldaprb w9, [x7]
    // 0x7ed1e: XOR ESI, ESI
    eor w23, w23, w23
    tst w23, w23
    // 0x7ed20: JMP .+78
    cfinv
    b L_fn_0x7b330_loc_0x7ed70

L_fn_0x7b330_loc_0x7ed22:
    // 0x7ed22: MOVZX R9L, [R12+RSI]
    mov x16, x12
    add x16, x16, x23
    add x7, x28, x16
    ldaprb w9, [x7]
    // 0x7ed27: SUB RSI, [RBP-0x68]
    mov x16, x25
    sub x16, x16, #104
    ldr x16, [x28, x16]
    subs x23, x23, x16
    // 0x7ed2b: SUB R9B, [R12+RSI]
    and w17, w9, #0xff
    mov x16, x12
    add x16, x16, x23
    add x7, x28, x16
    ldaprb w16, [x7]
    lsl w17, w17, #24
    subs w17, w17, w16, lsl #24
    lsr w17, w17, #24
    bfi x9, x17, #0, #8
    // 0x7ed2f: XOR ESI, ESI
    eor w23, w23, w23
    tst w23, w23
    // 0x7ed31: CMP RDX, 0x1
    cmp x22, #1
    // 0x7ed35: SETNE SIB
    cset w16, ne
    bfi x23, x16, #0, #8
    // 0x7ed39: JMP .+53
    b L_fn_0x7b330_loc_0x7ed70

L_fn_0x7b330_loc_0x7ed3b:
    // 0x7ed3b: MOV RDI, RSI
    mov x24, x23
    // 0x7ed3e: SUB RDI, [RBP-0x68]
    mov x16, x25
    sub x16, x16, #104
    ldr x16, [x28, x16]
    subs x24, x24, x16
    // 0x7ed42: MOVZX R9L, [R12+RSI]
    mov x16, x12
    add x16, x16, x23
    add x7, x28, x16
    ldaprb w9, [x7]
    // 0x7ed47: AND ESI, 0x3
    mov w16, #0x3
    ands w23, w23, w16
    // 0x7ed4a: JMP .+32
    cfinv
    b L_fn_0x7b330_loc_0x7ed6c

L_fn_0x7b330_loc_0x7ed4c:
    // 0x7ed4c: MOVZX R9L, [R12+RSI]
    mov x16, x12
    add x16, x16, x23
    add x7, x28, x16
    ldaprb w9, [x7]
    // 0x7ed51: MOVZX ESI, [R12+RSI-0x1]
    mov x16, x12
    add x16, x16, x23
    sub x16, x16, #1
    add x7, x28, x16
    ldaprb w23, [x7]
    // 0x7ed57: SHR RSI, 0x4
    lsr x0, x23, #4
    ubfx x2, x23, #3, #1
    ubfx x3, x23, #63, #1
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x23, x0
    // 0x7ed5b: JMP .+19
    cfinv
    b L_fn_0x7b330_loc_0x7ed70

L_fn_0x7b330_loc_0x7ed5d:
    // 0x7ed5d: MOV RDI, RSI
    mov x24, x23
    // 0x7ed60: SUB RDI, [RBP-0x68]
    mov x16, x25
    sub x16, x16, #104
    ldr x16, [x28, x16]
    subs x24, x24, x16
    // 0x7ed64: MOVZX R9L, [R12+RSI]
    mov x16, x12
    add x16, x16, x23
    add x7, x28, x16
    ldaprb w9, [x7]
    // 0x7ed69: AND ESI, 0xf
    mov w16, #0xf
    ands w23, w23, w16
    cfinv

L_fn_0x7b330_loc_0x7ed6c:
    // 0x7ed6c: SUB R9B, [R12+RDI]
    and w17, w9, #0xff
    mov x16, x12
    add x16, x16, x24
    add x7, x28, x16
    ldaprb w16, [x7]
    lsl w17, w17, #24
    subs w17, w17, w16, lsl #24
    lsr w17, w17, #24
    bfi x9, x17, #0, #8

L_fn_0x7b330_loc_0x7ed70:
    // 0x7ed70: SHL RSI, 0xa
    lsl x0, x23, #10
    ubfx x2, x23, #54, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x23, x0
    // 0x7ed74: MOVZX EDI, R9B
    uxtb w24, w9
    // 0x7ed78: ADD RSI, R11
    adds x23, x23, x11
    // 0x7ed7b: MOV EDI, [RSI+4*RDI+0x4]
    mov x16, x23
    add x16, x16, x24, lsl #2
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_471
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_471
L_tso_ok_471:
    add x7, x28, x16
    ldapr w24, [x7]
L_tso_done_471:
    cfinv

L_fn_0x7b330_loc_0x7ed7f:
    // 0x7ed7f: MOVSXD RSI, EAX
    sxtw x23, w19
    // 0x7ed82: ADD R10L, EDI
    adds w10, w10, w24
    // 0x7ed85: LEA RDI, [RSI+2*RSI]
    mov x16, x23
    add x16, x16, x23, lsl #1
    mov x24, x16
    // 0x7ed89: SHL RDI, 0x4
    lsl x0, x24, #4
    ubfx x2, x24, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x24, x0
    // 0x7ed8d: CMP R10L, [R14+RDI]
    mov x16, x14
    add x16, x16, x24
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_472
    ldr w16, [x28, x16]
    dmb ishld
    b L_tso_done_472
L_tso_ok_472:
    add x7, x28, x16
    ldapr w16, [x7]
L_tso_done_472:
    cmp w10, w16
    // 0x7ed91: JGE .+134
    b.ge L_fn_0x7b330_loc_0x7ee1d

L_fn_0x7b330_loc_0x7ed97:
    // 0x7ed97: LEA RSI, [R14+RDI]
    mov x16, x14
    add x16, x16, x24
    mov x23, x16
    // 0x7ed9b: MOV RBX, [RBP+0xffffff78]
    mov x16, x25
    sub x16, x16, #136
    ldr x20, [x28, x16]
    // 0x7eda2: MOV R9L, [RBP-0x40]
    mov x16, x25
    sub x16, x16, #64
    ldr w9, [x28, x16]
    // 0x7eda6: CMP [RBP+0xfffffe90], RDX
    mov x16, x25
    sub x16, x16, #368
    ldr x17, [x28, x16]
    cmp x17, x22
    // 0x7edad: MOV [RSI], R10L
    mov x16, x23
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_473
    dmb ish
    str w10, [x28, x16]
    b L_tso_done_473
L_tso_ok_473:
    add x7, x28, x16
    stlr w10, [x7]
L_tso_done_473:
    // 0x7edb0: MOV RSI, [RBP+0xfffffe50]
    mov x16, x25
    sub x16, x16, #432
    ldr x23, [x28, x16]
    // 0x7edb7: MOV [R14+RDI+0x20], ESI
    mov x16, x14
    add x16, x16, x24
    add x16, x16, #32
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_474
    dmb ish
    str w23, [x28, x16]
    b L_tso_done_474
L_tso_ok_474:
    add x7, x28, x16
    stlr w23, [x7]
L_tso_done_474:
    // 0x7edbc: MOV RSI, [RBP-0x70]
    mov x16, x25
    sub x16, x16, #112
    ldr x23, [x28, x16]
    // 0x7edc0: MOV [R14+RDI+0x24], ESI
    mov x16, x14
    add x16, x16, x24
    add x16, x16, #36
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_475
    dmb ish
    str w23, [x28, x16]
    b L_tso_done_475
L_tso_ok_475:
    add x7, x28, x16
    stlr w23, [x7]
L_tso_done_475:
    // 0x7edc5: MOV [R14+RDI+0x4], R13L
    mov x16, x14
    add x16, x16, x24
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_476
    dmb ish
    str w13, [x28, x16]
    b L_tso_done_476
L_tso_ok_476:
    add x7, x28, x16
    stlr w13, [x7]
L_tso_done_476:
    // 0x7edca: MOV ESI, [RBX]
    mov x16, x20
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_477
    ldr w23, [x28, x16]
    dmb ishld
    b L_tso_done_477
L_tso_ok_477:
    add x7, x28, x16
    ldapr w23, [x7]
L_tso_done_477:
    // 0x7edcc: MOV [R14+RDI+0x8], ESI
    mov x16, x14
    add x16, x16, x24
    add x16, x16, #8
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_478
    dmb ish
    str w23, [x28, x16]
    b L_tso_done_478
L_tso_ok_478:
    add x7, x28, x16
    stlr w23, [x7]
L_tso_done_478:
    // 0x7edd1: MOV ESI, [RBX+0x4]
    mov x16, x20
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_479
    ldr w23, [x28, x16]
    dmb ishld
    b L_tso_done_479
L_tso_ok_479:
    add x7, x28, x16
    ldapr w23, [x7]
L_tso_done_479:
    // 0x7edd4: MOV [R14+RDI+0xc], ESI
    mov x16, x14
    add x16, x16, x24
    add x16, x16, #12
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_480
    dmb ish
    str w23, [x28, x16]
    b L_tso_done_480
L_tso_ok_480:
    add x7, x28, x16
    stlr w23, [x7]
L_tso_done_480:
    // 0x7edd9: MOV ESI, [RBX+0x8]
    mov x16, x20
    add x16, x16, #8
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_481
    ldr w23, [x28, x16]
    dmb ishld
    b L_tso_done_481
L_tso_ok_481:
    add x7, x28, x16
    ldapr w23, [x7]
L_tso_done_481:
    // 0x7eddc: MOV [R14+RDI+0x10], ESI
    mov x16, x14
    add x16, x16, x24
    add x16, x16, #16
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_482
    dmb ish
    str w23, [x28, x16]
    b L_tso_done_482
L_tso_ok_482:
    add x7, x28, x16
    stlr w23, [x7]
L_tso_done_482:
    // 0x7ede1: MOV ESI, [RBX+0xc]
    mov x16, x20
    add x16, x16, #12
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_483
    ldr w23, [x28, x16]
    dmb ishld
    b L_tso_done_483
L_tso_ok_483:
    add x7, x28, x16
    ldapr w23, [x7]
L_tso_done_483:
    // 0x7ede4: MOV [R14+RDI+0x14], ESI
    mov x16, x14
    add x16, x16, x24
    add x16, x16, #20
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_484
    dmb ish
    str w23, [x28, x16]
    b L_tso_done_484
L_tso_ok_484:
    add x7, x28, x16
    stlr w23, [x7]
L_tso_done_484:
    // 0x7ede9: MOV ESI, [RBX+0x10]
    mov x16, x20
    add x16, x16, #16
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_485
    ldr w23, [x28, x16]
    dmb ishld
    b L_tso_done_485
L_tso_ok_485:
    add x7, x28, x16
    ldapr w23, [x7]
L_tso_done_485:
    // 0x7edec: MOV [R14+RDI+0x18], ESI
    mov x16, x14
    add x16, x16, x24
    add x16, x16, #24
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_486
    dmb ish
    str w23, [x28, x16]
    b L_tso_done_486
L_tso_ok_486:
    add x7, x28, x16
    stlr w23, [x7]
L_tso_done_486:
    // 0x7edf1: MOV ESI, [RBX+0x14]
    mov x16, x20
    add x16, x16, #20
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_487
    ldr w23, [x28, x16]
    dmb ishld
    b L_tso_done_487
L_tso_ok_487:
    add x7, x28, x16
    ldapr w23, [x7]
L_tso_done_487:
    // 0x7edf4: MOV [R14+RDI+0x1c], ESI
    mov x16, x14
    add x16, x16, x24
    add x16, x16, #28
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_488
    dmb ish
    str w23, [x28, x16]
    b L_tso_done_488
L_tso_ok_488:
    add x7, x28, x16
    stlr w23, [x7]
L_tso_done_488:
    // 0x7edf9: MOV [R14+RDI+0x28], 0x0
    mov w17, #0x0
    mov x16, x14
    add x16, x16, x24
    add x16, x16, #40
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_489
    dmb ish
    str w17, [x28, x16]
    b L_tso_done_489
L_tso_ok_489:
    add x7, x28, x16
    stlr w17, [x7]
L_tso_done_489:
    // 0x7ee02: MOV [R14+RDI+0x2c], R9L
    mov x16, x14
    add x16, x16, x24
    add x16, x16, #44
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_490
    dmb ish
    str w9, [x28, x16]
    b L_tso_done_490
L_tso_ok_490:
    add x7, x28, x16
    stlr w9, [x7]
L_tso_done_490:
    // 0x7ee07: JNE .+20
    b.ne L_fn_0x7b330_loc_0x7ee1d

L_fn_0x7b330_loc_0x7ee09:
    // 0x7ee09: MOV RDI, [RBP+0xfffffef0]
    mov x16, x25
    sub x16, x16, #272
    ldr x24, [x28, x16]
    // 0x7ee10: MOV RBX, [RBP+0xfffffe90]
    mov x16, x25
    sub x16, x16, #368
    ldr x20, [x28, x16]
    // 0x7ee17: MOVSXD RSI, R8L
    sxtw x23, w8
    // 0x7ee1a: MOV [RDI+4*RSI], EBX
    mov x16, x24
    add x16, x16, x23, lsl #2
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_491
    dmb ish
    str w20, [x28, x16]
    b L_tso_done_491
L_tso_ok_491:
    add x7, x28, x16
    stlr w20, [x7]
L_tso_done_491:

L_fn_0x7b330_loc_0x7ee1d:
    // 0x7ee1d: INC RDX
    cset w2, cs
    adds x22, x22, #1
    rmif x2, #63, #2
    // 0x7ee20: ADD EAX, [RBP+0xfffffe68]
    mov x16, x25
    sub x16, x16, #408
    ldr w16, [x28, x16]
    adds w19, w19, w16
    // 0x7ee26: CMP RDX, [RBP-0x38]
    mov x16, x25
    sub x16, x16, #56
    ldr x16, [x28, x16]
    cmp x22, x16
    // 0x7ee2a: JB .-336
    b.cc L_fn_0x7b330_loc_0x7ece0

L_fn_0x7b330_loc_0x7ee30:
    // 0x7ee30: JMP .+136
    b L_fn_0x7b330_loc_0x7eebd

L_fn_0x7b330_loc_0x7ee40:
    // 0x7ee40: CDQE
    sxtw x19, w19
    // 0x7ee42: LEA RAX, [RAX+2*RAX]
    mov x16, x19
    add x16, x16, x19, lsl #1
    mov x19, x16
    // 0x7ee46: SHL RAX, 0x4
    lsl x0, x19, #4
    ubfx x2, x19, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x19, x0
    // 0x7ee4a: CMP EBX, [R14+RAX]
    mov x16, x14
    add x16, x16, x19
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_492
    ldr w16, [x28, x16]
    dmb ishld
    b L_tso_done_492
L_tso_ok_492:
    add x7, x28, x16
    ldapr w16, [x7]
L_tso_done_492:
    cmp w20, w16
    // 0x7ee4e: JGE .+109
    b.ge L_fn_0x7b330_loc_0x7eebd

L_fn_0x7b330_loc_0x7ee50:
    // 0x7ee50: MOV ECX, [RBP+0xfffffe70]
    mov x16, x25
    sub x16, x16, #400
    ldr w21, [x28, x16]
    // 0x7ee56: LEA RDX, [R14+RAX]
    mov x16, x14
    add x16, x16, x19
    mov x22, x16
    // 0x7ee5a: MOV [RDX], ECX
    mov x16, x22
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_493
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_493
L_tso_ok_493:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_493:
    // 0x7ee5c: MOV RCX, [RBP+0xfffffe50]
    mov x16, x25
    sub x16, x16, #432
    ldr x21, [x28, x16]
    // 0x7ee63: MOV [R14+RAX+0x20], ECX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #32
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_494
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_494
L_tso_ok_494:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_494:
    // 0x7ee68: MOV RCX, [RBP-0x70]
    mov x16, x25
    sub x16, x16, #112
    ldr x21, [x28, x16]
    // 0x7ee6c: MOV [R14+RAX+0x24], ECX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #36
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_495
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_495
L_tso_ok_495:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_495:
    // 0x7ee71: MOV RCX, [RBP+0xffffff78]
    mov x16, x25
    sub x16, x16, #136
    ldr x21, [x28, x16]
    // 0x7ee78: MOV [R14+RAX+0x4], R13L
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_496
    dmb ish
    str w13, [x28, x16]
    b L_tso_done_496
L_tso_ok_496:
    add x7, x28, x16
    stlr w13, [x7]
L_tso_done_496:
    // 0x7ee7d: MOV EDX, [RCX]
    mov x16, x21
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_497
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_497
L_tso_ok_497:
    add x7, x28, x16
    ldapr w22, [x7]
L_tso_done_497:
    // 0x7ee7f: MOV [R14+RAX+0x8], EDX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #8
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_498
    dmb ish
    str w22, [x28, x16]
    b L_tso_done_498
L_tso_ok_498:
    add x7, x28, x16
    stlr w22, [x7]
L_tso_done_498:
    // 0x7ee84: MOV EDX, [RCX+0x4]
    mov x16, x21
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_499
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_499
L_tso_ok_499:
    add x7, x28, x16
    ldapr w22, [x7]
L_tso_done_499:
    // 0x7ee87: MOV [R14+RAX+0xc], EDX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #12
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_500
    dmb ish
    str w22, [x28, x16]
    b L_tso_done_500
L_tso_ok_500:
    add x7, x28, x16
    stlr w22, [x7]
L_tso_done_500:
    // 0x7ee8c: MOV EDX, [RCX+0x8]
    mov x16, x21
    add x16, x16, #8
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_501
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_501
L_tso_ok_501:
    add x7, x28, x16
    ldapr w22, [x7]
L_tso_done_501:
    // 0x7ee8f: MOV [R14+RAX+0x10], EDX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #16
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_502
    dmb ish
    str w22, [x28, x16]
    b L_tso_done_502
L_tso_ok_502:
    add x7, x28, x16
    stlr w22, [x7]
L_tso_done_502:
    // 0x7ee94: MOV EDX, [RCX+0xc]
    mov x16, x21
    add x16, x16, #12
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_503
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_503
L_tso_ok_503:
    add x7, x28, x16
    ldapr w22, [x7]
L_tso_done_503:
    // 0x7ee97: MOV [R14+RAX+0x14], EDX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #20
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_504
    dmb ish
    str w22, [x28, x16]
    b L_tso_done_504
L_tso_ok_504:
    add x7, x28, x16
    stlr w22, [x7]
L_tso_done_504:
    // 0x7ee9c: MOV EDX, [RCX+0x10]
    mov x16, x21
    add x16, x16, #16
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_505
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_505
L_tso_ok_505:
    add x7, x28, x16
    ldapr w22, [x7]
L_tso_done_505:
    // 0x7ee9f: MOV [R14+RAX+0x18], EDX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #24
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_506
    dmb ish
    str w22, [x28, x16]
    b L_tso_done_506
L_tso_ok_506:
    add x7, x28, x16
    stlr w22, [x7]
L_tso_done_506:
    // 0x7eea4: MOV EDX, [RCX+0x14]
    mov x16, x21
    add x16, x16, #20
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_507
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_507
L_tso_ok_507:
    add x7, x28, x16
    ldapr w22, [x7]
L_tso_done_507:
    // 0x7eea7: MOV ECX, [RBP-0x40]
    mov x16, x25
    sub x16, x16, #64
    ldr w21, [x28, x16]
    // 0x7eeaa: MOV [R14+RAX+0x1c], EDX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #28
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_508
    dmb ish
    str w22, [x28, x16]
    b L_tso_done_508
L_tso_ok_508:
    add x7, x28, x16
    stlr w22, [x7]
L_tso_done_508:
    // 0x7eeaf: MOV [R14+RAX+0x28], 0x0
    mov w17, #0x0
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #40
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_509
    dmb ish
    str w17, [x28, x16]
    b L_tso_done_509
L_tso_ok_509:
    add x7, x28, x16
    stlr w17, [x7]
L_tso_done_509:
    // 0x7eeb8: MOV [R14+RAX+0x2c], ECX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #44
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_510
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_510
L_tso_ok_510:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_510:

L_fn_0x7b330_loc_0x7eebd:
    // 0x7eebd: MOV RCX, [RBP+0xfffffe50]
    mov x16, x25
    sub x16, x16, #432
    ldr x21, [x28, x16]
    // 0x7eec4: MOV [RBP+0xfffffe30], R15
    mov x16, x25
    sub x16, x16, #464
    str x15, [x28, x16]
    // 0x7eecb: MOV EAX, ECX
    mov w19, w21
    // 0x7eecd: SUB EAX, [RBP+0xfffffd58]
    mov x16, x25
    sub x16, x16, #680
    ldr w16, [x28, x16]
    subs w19, w19, w16
    // 0x7eed3: CMP EAX, [RBP+0xfffffd5c]
    mov x16, x25
    sub x16, x16, #676
    ldr w16, [x28, x16]
    cmp w19, w16
    // 0x7eed9: JAE .+953
    b.cs L_fn_0x7b330_loc_0x7f298

L_fn_0x7b330_loc_0x7eedf:
    // 0x7eedf: CMP [RBP+0xfffffee8], ECX
    mov x16, x25
    sub x16, x16, #280
    ldr w17, [x28, x16]
    cmp w17, w21
    // 0x7eee5: JGE .+941
    b.ge L_fn_0x7b330_loc_0x7f298

L_fn_0x7b330_loc_0x7eeeb:
    // 0x7eeeb: MOV R12, [RBP+0xfffff998]
    mov x16, x25
    sub x16, x16, #1640
    ldr x12, [x28, x16]
    // 0x7eef2: MOV R15L, [RBP+0xfffffd60]
    mov x16, x25
    sub x16, x16, #672
    ldr w15, [x28, x16]
    // 0x7eef9: MOV R11, [RBP+0xfffff9a0]
    mov x16, x25
    sub x16, x16, #1632
    ldr x11, [x28, x16]
    // 0x7ef00: MOVSXD RAX, ECX
    sxtw x19, w21
    // 0x7ef03: MOV [RBP+0xfffffef8], RAX
    mov x16, x25
    sub x16, x16, #264
    str x19, [x28, x16]
    // 0x7ef0a: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7ef10:
    // 0x7ef10: MOV EDX, R11L
    mov w22, w11
    // 0x7ef13: ADD EDX, -0x9
    movz w16, #0xfff7
    movk w16, #0xffff, lsl #16
    adds w22, w22, w16
    // 0x7ef16: JS .+72
    cfinv
    b.mi L_fn_0x7b330_loc_0x7ef60

L_fn_0x7b330_loc_0x7ef18:
    // 0x7ef18: MOV RCX, [RBP-0x48]
    mov x16, x25
    sub x16, x16, #72
    ldr x21, [x28, x16]
    // 0x7ef1c: MOV RSI, [RBP+0xfffffe00]
    mov x16, x25
    sub x16, x16, #512
    ldr x23, [x28, x16]
    // 0x7ef23: MOV EAX, [RCX+0x6004]
    mov x16, x21
    movz x7, #0x6004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_511
    ldr w19, [x28, x16]
    dmb ishld
    b L_tso_done_511
L_tso_ok_511:
    add x6, x28, x16
    ldapr w19, [x6]
L_tso_done_511:
    // 0x7ef29: AND EAX, [RBP+0xffffff4c]
    mov x16, x25
    sub x16, x16, #180
    ldr w16, [x28, x16]
    ands w19, w19, w16
    // 0x7ef2f: SHL RAX, 0xa
    lsl x0, x19, #10
    ubfx x2, x19, #54, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x19, x0
    // 0x7ef33: ADD RAX, RCX
    adds x19, x19, x21
    // 0x7ef36: CMP EDX, 0xfe
    cmp w22, #254
    // 0x7ef3c: MOV EAX, [RAX+4*RSI+0x4004]
    mov x16, x19
    add x16, x16, x23, lsl #2
    movz x7, #0x4004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_512
    ldr w19, [x28, x16]
    dmb ishld
    b L_tso_done_512
L_tso_ok_512:
    add x6, x28, x16
    ldapr w19, [x6]
L_tso_done_512:
    // 0x7ef43: JG .+91
    b.gt L_fn_0x7b330_loc_0x7efa0

L_fn_0x7b330_loc_0x7ef45:
    // 0x7ef45: MOVSXD RDX, EDX
    sxtw x22, w22
    // 0x7ef48: MOV R10L, [RCX+4*RDX+0x680c]
    mov x16, x21
    add x16, x16, x22, lsl #2
    movz x7, #0x680c
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_513
    ldr w10, [x28, x16]
    dmb ishld
    b L_tso_done_513
L_tso_ok_513:
    add x6, x28, x16
    ldapr w10, [x6]
L_tso_done_513:
    // 0x7ef50: JMP .+113
    b L_fn_0x7b330_loc_0x7efc3

L_fn_0x7b330_loc_0x7ef60:
    // 0x7ef60: MOV RCX, [RBP-0x48]
    mov x16, x25
    sub x16, x16, #72
    ldr x21, [x28, x16]
    // 0x7ef64: MOV RAX, [RBP+0xfffffdb8]
    mov x16, x25
    sub x16, x16, #584
    ldr x19, [x28, x16]
    // 0x7ef6b: MOV EDX, [RCX+0x6004]
    mov x16, x21
    movz x7, #0x6004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_514
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_514
L_tso_ok_514:
    add x6, x28, x16
    ldapr w22, [x6]
L_tso_done_514:
    // 0x7ef71: LEA EAX, [RAX+R11]
    mov x16, x19
    add x16, x16, x11
    mov w19, w16
    // 0x7ef75: CDQE
    sxtw x19, w19
    // 0x7ef77: AND EDX, [RBP+0xffffff4c]
    mov x16, x25
    sub x16, x16, #180
    ldr w16, [x28, x16]
    ands w22, w22, w16
    // 0x7ef7d: SHL RDX, 0xa
    lsl x0, x22, #10
    ubfx x2, x22, #54, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x22, x0
    // 0x7ef81: ADD RDX, RCX
    adds x22, x22, x21
    // 0x7ef84: MOV R10L, [RDX+4*RAX+0x4004]
    mov x16, x22
    add x16, x16, x19, lsl #2
    movz x7, #0x4004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_515
    ldr w10, [x28, x16]
    dmb ishld
    b L_tso_done_515
L_tso_ok_515:
    add x6, x28, x16
    ldapr w10, [x6]
L_tso_done_515:
    // 0x7ef8c: MOV RDX, [RBP-0x38]
    mov x16, x25
    sub x16, x16, #56
    ldr x22, [x28, x16]
    // 0x7ef90: JMP .+56
    cfinv
    b L_fn_0x7b330_loc_0x7efca

L_fn_0x7b330_loc_0x7efa0:
    // 0x7efa0: LEA EDX, [R11+0xfffffef8]
    mov x16, x11
    sub x16, x16, #264
    mov w22, w16
    // 0x7efa7: MOV R10L, 0x8a0
    mov w10, #0x8a0
    // 0x7efad: SHR EDX, 0x6
    mov w4, w22
    lsr x0, x4, #6
    ubfx x2, x4, #5, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w22, w0
    // 0x7efb0: INC EDX
    cset w2, cs
    adds w22, w22, #1
    rmif x2, #63, #2
    // 0x7efb2: LZCNT EDI, EDX
    mov w0, w22
    clz w1, w0
    cmp w0, #0
    ccmp w1, #0, #0, ne
    mov w24, w1
    // 0x7efb6: SHL EDI, 0x6
    mov w4, w24
    lsl x0, x4, #6
    ubfx x2, x0, #32, #1
    eor x3, x0, x0, lsr #1
    ubfx x3, x3, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w24, w0
    // 0x7efb9: SUB R10L, EDI
    subs w10, w10, w24
    // 0x7efbc: ADD R10L, [RCX+0x6c08]
    mov x16, x21
    movz x7, #0x6c08
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_516
    ldr w16, [x28, x16]
    dmb ishld
    b L_tso_done_516
L_tso_ok_516:
    add x6, x28, x16
    ldapr w16, [x6]
L_tso_done_516:
    adds w10, w10, w16
    cfinv

L_fn_0x7b330_loc_0x7efc3:
    // 0x7efc3: MOV RDX, [RBP-0x38]
    mov x16, x25
    sub x16, x16, #56
    ldr x22, [x28, x16]
    // 0x7efc7: ADD R10L, EAX
    adds w10, w10, w19
    cfinv

L_fn_0x7b330_loc_0x7efca:
    // 0x7efca: MOV RAX, [RBP+0xffffff50]
    mov x16, x25
    sub x16, x16, #176
    ldr x19, [x28, x16]
    // 0x7efd1: ADD R10L, [RBP+0xfffffe48]
    mov x16, x25
    sub x16, x16, #440
    ldr w16, [x28, x16]
    adds w10, w10, w16
    // 0x7efd8: CMP [RBP-0x74], 0x7
    mov x16, x25
    sub x16, x16, #116
    ldr w17, [x28, x16]
    cmp w17, #7
    // 0x7efdc: LEA EAX, [RAX+R11]
    mov x16, x19
    add x16, x16, x11
    mov w19, w16
    // 0x7efe0: JLE .+554
    b.le L_fn_0x7b330_loc_0x7f210

L_fn_0x7b330_loc_0x7efe6:
    // 0x7efe6: IMUL EAX, [RBP-0x58]
    mov x16, x25
    sub x16, x16, #88
    ldr w1, [x28, x16]
    smull x0, w19, w1
    cmp x0, w0, sxtw
    cset w2, ne
    mov w19, w0
    orr w2, w2, w2, lsl #1
    rmif x2, #0, #3
    // 0x7efea: CDQE
    sxtw x19, w19
    // 0x7efec: LEA RAX, [RAX+2*RAX]
    mov x16, x19
    add x16, x16, x19, lsl #1
    mov x19, x16
    // 0x7eff0: SHL RAX, 0x4
    lsl x0, x19, #4
    ubfx x2, x19, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x19, x0
    // 0x7eff4: CMP R10L, [R14+RAX]
    mov x16, x14
    add x16, x16, x19
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_517
    ldr w16, [x28, x16]
    dmb ishld
    b L_tso_done_517
L_tso_ok_517:
    add x7, x28, x16
    ldapr w16, [x7]
L_tso_done_517:
    cmp w10, w16
    // 0x7eff8: JGE .+97
    b.ge L_fn_0x7b330_loc_0x7f05b

L_fn_0x7b330_loc_0x7effa:
    // 0x7effa: MOV RCX, [RBP-0x70]
    mov x16, x25
    sub x16, x16, #112
    ldr x21, [x28, x16]
    // 0x7effe: LEA RDI, [R14+RAX]
    mov x16, x14
    add x16, x16, x19
    mov x24, x16
    // 0x7f002: MOV [RDI], R10L
    mov x16, x24
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_518
    dmb ish
    str w10, [x28, x16]
    b L_tso_done_518
L_tso_ok_518:
    add x7, x28, x16
    stlr w10, [x7]
L_tso_done_518:
    // 0x7f005: MOV [R14+RAX+0x20], R11L
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #32
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_519
    dmb ish
    str w11, [x28, x16]
    b L_tso_done_519
L_tso_ok_519:
    add x7, x28, x16
    stlr w11, [x7]
L_tso_done_519:
    // 0x7f00a: MOV [R14+RAX+0x24], ECX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #36
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_520
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_520
L_tso_ok_520:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_520:
    // 0x7f00f: MOV RCX, [RBP+0xffffff78]
    mov x16, x25
    sub x16, x16, #136
    ldr x21, [x28, x16]
    // 0x7f016: MOV [R14+RAX+0x4], R13L
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_521
    dmb ish
    str w13, [x28, x16]
    b L_tso_done_521
L_tso_ok_521:
    add x7, x28, x16
    stlr w13, [x7]
L_tso_done_521:
    // 0x7f01b: MOV EDI, [RCX]
    mov x16, x21
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_522
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_522
L_tso_ok_522:
    add x7, x28, x16
    ldapr w24, [x7]
L_tso_done_522:
    // 0x7f01d: MOV [R14+RAX+0x8], EDI
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #8
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_523
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_523
L_tso_ok_523:
    add x7, x28, x16
    stlr w24, [x7]
L_tso_done_523:
    // 0x7f022: MOV EDI, [RCX+0x4]
    mov x16, x21
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_524
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_524
L_tso_ok_524:
    add x7, x28, x16
    ldapr w24, [x7]
L_tso_done_524:
    // 0x7f025: MOV [R14+RAX+0xc], EDI
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #12
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_525
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_525
L_tso_ok_525:
    add x7, x28, x16
    stlr w24, [x7]
L_tso_done_525:
    // 0x7f02a: MOV EDI, [RCX+0x8]
    mov x16, x21
    add x16, x16, #8
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_526
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_526
L_tso_ok_526:
    add x7, x28, x16
    ldapr w24, [x7]
L_tso_done_526:
    // 0x7f02d: MOV [R14+RAX+0x10], EDI
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #16
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_527
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_527
L_tso_ok_527:
    add x7, x28, x16
    stlr w24, [x7]
L_tso_done_527:
    // 0x7f032: MOV EDI, [RCX+0xc]
    mov x16, x21
    add x16, x16, #12
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_528
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_528
L_tso_ok_528:
    add x7, x28, x16
    ldapr w24, [x7]
L_tso_done_528:
    // 0x7f035: MOV [R14+RAX+0x14], EDI
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #20
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_529
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_529
L_tso_ok_529:
    add x7, x28, x16
    stlr w24, [x7]
L_tso_done_529:
    // 0x7f03a: MOV EDI, [RCX+0x10]
    mov x16, x21
    add x16, x16, #16
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_530
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_530
L_tso_ok_530:
    add x7, x28, x16
    ldapr w24, [x7]
L_tso_done_530:
    // 0x7f03d: MOV [R14+RAX+0x18], EDI
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #24
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_531
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_531
L_tso_ok_531:
    add x7, x28, x16
    stlr w24, [x7]
L_tso_done_531:
    // 0x7f042: MOV EDI, [RCX+0x14]
    mov x16, x21
    add x16, x16, #20
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_532
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_532
L_tso_ok_532:
    add x7, x28, x16
    ldapr w24, [x7]
L_tso_done_532:
    // 0x7f045: MOV ECX, [RBP-0x40]
    mov x16, x25
    sub x16, x16, #64
    ldr w21, [x28, x16]
    // 0x7f048: MOV [R14+RAX+0x1c], EDI
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #28
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_533
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_533
L_tso_ok_533:
    add x7, x28, x16
    stlr w24, [x7]
L_tso_done_533:
    // 0x7f04d: MOV [R14+RAX+0x28], 0x0
    mov w17, #0x0
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #40
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_534
    dmb ish
    str w17, [x28, x16]
    b L_tso_done_534
L_tso_ok_534:
    add x7, x28, x16
    stlr w17, [x7]
L_tso_done_534:
    // 0x7f056: MOV [R14+RAX+0x2c], ECX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #44
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_535
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_535
L_tso_ok_535:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_535:

L_fn_0x7b330_loc_0x7f05b:
    // 0x7f05b: MOV EDI, R15L
    mov w24, w15
    // 0x7f05e: MOV EAX, 0x1
    mov w19, #0x1
    // 0x7f063: DATA16 DATA16 DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7f070:
    // 0x7f070: MOV RCX, [RBP-0x48]
    mov x16, x25
    sub x16, x16, #72
    ldr x21, [x28, x16]
    // 0x7f074: LEA R8, [R12+RAX]
    mov x16, x12
    add x16, x16, x19
    mov x8, x16
    // 0x7f078: MOV EBX, [RCX]
    mov x16, x21
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_536
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_536
L_tso_ok_536:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_536:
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
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_537
    ldrsw x23, [x28, x16]
    dmb ishld
    b L_tso_done_537
L_tso_ok_537:
    add x7, x28, x16
    ldapr w23, [x7]
    sxtw x23, w23
L_tso_done_537:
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
    // 0x7f09a: MOV RSI, [RBP+0xffffff70]
    mov x16, x25
    sub x16, x16, #144
    ldr x23, [x28, x16]
    // 0x7f0a1: MOVZX R14L, [RSI+R9]
    mov x16, x23
    add x16, x16, x9
    add x7, x28, x16
    ldaprb w14, [x7]
    // 0x7f0a6: SUB R9, [RBP-0x68]
    mov x16, x25
    sub x16, x16, #104
    ldr x16, [x28, x16]
    subs x9, x9, x16
    // 0x7f0aa: SUB R14B, [RSI+R9]
    and w17, w14, #0xff
    mov x16, x23
    add x16, x16, x9
    add x7, x28, x16
    ldaprb w16, [x7]
    lsl w17, w17, #24
    subs w17, w17, w16, lsl #24
    lsr w17, w17, #24
    bfi x14, x17, #0, #8
    // 0x7f0ae: XOR R9L, R9L
    eor w9, w9, w9
    tst w9, w9
    // 0x7f0b1: JMP .+133
    cfinv
    b L_fn_0x7b330_loc_0x7f13b

L_fn_0x7b330_loc_0x7f0b6:
    // 0x7f0b6: XOR EBX, EBX
    eor w20, w20, w20
    tst w20, w20
    // 0x7f0b8: JMP .+150
    cfinv
    b L_fn_0x7b330_loc_0x7f153

L_fn_0x7b330_loc_0x7f0bd:
    // 0x7f0bd: MOV RSI, [RBP+0xffffff70]
    mov x16, x25
    sub x16, x16, #144
    ldr x23, [x28, x16]
    // 0x7f0c4: MOVZX R14L, [RSI+R9]
    mov x16, x23
    add x16, x16, x9
    add x7, x28, x16
    ldaprb w14, [x7]
    // 0x7f0c9: XOR R9L, R9L
    eor w9, w9, w9
    tst w9, w9
    // 0x7f0cc: JMP .+109
    cfinv
    b L_fn_0x7b330_loc_0x7f13b

L_fn_0x7b330_loc_0x7f0ce:
    // 0x7f0ce: MOV RSI, [RBP+0xffffff70]
    mov x16, x25
    sub x16, x16, #144
    ldr x23, [x28, x16]
    // 0x7f0d5: MOVZX R14L, [RSI+R9]
    mov x16, x23
    add x16, x16, x9
    add x7, x28, x16
    ldaprb w14, [x7]
    // 0x7f0da: SUB R9, [RBP-0x68]
    mov x16, x25
    sub x16, x16, #104
    ldr x16, [x28, x16]
    subs x9, x9, x16
    // 0x7f0de: SUB R14B, [RSI+R9]
    and w17, w14, #0xff
    mov x16, x23
    add x16, x16, x9
    add x7, x28, x16
    ldaprb w16, [x7]
    lsl w17, w17, #24
    subs w17, w17, w16, lsl #24
    lsr w17, w17, #24
    bfi x14, x17, #0, #8
    // 0x7f0e2: XOR R9L, R9L
    eor w9, w9, w9
    tst w9, w9
    // 0x7f0e5: CMP RAX, 0x1
    cmp x19, #1
    // 0x7f0e9: SETNE R9B
    cset w16, ne
    bfi x9, x16, #0, #8
    // 0x7f0ed: JMP .+76
    b L_fn_0x7b330_loc_0x7f13b

L_fn_0x7b330_loc_0x7f0ef:
    // 0x7f0ef: MOV RBX, [RBP+0xffffff70]
    mov x16, x25
    sub x16, x16, #144
    ldr x20, [x28, x16]
    // 0x7f0f6: MOV RSI, R9
    mov x23, x9
    // 0x7f0f9: SUB RSI, [RBP-0x68]
    mov x16, x25
    sub x16, x16, #104
    ldr x16, [x28, x16]
    subs x23, x23, x16
    // 0x7f0fd: MOVZX R14L, [RBX+R9]
    mov x16, x20
    add x16, x16, x9
    add x7, x28, x16
    ldaprb w14, [x7]
    // 0x7f102: AND R9L, 0x3
    mov w16, #0x3
    ands w9, w9, w16
    // 0x7f106: JMP .+47
    cfinv
    b L_fn_0x7b330_loc_0x7f137

L_fn_0x7b330_loc_0x7f108:
    // 0x7f108: MOV RSI, [RBP+0xffffff70]
    mov x16, x25
    sub x16, x16, #144
    ldr x23, [x28, x16]
    // 0x7f10f: MOVZX R14L, [RSI+R9]
    mov x16, x23
    add x16, x16, x9
    add x7, x28, x16
    ldaprb w14, [x7]
    // 0x7f114: MOVZX R9L, [RSI+R9-0x1]
    mov x16, x23
    add x16, x16, x9
    sub x16, x16, #1
    add x7, x28, x16
    ldaprb w9, [x7]
    // 0x7f11a: SHR R9, 0x4
    lsr x0, x9, #4
    ubfx x2, x9, #3, #1
    ubfx x3, x9, #63, #1
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x9, x0
    // 0x7f11e: JMP .+27
    cfinv
    b L_fn_0x7b330_loc_0x7f13b

L_fn_0x7b330_loc_0x7f120:
    // 0x7f120: MOV RBX, [RBP+0xffffff70]
    mov x16, x25
    sub x16, x16, #144
    ldr x20, [x28, x16]
    // 0x7f127: MOV RSI, R9
    mov x23, x9
    // 0x7f12a: SUB RSI, [RBP-0x68]
    mov x16, x25
    sub x16, x16, #104
    ldr x16, [x28, x16]
    subs x23, x23, x16
    // 0x7f12e: MOVZX R14L, [RBX+R9]
    mov x16, x20
    add x16, x16, x9
    add x7, x28, x16
    ldaprb w14, [x7]
    // 0x7f133: AND R9L, 0xf
    mov w16, #0xf
    ands w9, w9, w16
    cfinv

L_fn_0x7b330_loc_0x7f137:
    // 0x7f137: SUB R14B, [RBX+RSI]
    and w17, w14, #0xff
    mov x16, x20
    add x16, x16, x23
    add x7, x28, x16
    ldaprb w16, [x7]
    lsl w17, w17, #24
    subs w17, w17, w16, lsl #24
    lsr w17, w17, #24
    bfi x14, x17, #0, #8

L_fn_0x7b330_loc_0x7f13b:
    // 0x7f13b: SHL R9, 0xa
    lsl x0, x9, #10
    ubfx x2, x9, #54, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x9, x0
    // 0x7f13f: ADD R9, [RBP-0x48]
    mov x16, x25
    sub x16, x16, #72
    ldr x16, [x28, x16]
    adds x9, x9, x16
    // 0x7f143: MOVZX ESI, R14B
    uxtb w23, w14
    // 0x7f147: MOV R14, [RBP+0xffffff58]
    mov x16, x25
    sub x16, x16, #168
    ldr x14, [x28, x16]
    // 0x7f14e: MOV EBX, [R9+4*RSI+0x4]
    mov x16, x9
    add x16, x16, x23, lsl #2
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_538
    ldr w20, [x28, x16]
    dmb ishld
    b L_tso_done_538
L_tso_ok_538:
    add x7, x28, x16
    ldapr w20, [x7]
L_tso_done_538:
    cfinv

L_fn_0x7b330_loc_0x7f153:
    // 0x7f153: MOVSXD RSI, EDI
    sxtw x23, w24
    // 0x7f156: ADD R10L, EBX
    adds w10, w10, w20
    // 0x7f159: LEA RBX, [RSI+2*RSI]
    mov x16, x23
    add x16, x16, x23, lsl #1
    mov x20, x16
    // 0x7f15d: SHL RBX, 0x4
    lsl x0, x20, #4
    ubfx x2, x20, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x20, x0
    // 0x7f161: CMP R10L, [R14+RBX]
    mov x16, x14
    add x16, x16, x20
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_539
    ldr w16, [x28, x16]
    dmb ishld
    b L_tso_done_539
L_tso_ok_539:
    add x7, x28, x16
    ldapr w16, [x7]
L_tso_done_539:
    cmp w10, w16
    // 0x7f165: JGE .+130
    b.ge L_fn_0x7b330_loc_0x7f1ed

L_fn_0x7b330_loc_0x7f16b:
    // 0x7f16b: MOV RCX, [RBP-0x70]
    mov x16, x25
    sub x16, x16, #112
    ldr x21, [x28, x16]
    // 0x7f16f: LEA RSI, [R14+RBX]
    mov x16, x14
    add x16, x16, x20
    mov x23, x16
    // 0x7f173: CMP [RBP+0xfffffe90], RAX
    mov x16, x25
    sub x16, x16, #368
    ldr x17, [x28, x16]
    cmp x17, x19
    // 0x7f17a: MOV [RSI], R10L
    mov x16, x23
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_540
    dmb ish
    str w10, [x28, x16]
    b L_tso_done_540
L_tso_ok_540:
    add x7, x28, x16
    stlr w10, [x7]
L_tso_done_540:
    // 0x7f17d: MOV [R14+RBX+0x20], R11L
    mov x16, x14
    add x16, x16, x20
    add x16, x16, #32
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_541
    dmb ish
    str w11, [x28, x16]
    b L_tso_done_541
L_tso_ok_541:
    add x7, x28, x16
    stlr w11, [x7]
L_tso_done_541:
    // 0x7f182: MOV [R14+RBX+0x24], ECX
    mov x16, x14
    add x16, x16, x20
    add x16, x16, #36
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_542
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_542
L_tso_ok_542:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_542:
    // 0x7f187: MOV RCX, [RBP+0xffffff78]
    mov x16, x25
    sub x16, x16, #136
    ldr x21, [x28, x16]
    // 0x7f18e: MOV [R14+RBX+0x4], R13L
    mov x16, x14
    add x16, x16, x20
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_543
    dmb ish
    str w13, [x28, x16]
    b L_tso_done_543
L_tso_ok_543:
    add x7, x28, x16
    stlr w13, [x7]
L_tso_done_543:
    // 0x7f193: MOV ESI, [RCX]
    mov x16, x21
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_544
    ldr w23, [x28, x16]
    dmb ishld
    b L_tso_done_544
L_tso_ok_544:
    add x7, x28, x16
    ldapr w23, [x7]
L_tso_done_544:
    // 0x7f195: MOV [R14+RBX+0x8], ESI
    mov x16, x14
    add x16, x16, x20
    add x16, x16, #8
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_545
    dmb ish
    str w23, [x28, x16]
    b L_tso_done_545
L_tso_ok_545:
    add x7, x28, x16
    stlr w23, [x7]
L_tso_done_545:
    // 0x7f19a: MOV ESI, [RCX+0x4]
    mov x16, x21
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_546
    ldr w23, [x28, x16]
    dmb ishld
    b L_tso_done_546
L_tso_ok_546:
    add x7, x28, x16
    ldapr w23, [x7]
L_tso_done_546:
    // 0x7f19d: MOV [R14+RBX+0xc], ESI
    mov x16, x14
    add x16, x16, x20
    add x16, x16, #12
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_547
    dmb ish
    str w23, [x28, x16]
    b L_tso_done_547
L_tso_ok_547:
    add x7, x28, x16
    stlr w23, [x7]
L_tso_done_547:
    // 0x7f1a2: MOV ESI, [RCX+0x8]
    mov x16, x21
    add x16, x16, #8
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_548
    ldr w23, [x28, x16]
    dmb ishld
    b L_tso_done_548
L_tso_ok_548:
    add x7, x28, x16
    ldapr w23, [x7]
L_tso_done_548:
    // 0x7f1a5: MOV [R14+RBX+0x10], ESI
    mov x16, x14
    add x16, x16, x20
    add x16, x16, #16
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_549
    dmb ish
    str w23, [x28, x16]
    b L_tso_done_549
L_tso_ok_549:
    add x7, x28, x16
    stlr w23, [x7]
L_tso_done_549:
    // 0x7f1aa: MOV ESI, [RCX+0xc]
    mov x16, x21
    add x16, x16, #12
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_550
    ldr w23, [x28, x16]
    dmb ishld
    b L_tso_done_550
L_tso_ok_550:
    add x7, x28, x16
    ldapr w23, [x7]
L_tso_done_550:
    // 0x7f1ad: MOV [R14+RBX+0x14], ESI
    mov x16, x14
    add x16, x16, x20
    add x16, x16, #20
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_551
    dmb ish
    str w23, [x28, x16]
    b L_tso_done_551
L_tso_ok_551:
    add x7, x28, x16
    stlr w23, [x7]
L_tso_done_551:
    // 0x7f1b2: MOV ESI, [RCX+0x10]
    mov x16, x21
    add x16, x16, #16
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_552
    ldr w23, [x28, x16]
    dmb ishld
    b L_tso_done_552
L_tso_ok_552:
    add x7, x28, x16
    ldapr w23, [x7]
L_tso_done_552:
    // 0x7f1b5: MOV [R14+RBX+0x18], ESI
    mov x16, x14
    add x16, x16, x20
    add x16, x16, #24
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_553
    dmb ish
    str w23, [x28, x16]
    b L_tso_done_553
L_tso_ok_553:
    add x7, x28, x16
    stlr w23, [x7]
L_tso_done_553:
    // 0x7f1ba: MOV ESI, [RCX+0x14]
    mov x16, x21
    add x16, x16, #20
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_554
    ldr w23, [x28, x16]
    dmb ishld
    b L_tso_done_554
L_tso_ok_554:
    add x7, x28, x16
    ldapr w23, [x7]
L_tso_done_554:
    // 0x7f1bd: MOV ECX, [RBP-0x40]
    mov x16, x25
    sub x16, x16, #64
    ldr w21, [x28, x16]
    // 0x7f1c0: MOV [R14+RBX+0x1c], ESI
    mov x16, x14
    add x16, x16, x20
    add x16, x16, #28
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_555
    dmb ish
    str w23, [x28, x16]
    b L_tso_done_555
L_tso_ok_555:
    add x7, x28, x16
    stlr w23, [x7]
L_tso_done_555:
    // 0x7f1c5: MOV [R14+RBX+0x28], 0x0
    mov w17, #0x0
    mov x16, x14
    add x16, x16, x20
    add x16, x16, #40
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_556
    dmb ish
    str w17, [x28, x16]
    b L_tso_done_556
L_tso_ok_556:
    add x7, x28, x16
    stlr w17, [x7]
L_tso_done_556:
    // 0x7f1ce: MOV [R14+RBX+0x2c], ECX
    mov x16, x14
    add x16, x16, x20
    add x16, x16, #44
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_557
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_557
L_tso_ok_557:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_557:
    // 0x7f1d3: JNE .+24
    b.ne L_fn_0x7b330_loc_0x7f1ed

L_fn_0x7b330_loc_0x7f1d5:
    // 0x7f1d5: MOV RBX, [RBP+0xfffffef0]
    mov x16, x25
    sub x16, x16, #272
    ldr x20, [x28, x16]
    // 0x7f1dc: MOV RDX, [RBP+0xfffffe90]
    mov x16, x25
    sub x16, x16, #368
    ldr x22, [x28, x16]
    // 0x7f1e3: MOVSXD RSI, R8L
    sxtw x23, w8
    // 0x7f1e6: MOV [RBX+4*RSI], EDX
    mov x16, x20
    add x16, x16, x23, lsl #2
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_558
    dmb ish
    str w22, [x28, x16]
    b L_tso_done_558
L_tso_ok_558:
    add x7, x28, x16
    stlr w22, [x7]
L_tso_done_558:
    // 0x7f1e9: MOV RDX, [RBP-0x38]
    mov x16, x25
    sub x16, x16, #56
    ldr x22, [x28, x16]

L_fn_0x7b330_loc_0x7f1ed:
    // 0x7f1ed: ADD EDI, [RBP+0xfffffe68]
    mov x16, x25
    sub x16, x16, #408
    ldr w16, [x28, x16]
    adds w24, w24, w16
    // 0x7f1f3: INC RAX
    cset w2, cs
    adds x19, x19, #1
    rmif x2, #63, #2
    // 0x7f1f6: CMP RAX, RDX
    cmp x19, x22
    // 0x7f1f9: JB .-399
    b.cc L_fn_0x7b330_loc_0x7f070

L_fn_0x7b330_loc_0x7f1ff:
    // 0x7f1ff: JMP .+125
    b L_fn_0x7b330_loc_0x7f281

L_fn_0x7b330_loc_0x7f210:
    // 0x7f210: CDQE
    sxtw x19, w19
    // 0x7f212: LEA RAX, [RAX+2*RAX]
    mov x16, x19
    add x16, x16, x19, lsl #1
    mov x19, x16
    // 0x7f216: SHL RAX, 0x4
    lsl x0, x19, #4
    ubfx x2, x19, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x19, x0
    // 0x7f21a: CMP R10L, [R14+RAX]
    mov x16, x14
    add x16, x16, x19
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_559
    ldr w16, [x28, x16]
    dmb ishld
    b L_tso_done_559
L_tso_ok_559:
    add x7, x28, x16
    ldapr w16, [x7]
L_tso_done_559:
    cmp w10, w16
    // 0x7f21e: JGE .+97
    b.ge L_fn_0x7b330_loc_0x7f281

L_fn_0x7b330_loc_0x7f220:
    // 0x7f220: MOV RCX, [RBP-0x70]
    mov x16, x25
    sub x16, x16, #112
    ldr x21, [x28, x16]
    // 0x7f224: LEA RDI, [R14+RAX]
    mov x16, x14
    add x16, x16, x19
    mov x24, x16
    // 0x7f228: MOV [RDI], R10L
    mov x16, x24
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_560
    dmb ish
    str w10, [x28, x16]
    b L_tso_done_560
L_tso_ok_560:
    add x7, x28, x16
    stlr w10, [x7]
L_tso_done_560:
    // 0x7f22b: MOV [R14+RAX+0x20], R11L
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #32
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_561
    dmb ish
    str w11, [x28, x16]
    b L_tso_done_561
L_tso_ok_561:
    add x7, x28, x16
    stlr w11, [x7]
L_tso_done_561:
    // 0x7f230: MOV [R14+RAX+0x24], ECX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #36
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_562
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_562
L_tso_ok_562:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_562:
    // 0x7f235: MOV RCX, [RBP+0xffffff78]
    mov x16, x25
    sub x16, x16, #136
    ldr x21, [x28, x16]
    // 0x7f23c: MOV [R14+RAX+0x4], R13L
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_563
    dmb ish
    str w13, [x28, x16]
    b L_tso_done_563
L_tso_ok_563:
    add x7, x28, x16
    stlr w13, [x7]
L_tso_done_563:
    // 0x7f241: MOV EDX, [RCX]
    mov x16, x21
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_564
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_564
L_tso_ok_564:
    add x7, x28, x16
    ldapr w22, [x7]
L_tso_done_564:
    // 0x7f243: MOV [R14+RAX+0x8], EDX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #8
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_565
    dmb ish
    str w22, [x28, x16]
    b L_tso_done_565
L_tso_ok_565:
    add x7, x28, x16
    stlr w22, [x7]
L_tso_done_565:
    // 0x7f248: MOV EDX, [RCX+0x4]
    mov x16, x21
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_566
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_566
L_tso_ok_566:
    add x7, x28, x16
    ldapr w22, [x7]
L_tso_done_566:
    // 0x7f24b: MOV [R14+RAX+0xc], EDX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #12
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_567
    dmb ish
    str w22, [x28, x16]
    b L_tso_done_567
L_tso_ok_567:
    add x7, x28, x16
    stlr w22, [x7]
L_tso_done_567:
    // 0x7f250: MOV EDX, [RCX+0x8]
    mov x16, x21
    add x16, x16, #8
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_568
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_568
L_tso_ok_568:
    add x7, x28, x16
    ldapr w22, [x7]
L_tso_done_568:
    // 0x7f253: MOV [R14+RAX+0x10], EDX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #16
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_569
    dmb ish
    str w22, [x28, x16]
    b L_tso_done_569
L_tso_ok_569:
    add x7, x28, x16
    stlr w22, [x7]
L_tso_done_569:
    // 0x7f258: MOV EDX, [RCX+0xc]
    mov x16, x21
    add x16, x16, #12
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_570
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_570
L_tso_ok_570:
    add x7, x28, x16
    ldapr w22, [x7]
L_tso_done_570:
    // 0x7f25b: MOV [R14+RAX+0x14], EDX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #20
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_571
    dmb ish
    str w22, [x28, x16]
    b L_tso_done_571
L_tso_ok_571:
    add x7, x28, x16
    stlr w22, [x7]
L_tso_done_571:
    // 0x7f260: MOV EDX, [RCX+0x10]
    mov x16, x21
    add x16, x16, #16
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_572
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_572
L_tso_ok_572:
    add x7, x28, x16
    ldapr w22, [x7]
L_tso_done_572:
    // 0x7f263: MOV [R14+RAX+0x18], EDX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #24
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_573
    dmb ish
    str w22, [x28, x16]
    b L_tso_done_573
L_tso_ok_573:
    add x7, x28, x16
    stlr w22, [x7]
L_tso_done_573:
    // 0x7f268: MOV EDX, [RCX+0x14]
    mov x16, x21
    add x16, x16, #20
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_574
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_574
L_tso_ok_574:
    add x7, x28, x16
    ldapr w22, [x7]
L_tso_done_574:
    // 0x7f26b: MOV ECX, [RBP-0x40]
    mov x16, x25
    sub x16, x16, #64
    ldr w21, [x28, x16]
    // 0x7f26e: MOV [R14+RAX+0x1c], EDX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #28
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_575
    dmb ish
    str w22, [x28, x16]
    b L_tso_done_575
L_tso_ok_575:
    add x7, x28, x16
    stlr w22, [x7]
L_tso_done_575:
    // 0x7f273: MOV [R14+RAX+0x28], 0x0
    mov w17, #0x0
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #40
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_576
    dmb ish
    str w17, [x28, x16]
    b L_tso_done_576
L_tso_ok_576:
    add x7, x28, x16
    stlr w17, [x7]
L_tso_done_576:
    // 0x7f27c: MOV [R14+RAX+0x2c], ECX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #44
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_577
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_577
L_tso_ok_577:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_577:

L_fn_0x7b330_loc_0x7f281:
    // 0x7f281: INC R11
    cset w2, cs
    adds x11, x11, #1
    rmif x2, #63, #2
    // 0x7f284: ADD R15L, [RBP-0x58]
    mov x16, x25
    sub x16, x16, #88
    ldr w16, [x28, x16]
    adds w15, w15, w16
    // 0x7f288: INC R12
    cset w2, cs
    adds x12, x12, #1
    rmif x2, #63, #2
    // 0x7f28b: CMP R11, [RBP+0xfffffef8]
    mov x16, x25
    sub x16, x16, #264
    ldr x16, [x28, x16]
    cmp x11, x16
    // 0x7f292: JNE .-904
    b.ne L_fn_0x7b330_loc_0x7ef10

L_fn_0x7b330_loc_0x7f298:
    // 0x7f298: MOV RAX, [RBP+0xfffffed0]
    mov x16, x25
    sub x16, x16, #304
    ldr x19, [x28, x16]
    // 0x7f29f: CMP EAX, [RBP+0xfffffdf4]
    mov x16, x25
    sub x16, x16, #524
    ldr w16, [x28, x16]
    cmp w19, w16
    // 0x7f2a5: JGE .+133
    b.ge L_fn_0x7b330_loc_0x7f330

L_fn_0x7b330_loc_0x7f2ab:
    // 0x7f2ab: MOV RCX, [RBP+0xfffffb90]
    mov x16, x25
    sub x16, x16, #1136
    ldr x21, [x28, x16]
    // 0x7f2b2: MOVSXD RSI, EAX
    sxtw x23, w19
    // 0x7f2b5: MOV R12, [RBP+0xffffff70]
    mov x16, x25
    sub x16, x16, #144
    ldr x12, [x28, x16]
    // 0x7f2bc: MOV R11, [RBP-0x48]
    mov x16, x25
    sub x16, x16, #72
    ldr x11, [x28, x16]
    // 0x7f2c0: MOV R15, [RBP+0xfffffe58]
    mov x16, x25
    sub x16, x16, #424
    ldr x15, [x28, x16]
    // 0x7f2c7: LEA RDI, [RCX+RSI]
    mov x16, x21
    add x16, x16, x23
    mov x24, x16
    // 0x7f2cb: MOV R8, RDI
    mov x8, x24
    // 0x7f2ce: SUB R8, [RBP-0x68]
    mov x16, x25
    sub x16, x16, #104
    ldr x16, [x28, x16]
    subs x8, x8, x16
    // 0x7f2d2: CMP [RBP+0xfffffeb0], RDI
    mov x16, x25
    sub x16, x16, #336
    ldr x17, [x28, x16]
    cmp x17, x24
    // 0x7f2d9: MOV RAX, RDI
    mov x19, x24
    // 0x7f2dc: JAE .+114
    b.cs L_fn_0x7b330_loc_0x7f350

L_fn_0x7b330_loc_0x7f2de:
    // 0x7f2de: SUB RAX, RDI
    subs x19, x19, x24
    // 0x7f2e1: MOVSXD RDX, EAX
    sxtw x22, w19
    // 0x7f2e4: LEA RBX, [RDI+RDX]
    mov x16, x24
    add x16, x16, x22
    mov x20, x16
    // 0x7f2e8: CMP RBX, [RBP+0xfffffed8]
    mov x16, x25
    sub x16, x16, #296
    ldr x16, [x28, x16]
    cmp x20, x16
    // 0x7f2ef: JAE .+171
    b.cs L_fn_0x7b330_loc_0x7f3a0

L_fn_0x7b330_loc_0x7f2f5:
    // 0x7f2f5: DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7f300:
    // 0x7f300: MOVZX EAX, [RBX]
    mov x16, x20
    add x7, x28, x16
    ldaprb w19, [x7]
    // 0x7f303: CMP AL, [R8+RDX]
    and w17, w19, #0xff
    mov x16, x8
    add x16, x16, x22
    add x7, x28, x16
    ldaprb w16, [x7]
    lsl w17, w17, #24
    subs w17, w17, w16, lsl #24
    // 0x7f307: JNE .+143
    b.ne L_fn_0x7b330_loc_0x7f39c

L_fn_0x7b330_loc_0x7f30d:
    // 0x7f30d: LEA EAX, [RDX+0x1]
    mov x16, x22
    add x16, x16, #1
    mov w19, w16
    // 0x7f310: MOVSXD RDX, EAX
    sxtw x22, w19
    // 0x7f313: LEA RBX, [RDI+RDX]
    mov x16, x24
    add x16, x16, x22
    mov x20, x16
    // 0x7f317: CMP RBX, [RBP+0xfffffed8]
    mov x16, x25
    sub x16, x16, #296
    ldr x16, [x28, x16]
    cmp x20, x16
    // 0x7f31e: JB .-32
    b.cc L_fn_0x7b330_loc_0x7f300

L_fn_0x7b330_loc_0x7f320:
    // 0x7f320: JMP .+126
    b L_fn_0x7b330_loc_0x7f3a0

L_fn_0x7b330_loc_0x7f330:
    // 0x7f330: MOV R12, [RBP+0xffffff70]
    mov x16, x25
    sub x16, x16, #144
    ldr x12, [x28, x16]
    // 0x7f337: MOV RDX, [RBP-0x38]
    mov x16, x25
    sub x16, x16, #56
    ldr x22, [x28, x16]
    // 0x7f33b: MOV R11, [RBP-0x48]
    mov x16, x25
    sub x16, x16, #72
    ldr x11, [x28, x16]
    // 0x7f33f: MOV R15, [RBP+0xfffffe58]
    mov x16, x25
    sub x16, x16, #424
    ldr x15, [x28, x16]
    // 0x7f346: JMP .+539
    b L_fn_0x7b330_loc_0x7f566

L_fn_0x7b330_loc_0x7f350:
    // 0x7f350: MOV RDX, [R8]
    mov x16, x8
    add x7, x16, #7
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_578
    ldr x22, [x28, x16]
    dmb ishld
    b L_tso_done_578
L_tso_ok_578:
    add x7, x28, x16
    ldapr x22, [x7]
L_tso_done_578:
    // 0x7f353: MOV RAX, RDI
    mov x19, x24
    // 0x7f356: XOR RDX, [RDI]
    mov x16, x24
    add x7, x16, #7
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_579
    ldr x16, [x28, x16]
    dmb ishld
    b L_tso_done_579
L_tso_ok_579:
    add x7, x28, x16
    ldapr x16, [x7]
L_tso_done_579:
    eor x22, x22, x16
    tst x22, x22
    // 0x7f359: JNE .+51
    cfinv
    b.ne L_fn_0x7b330_loc_0x7f38e

L_fn_0x7b330_loc_0x7f35b:
    // 0x7f35b: MOV RBX, [RBP-0x68]
    mov x16, x25
    sub x16, x16, #104
    ldr x20, [x28, x16]
    // 0x7f35f: MOV RAX, [RBP+0xfffffba0]
    mov x16, x25
    sub x16, x16, #1120
    ldr x19, [x28, x16]
    // 0x7f366: NEG RBX
    negs x20, x20
    // 0x7f369: LEA RAX, [RAX+RSI]
    mov x16, x19
    add x16, x16, x23
    mov x19, x16
    // 0x7f36d: NOP [RAX]
    nop

L_fn_0x7b330_loc_0x7f370:
    // 0x7f370: CMP RAX, [RBP+0xfffffeb0]
    mov x16, x25
    sub x16, x16, #336
    ldr x16, [x28, x16]
    cmp x19, x16
    // 0x7f377: JA .-159
    b.hi L_fn_0x7b330_loc_0x7f2de

L_fn_0x7b330_loc_0x7f37d:
    // 0x7f37d: MOV RDX, [RAX+RBX]
    mov x16, x19
    add x16, x16, x20
    add x7, x16, #7
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_580
    ldr x22, [x28, x16]
    dmb ishld
    b L_tso_done_580
L_tso_ok_580:
    add x7, x28, x16
    ldapr x22, [x7]
L_tso_done_580:
    // 0x7f381: XOR RDX, [RAX]
    mov x16, x19
    add x7, x16, #7
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_581
    ldr x16, [x28, x16]
    dmb ishld
    b L_tso_done_581
L_tso_ok_581:
    add x7, x28, x16
    ldapr x16, [x7]
L_tso_done_581:
    eor x22, x22, x16
    tst x22, x22
    // 0x7f384: LEA RAX, [RAX+0x8]
    mov x16, x19
    add x16, x16, #8
    mov x19, x16
    // 0x7f388: JE .-26
    cfinv
    b.eq L_fn_0x7b330_loc_0x7f370

L_fn_0x7b330_loc_0x7f38a:
    // 0x7f38a: ADD RAX, -0x8
    movz x16, #0xfff8, lsl #0
    movk x16, #0xffff, lsl #16
    movk x16, #0xffff, lsl #32
    movk x16, #0xffff, lsl #48
    adds x19, x19, x16
    cfinv

L_fn_0x7b330_loc_0x7f38e:
    // 0x7f38e: TZCNT RDX, RDX
    mov x0, x22
    rbit x1, x0
    clz x1, x1
    cmp x0, #0
    ccmp x1, #0, #0, ne
    mov x22, x1
    // 0x7f393: SUB EAX, EDI
    subs w19, w19, w24
    // 0x7f395: SHR EDX, 0x3
    mov w4, w22
    lsr x0, x4, #3
    ubfx x2, x4, #2, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w22, w0
    // 0x7f398: ADD EAX, EDX
    adds w19, w19, w22
    // 0x7f39a: JMP .+4
    cfinv
    b L_fn_0x7b330_loc_0x7f3a0

L_fn_0x7b330_loc_0x7f39c:
    // 0x7f39c: MOV EAX, EDX
    mov w19, w22
    // 0x7f39e: DATA16 NOP
    nop

L_fn_0x7b330_loc_0x7f3a0:
    // 0x7f3a0: MOV EDX, -0x2
    movz w22, #0xfffe
    movk w22, #0xffff, lsl #16
    // 0x7f3a5: XOR EBX, EBX
    eor w20, w20, w20
    tst w20, w20
    // 0x7f3a7: MOV R9B, [RDI-0x1]
    mov x16, x24
    sub x16, x16, #1
    add x7, x28, x16
    ldaprb w16, [x7]
    bfi x9, x16, #0, #8
    // 0x7f3ab: MOV ECX, R13L
    mov w21, w13
    // 0x7f3ae: SUB EDX, R13L
    subs w22, w22, w13
    // 0x7f3b1: MOVSXD R8, EDX
    sxtw x8, w22
    // 0x7f3b4: MOV DL, [RDI-0x2]
    mov x16, x24
    sub x16, x16, #2
    add x7, x28, x16
    ldaprb w16, [x7]
    bfi x22, x16, #0, #8
    // 0x7f3b7: CMP DL, [RDI+R8]
    and w17, w22, #0xff
    mov x16, x24
    add x16, x16, x8
    add x7, x28, x16
    ldaprb w16, [x7]
    lsl w17, w17, #24
    subs w17, w17, w16, lsl #24
    // 0x7f3bb: MOV EDX, R13L
    mov w22, w13
    // 0x7f3be: NOT EDX
    mvn w22, w22
    // 0x7f3c0: MOVSXD RDX, EDX
    sxtw x22, w22
    // 0x7f3c3: SETE BL
    cset w16, eq
    bfi x20, x16, #0, #8
    // 0x7f3c6: INC EBX
    cset w2, cs
    adds w20, w20, #1
    rmif x2, #63, #2
    // 0x7f3c8: CMP R9B, [RDI+RDX]
    and w17, w9, #0xff
    mov x16, x24
    add x16, x16, x22
    add x7, x28, x16
    ldaprb w16, [x7]
    lsl w17, w17, #24
    subs w17, w17, w16, lsl #24
    // 0x7f3cc: MOV EDX, 0x0
    mov w22, #0x0
    // 0x7f3d1: CMOVNE EBX, EDX
    csel w20, w22, w20, ne
    // 0x7f3d4: MOV EDX, R13L
    mov w22, w13
    // 0x7f3d7: ADD EAX, EBX
    adds w19, w19, w20
    // 0x7f3d9: CMP EAX, R13L
    cmp w19, w13
    // 0x7f3dc: CMOVLE EDX, EAX
    csel w22, w19, w22, le
    // 0x7f3df: CMP R13L, 0x8
    cmp w13, #8
    // 0x7f3e3: CMOVGE EDX, EAX
    csel w22, w19, w22, ge
    // 0x7f3e6: CMP EDX, 0x2
    cmp w22, #2
    // 0x7f3e9: JL .+371
    b.lt L_fn_0x7b330_loc_0x7f562

L_fn_0x7b330_loc_0x7f3ef:
    // 0x7f3ef: MOV RCX, [RBP-0x68]
    mov x16, x25
    sub x16, x16, #104
    ldr x21, [x28, x16]
    // 0x7f3f3: MOV R15L, EBX
    mov w15, w20
    // 0x7f3f6: MOV [RBP+0xfffffe48], RDX
    mov x16, x25
    sub x16, x16, #440
    str x22, [x28, x16]
    // 0x7f3fd: MOV RDI, R12
    mov x24, x12
    // 0x7f400: MOV R8, R11
    mov x8, x11
    // 0x7f403: XOR R9L, R9L
    eor w9, w9, w9
    tst w9, w9
    // 0x7f406: XOR R15L, 0x3
    mov w16, #0x3
    eor w15, w15, w16
    tst w15, w15
    // 0x7f40a: MOV EDX, R15L
    mov w22, w15
    // 0x7f40d: CALL .+48702
    sub x26, x26, #8
    movz x16, #0xf412, lsl #0
    movk x16, #0x7, lsl #16
    str x16, [x28, x26]
    bl _fn_0x8b250
    // 0x7f412: ADD EAX, [RBP+0xfffffe70]
    mov x16, x25
    sub x16, x16, #400
    ldr w16, [x28, x16]
    adds w19, w19, w16
    // 0x7f418: TEST EBX, EBX
    tst w20, w20
    // 0x7f41a: JE .+6
    cfinv
    b.eq L_fn_0x7b330_loc_0x7f422

L_fn_0x7b330_loc_0x7f41c:
    // 0x7f41c: MOV R11, [RBP-0x48]
    mov x16, x25
    sub x16, x16, #72
    ldr x11, [x28, x16]
    // 0x7f420: JMP .+15
    b L_fn_0x7b330_loc_0x7f431

L_fn_0x7b330_loc_0x7f422:
    // 0x7f422: MOV R11, [RBP-0x48]
    mov x16, x25
    sub x16, x16, #72
    ldr x11, [x28, x16]
    // 0x7f426: MOV ECX, R15L
    mov w21, w15
    // 0x7f429: ADD EAX, [R11+4*RCX+0x6c00]
    mov x16, x11
    add x16, x16, x21, lsl #2
    movz x7, #0x6c00
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_582
    ldr w16, [x28, x16]
    dmb ishld
    b L_tso_done_582
L_tso_ok_582:
    add x6, x28, x16
    ldapr w16, [x6]
L_tso_done_582:
    adds w19, w19, w16
    cfinv

L_fn_0x7b330_loc_0x7f431:
    // 0x7f431: MOV RBX, [RBP+0xfffffe48]
    mov x16, x25
    sub x16, x16, #440
    ldr x20, [x28, x16]
    // 0x7f438: MOV R8, [RBP+0xfffffe50]
    mov x16, x25
    sub x16, x16, #432
    ldr x8, [x28, x16]
    // 0x7f43f: MOV RDI, R15
    mov x24, x15
    // 0x7f442: LEA EDX, [8*R15]
    lsl x16, x15, #3
    mov w22, w16
    // 0x7f44a: MOV R15, [RBP+0xfffffe58]
    mov x16, x25
    sub x16, x16, #424
    ldr x15, [x28, x16]
    // 0x7f451: MOV ECX, EBX
    mov w21, w20
    // 0x7f453: ADD ECX, -0x9
    movz w16, #0xfff7
    movk w16, #0xffff, lsl #16
    adds w21, w21, w16
    // 0x7f456: JS .+51
    cfinv
    b.mi L_fn_0x7b330_loc_0x7f48b

L_fn_0x7b330_loc_0x7f458:
    // 0x7f458: MOV ESI, [R11+0x6004]
    mov x16, x11
    movz x7, #0x6004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_583
    ldr w23, [x28, x16]
    dmb ishld
    b L_tso_done_583
L_tso_ok_583:
    add x6, x28, x16
    ldapr w23, [x6]
L_tso_done_583:
    // 0x7f45f: OR EDX, 0x7
    mov w16, #0x7
    orr w22, w22, w16
    tst w22, w22
    // 0x7f462: AND ESI, [RBP+0xfffffed0]
    mov x16, x25
    sub x16, x16, #304
    ldr w16, [x28, x16]
    ands w23, w23, w16
    // 0x7f468: SHL RSI, 0xa
    lsl x0, x23, #10
    ubfx x2, x23, #54, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x23, x0
    // 0x7f46c: ADD RSI, R11
    adds x23, x23, x11
    // 0x7f46f: CMP ECX, 0xfe
    cmp w21, #254
    // 0x7f475: MOV EDX, [RSI+4*RDX+0x4004]
    mov x16, x23
    add x16, x16, x22, lsl #2
    movz x7, #0x4004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_584
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_584
L_tso_ok_584:
    add x6, x28, x16
    ldapr w22, [x6]
L_tso_done_584:
    // 0x7f47c: JG .+52
    b.gt L_fn_0x7b330_loc_0x7f4b2

L_fn_0x7b330_loc_0x7f47e:
    // 0x7f47e: MOVSXD RCX, ECX
    sxtw x21, w21
    // 0x7f481: MOV ECX, [R11+4*RCX+0x680c]
    mov x16, x11
    add x16, x16, x21, lsl #2
    movz x7, #0x680c
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_585
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_585
L_tso_ok_585:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_585:
    // 0x7f489: JMP .+71
    b L_fn_0x7b330_loc_0x7f4d2

L_fn_0x7b330_loc_0x7f48b:
    // 0x7f48b: LEA ECX, [RDX+RBX-0x2]
    mov x16, x22
    add x16, x16, x20
    sub x16, x16, #2
    mov w21, w16
    // 0x7f48f: MOV EDX, [R11+0x6004]
    mov x16, x11
    movz x7, #0x6004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_586
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_586
L_tso_ok_586:
    add x6, x28, x16
    ldapr w22, [x6]
L_tso_done_586:
    // 0x7f496: MOV RSI, [RBP+0xfffffed0]
    mov x16, x25
    sub x16, x16, #304
    ldr x23, [x28, x16]
    // 0x7f49d: MOVSXD RCX, ECX
    sxtw x21, w21
    // 0x7f4a0: AND EDX, ESI
    ands w22, w22, w23
    // 0x7f4a2: SHL RDX, 0xa
    lsl x0, x22, #10
    ubfx x2, x22, #54, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x22, x0
    // 0x7f4a6: ADD RDX, R11
    adds x22, x22, x11
    // 0x7f4a9: MOV ECX, [RDX+4*RCX+0x4004]
    mov x16, x22
    add x16, x16, x21, lsl #2
    movz x7, #0x4004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_587
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_587
L_tso_ok_587:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_587:
    // 0x7f4b0: JMP .+41
    cfinv
    b L_fn_0x7b330_loc_0x7f4db

L_fn_0x7b330_loc_0x7f4b2:
    // 0x7f4b2: LEA ECX, [RBX+0xfffffef8]
    mov x16, x20
    sub x16, x16, #264
    mov w21, w16
    // 0x7f4b8: SHR ECX, 0x6
    mov w4, w21
    lsr x0, x4, #6
    ubfx x2, x4, #5, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x7f4bb: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7f4bd: LZCNT ESI, ECX
    mov w0, w21
    clz w1, w0
    cmp w0, #0
    ccmp w1, #0, #0, ne
    mov w23, w1
    // 0x7f4c1: MOV ECX, 0x8a0
    mov w21, #0x8a0
    // 0x7f4c6: SHL ESI, 0x6
    mov w4, w23
    lsl x0, x4, #6
    ubfx x2, x0, #32, #1
    eor x3, x0, x0, lsr #1
    ubfx x3, x3, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w23, w0
    // 0x7f4c9: SUB ECX, ESI
    subs w21, w21, w23
    // 0x7f4cb: ADD ECX, [R11+0x6c08]
    mov x16, x11
    movz x7, #0x6c08
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_588
    ldr w16, [x28, x16]
    dmb ishld
    b L_tso_done_588
L_tso_ok_588:
    add x6, x28, x16
    ldapr w16, [x6]
L_tso_done_588:
    adds w21, w21, w16
    cfinv

L_fn_0x7b330_loc_0x7f4d2:
    // 0x7f4d2: MOV RSI, [RBP+0xfffffed0]
    mov x16, x25
    sub x16, x16, #304
    ldr x23, [x28, x16]
    // 0x7f4d9: ADD ECX, EDX
    adds w21, w21, w22
    cfinv

L_fn_0x7b330_loc_0x7f4db:
    // 0x7f4db: MOV EDX, [RBP-0x4c]
    mov x16, x25
    sub x16, x16, #76
    ldr w22, [x28, x16]
    // 0x7f4de: ADD ESI, EDI
    adds w23, w23, w24
    // 0x7f4e0: ADD ECX, EAX
    adds w21, w21, w19
    // 0x7f4e2: ADD ESI, EBX
    adds w23, w23, w20
    // 0x7f4e4: CMP EDX, ESI
    cmp w22, w23
    // 0x7f4e6: CMOVL EDX, ESI
    csel w22, w23, w22, lt
    // 0x7f4e9: IMUL ESI, [RBP-0x58]
    mov x16, x25
    sub x16, x16, #88
    ldr w1, [x28, x16]
    smull x0, w23, w1
    cmp x0, w0, sxtw
    cset w2, ne
    mov w23, w0
    orr w2, w2, w2, lsl #1
    rmif x2, #0, #3
    // 0x7f4ed: MOV [RBP-0x4c], EDX
    mov x16, x25
    sub x16, x16, #76
    str w22, [x28, x16]
    // 0x7f4f0: MOVSXD RAX, ESI
    sxtw x19, w23
    // 0x7f4f3: LEA RAX, [RAX+2*RAX]
    mov x16, x19
    add x16, x16, x19, lsl #1
    mov x19, x16
    // 0x7f4f7: SHL RAX, 0x4
    lsl x0, x19, #4
    ubfx x2, x19, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x19, x0
    // 0x7f4fb: CMP ECX, [R14+RAX]
    mov x16, x14
    add x16, x16, x19
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_589
    ldr w16, [x28, x16]
    dmb ishld
    b L_tso_done_589
L_tso_ok_589:
    add x7, x28, x16
    ldapr w16, [x7]
L_tso_done_589:
    cmp w21, w16
    // 0x7f4ff: JGE .+97
    b.ge L_fn_0x7b330_loc_0x7f562

L_fn_0x7b330_loc_0x7f501:
    // 0x7f501: LEA RDX, [R14+RAX]
    mov x16, x14
    add x16, x16, x19
    mov x22, x16
    // 0x7f505: SHL EBX, 0x8
    mov w4, w20
    lsl x0, x4, #8
    ubfx x2, x0, #32, #1
    eor x3, x0, x0, lsr #1
    ubfx x3, x3, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w20, w0
    // 0x7f508: MOV [RDX], ECX
    mov x16, x22
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_590
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_590
L_tso_ok_590:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_590:
    // 0x7f50a: MOV RCX, [RBP-0x70]
    mov x16, x25
    sub x16, x16, #112
    ldr x21, [x28, x16]
    // 0x7f50e: MOV RDX, [RBP+0xffffff78]
    mov x16, x25
    sub x16, x16, #136
    ldr x22, [x28, x16]
    // 0x7f515: MOV [R14+RAX+0x20], R8L
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #32
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_591
    dmb ish
    str w8, [x28, x16]
    b L_tso_done_591
L_tso_ok_591:
    add x7, x28, x16
    stlr w8, [x7]
L_tso_done_591:
    // 0x7f51a: OR EBX, EDI
    orr w20, w20, w24
    tst w20, w20
    // 0x7f51c: MOV [R14+RAX+0x24], ECX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #36
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_592
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_592
L_tso_ok_592:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_592:
    // 0x7f521: MOV [R14+RAX+0x4], R13L
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_593
    dmb ish
    str w13, [x28, x16]
    b L_tso_done_593
L_tso_ok_593:
    add x7, x28, x16
    stlr w13, [x7]
L_tso_done_593:
    // 0x7f526: MOV ECX, [RDX]
    mov x16, x22
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_594
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_594
L_tso_ok_594:
    add x7, x28, x16
    ldapr w21, [x7]
L_tso_done_594:
    // 0x7f528: MOV [R14+RAX+0x8], ECX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #8
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_595
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_595
L_tso_ok_595:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_595:
    // 0x7f52d: MOV ECX, [RDX+0x4]
    mov x16, x22
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_596
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_596
L_tso_ok_596:
    add x7, x28, x16
    ldapr w21, [x7]
L_tso_done_596:
    // 0x7f530: MOV [R14+RAX+0xc], ECX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #12
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_597
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_597
L_tso_ok_597:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_597:
    // 0x7f535: MOV ECX, [RDX+0x8]
    mov x16, x22
    add x16, x16, #8
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_598
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_598
L_tso_ok_598:
    add x7, x28, x16
    ldapr w21, [x7]
L_tso_done_598:
    // 0x7f538: MOV [R14+RAX+0x10], ECX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #16
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_599
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_599
L_tso_ok_599:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_599:
    // 0x7f53d: MOV ECX, [RDX+0xc]
    mov x16, x22
    add x16, x16, #12
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_600
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_600
L_tso_ok_600:
    add x7, x28, x16
    ldapr w21, [x7]
L_tso_done_600:
    // 0x7f540: MOV [R14+RAX+0x14], ECX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #20
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_601
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_601
L_tso_ok_601:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_601:
    // 0x7f545: MOV ECX, [RDX+0x10]
    mov x16, x22
    add x16, x16, #16
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_602
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_602
L_tso_ok_602:
    add x7, x28, x16
    ldapr w21, [x7]
L_tso_done_602:
    // 0x7f548: MOV [R14+RAX+0x18], ECX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #24
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_603
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_603
L_tso_ok_603:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_603:
    // 0x7f54d: MOV ECX, [RDX+0x14]
    mov x16, x22
    add x16, x16, #20
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_604
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_604
L_tso_ok_604:
    add x7, x28, x16
    ldapr w21, [x7]
L_tso_done_604:
    // 0x7f550: MOV EDX, [RBP-0x40]
    mov x16, x25
    sub x16, x16, #64
    ldr w22, [x28, x16]
    // 0x7f553: MOV [R14+RAX+0x1c], ECX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #28
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_605
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_605
L_tso_ok_605:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_605:
    // 0x7f558: MOV [R14+RAX+0x28], EBX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #40
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_606
    dmb ish
    str w20, [x28, x16]
    b L_tso_done_606
L_tso_ok_606:
    add x7, x28, x16
    stlr w20, [x7]
L_tso_done_606:
    // 0x7f55d: MOV [R14+RAX+0x2c], EDX
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #44
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_607
    dmb ish
    str w22, [x28, x16]
    b L_tso_done_607
L_tso_ok_607:
    add x7, x28, x16
    stlr w22, [x7]
L_tso_done_607:
    cfinv

L_fn_0x7b330_loc_0x7f562:
    // 0x7f562: MOV RDX, [RBP-0x38]
    mov x16, x25
    sub x16, x16, #56
    ldr x22, [x28, x16]

L_fn_0x7b330_loc_0x7f566:
    // 0x7f566: MOV EAX, [RBP+0xfffffe28]
    mov x16, x25
    sub x16, x16, #472
    ldr w19, [x28, x16]
    // 0x7f56c: MOV R10L, [RBP+0xffffff04]
    mov x16, x25
    sub x16, x16, #252
    ldr w10, [x28, x16]
    // 0x7f573: INC EAX
    cset w2, cs
    adds w19, w19, #1
    rmif x2, #63, #2
    // 0x7f575: CMP EAX, [RBP+0xfffffe78]
    mov x16, x25
    sub x16, x16, #392
    ldr w16, [x28, x16]
    cmp w19, w16
    // 0x7f57b: JL .-2657
    b.lt L_fn_0x7b330_loc_0x7eb20

L_fn_0x7b330_loc_0x7f581:
    // 0x7f581: MOV EAX, [RBP-0x5c]
    mov x16, x25
    sub x16, x16, #92
    ldr w19, [x28, x16]
    // 0x7f584: MOV [RBP+0xfffffe84], EAX
    mov x16, x25
    sub x16, x16, #380
    str w19, [x28, x16]

L_fn_0x7b330_loc_0x7f58a:
    // 0x7f58a: MOV R8, [RBP-0x58]
    mov x16, x25
    sub x16, x16, #88
    ldr x8, [x28, x16]
    // 0x7f58e: MOV R13, [RBP+0xffffff50]
    mov x16, x25
    sub x16, x16, #176
    ldr x13, [x28, x16]
    // 0x7f595: JMP .-7162
    b L_fn_0x7b330_loc_0x7d9a0

L_fn_0x7b330_loc_0x7f5a0:
    // 0x7f5a0: MOV RSI, [RBP+0xfffffe30]
    mov x16, x25
    sub x16, x16, #464
    ldr x23, [x28, x16]
    // 0x7f5a7: CMP ESI, [RBP+0xfffffba8]
    mov x16, x25
    sub x16, x16, #1112
    ldr w16, [x28, x16]
    cmp w23, w16
    // 0x7f5ad: JGE .+35
    b.ge L_fn_0x7b330_loc_0x7f5d2

L_fn_0x7b330_loc_0x7f5af:
    // 0x7f5af: MOV R8L, R13L
    mov w8, w13
    // 0x7f5b2: JMP .+387
    b L_fn_0x7b330_loc_0x7f73a

L_fn_0x7b330_loc_0x7f5c0:
    // 0x7f5c0: MOV R8, [RBP-0x58]
    mov x16, x25
    sub x16, x16, #88
    ldr x8, [x28, x16]
    // 0x7f5c4: MOV R13, [RBP+0xffffff50]
    mov x16, x25
    sub x16, x16, #176
    ldr x13, [x28, x16]
    // 0x7f5cb: MOV RSI, [RBP+0xfffffe30]
    mov x16, x25
    sub x16, x16, #464
    ldr x23, [x28, x16]

L_fn_0x7b330_loc_0x7f5d2:
    // 0x7f5d2: LEA R9L, [RSI+R13]
    mov x16, x23
    add x16, x16, x13
    mov w9, w16
    // 0x7f5d6: CMP R9L, [RBP-0x4c]
    mov x16, x25
    sub x16, x16, #76
    ldr w16, [x28, x16]
    cmp w9, w16
    // 0x7f5da: JE .+582
    b.eq L_fn_0x7b330_loc_0x7f826

L_fn_0x7b330_loc_0x7f5e0:
    // 0x7f5e0: CMP [RBP-0x74], 0x8
    mov x16, x25
    sub x16, x16, #116
    ldr w17, [x28, x16]
    cmp w17, #8
    // 0x7f5e4: LEA R8L, [R9-0x1]
    mov x16, x9
    sub x16, x16, #1
    mov w8, w16
    // 0x7f5e8: JL .+354
    b.lt L_fn_0x7b330_loc_0x7f750

L_fn_0x7b330_loc_0x7f5ee:
    // 0x7f5ee: MOV RDI, [RBP-0x58]
    mov x16, x25
    sub x16, x16, #88
    ldr x24, [x28, x16]
    // 0x7f5f2: MOV RCX, R14
    mov x21, x14
    // 0x7f5f5: MOV R14L, R9L
    mov w14, w9
    // 0x7f5f8: LEA ESI, [RSI+R13+0x1]
    mov x16, x23
    add x16, x16, x13
    add x16, x16, #1
    mov w23, w16
    // 0x7f5fd: MOV EBX, R9L
    mov w20, w9
    // 0x7f600: MOV R13, RCX
    mov x13, x21
    // 0x7f603: IMUL R14L, EDI
    smull x0, w14, w24
    cmp x0, w0, sxtw
    cset w2, ne
    mov w14, w0
    orr w2, w2, w2, lsl #1
    rmif x2, #0, #3
    // 0x7f607: IMUL ESI, EDI
    smull x0, w23, w24
    cmp x0, w0, sxtw
    cset w2, ne
    mov w23, w0
    orr w2, w2, w2, lsl #1
    rmif x2, #0, #3
    // 0x7f60a: MOVSXD RAX, R14L
    sxtw x19, w14
    // 0x7f60d: INC ESI
    cset w2, cs
    adds w23, w23, #1
    rmif x2, #63, #2
    // 0x7f60f: LEA RAX, [RAX+2*RAX]
    mov x16, x19
    add x16, x16, x19, lsl #1
    mov x19, x16
    // 0x7f613: SHL RAX, 0x4
    lsl x0, x19, #4
    ubfx x2, x19, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x19, x0
    // 0x7f617: MOVSXD R10, [RCX+RAX+0x4]
    mov x16, x21
    add x16, x16, x19
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_608
    ldrsw x10, [x28, x16]
    dmb ishld
    b L_tso_done_608
L_tso_ok_608:
    add x7, x28, x16
    ldapr w10, [x7]
    sxtw x10, w10
L_tso_done_608:
    // 0x7f61c: MOV ECX, 0x1
    mov w21, #0x1
    // 0x7f621: DATA16 DATA16 DATA16 DATA16 DATA16 CS NOP [RAX+RAX]
    nop
    cfinv

L_fn_0x7b330_loc_0x7f630:
    // 0x7f630: MOVSXD RAX, R14L
    sxtw x19, w14
    // 0x7f633: MOVSXD RDI, ESI
    sxtw x24, w23
    // 0x7f636: MOV R15, R13
    mov x15, x13
    // 0x7f639: LEA RAX, [RAX+2*RAX]
    mov x16, x19
    add x16, x16, x19, lsl #1
    mov x19, x16
    // 0x7f63d: LEA RDI, [RDI+2*RDI]
    mov x16, x24
    add x16, x16, x24, lsl #1
    mov x24, x16
    // 0x7f641: SHL RAX, 0x4
    lsl x0, x19, #4
    ubfx x2, x19, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x19, x0
    // 0x7f645: SHL RDI, 0x4
    lsl x0, x24, #4
    ubfx x2, x24, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x24, x0
    // 0x7f649: Prefix(0xc4) Prefix(0xc1) Prefix(0x7c) VMOVUPS Y0, [R13+RAX]
    mov x16, x13
    add x16, x16, x19
    ldr q0, [x28, x16]
    add x16, x16, #16
    ldr q16, [x28, x16]
    // 0x7f650: Prefix(0xc4) Prefix(0xc1) Prefix(0x7c) VMOVUPS Y1, [R13+RAX+0x10]
    mov x16, x13
    add x16, x16, x19
    add x16, x16, #16
    ldr q1, [x28, x16]
    add x16, x16, #16
    ldr q17, [x28, x16]
    // 0x7f657: MOV RAX, [RBP-0x48]
    mov x16, x25
    sub x16, x16, #72
    ldr x19, [x28, x16]
    // 0x7f65b: LEA R11, [R13+RDI]
    mov x16, x13
    add x16, x16, x24
    mov x11, x16
    // 0x7f660: Prefix(0xc4) Prefix(0xc1) Prefix(0x7c) VMOVUPS [R13+RDI+0x10], Y1
    mov x16, x13
    add x16, x16, x24
    add x16, x16, #16
    str q1, [x28, x16]
    add x16, x16, #16
    str q17, [x28, x16]
    // 0x7f667: Prefix(0xc4) Prefix(0xc1) Prefix(0x7c) VMOVUPS [R13+RDI], Y0
    mov x16, x13
    add x16, x16, x24
    str q0, [x28, x16]
    add x16, x16, #16
    str q16, [x28, x16]
    // 0x7f66e: MOV EAX, [RAX]
    mov x16, x19
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_609
    ldr w19, [x28, x16]
    dmb ishld
    b L_tso_done_609
L_tso_ok_609:
    add x7, x28, x16
    ldapr w19, [x7]
L_tso_done_609:
    // 0x7f670: CMP RAX, 0x5
    cmp x19, #5
    // 0x7f674: JA .+35
    b.hi L_fn_0x7b330_loc_0x7f699

L_fn_0x7b330_loc_0x7f676:
    // 0x7f676: LEA RDI, [RIP+0x1c8539b]
    movz x16, #0x4a18, lsl #0
    movk x16, #0x1d0, lsl #16
    mov x24, x16
    // 0x7f67d: MOVSXD RDX, EBX
    sxtw x22, w20
    // 0x7f680: MOVSXD RAX, [RDI+4*RAX]
    mov x16, x24
    add x16, x16, x19, lsl #2
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_610
    ldrsw x19, [x28, x16]
    dmb ishld
    b L_tso_done_610
L_tso_ok_610:
    add x7, x28, x16
    ldapr w19, [x7]
    sxtw x19, w19
L_tso_done_610:
    // 0x7f684: ADD RAX, RDI
    adds x19, x19, x24
    // 0x7f687: JMP RAX
    mov x0, x19
    cfinv
    mrs x17, nzcv
    movz x16, #0xb330, lsl #0
    movk x16, #0x7, lsl #16
    cmp x0, x16
    b.lo L_fn_0x7b330_outside_0x7f687
    movz x16, #0x132a, lsl #0
    movk x16, #0x8, lsl #16
    cmp x0, x16
    b.hs L_fn_0x7b330_outside_0x7f687
    msr nzcv, x17
    movz x16, #0xf689, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7f689
    movz x16, #0xf69d, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7f69d
    movz x16, #0xf6a6, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7f6a6
    movz x16, #0xf6bd, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7f6bd
    movz x16, #0xf6ca, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7f6ca
    movz x16, #0xf6db, lsl #0
    movk x16, #0x7, lsl #16
    eor x16, x16, x0
    cbz x16, L_fn_0x7b330_loc_0x7f6db
    b L_fn_0x7b330_not_local_0x7f687
L_fn_0x7b330_outside_0x7f687:
    msr nzcv, x17
L_fn_0x7b330_not_local_0x7f687:
    ldr x30, [sp], #16
    b _recomp_indirect_jump

L_fn_0x7b330_loc_0x7f689:
    // 0x7f689: MOVZX EAX, [R12+RDX]
    mov x16, x12
    add x16, x16, x22
    add x7, x28, x16
    ldaprb w19, [x7]
    // 0x7f68e: SUB RDX, R10
    subs x22, x22, x10
    // 0x7f691: SUB AL, [R12+RDX]
    and w17, w19, #0xff
    mov x16, x12
    add x16, x16, x22
    add x7, x28, x16
    ldaprb w16, [x7]
    lsl w17, w17, #24
    subs w17, w17, w16, lsl #24
    lsr w17, w17, #24
    bfi x19, x17, #0, #8
    // 0x7f695: XOR EDX, EDX
    eor w22, w22, w22
    tst w22, w22
    // 0x7f697: JMP .+84
    cfinv
    b L_fn_0x7b330_loc_0x7f6ed

L_fn_0x7b330_loc_0x7f699:
    // 0x7f699: XOR EAX, EAX
    eor w19, w19, w19
    tst w19, w19
    // 0x7f69b: JMP .+99
    cfinv
    b L_fn_0x7b330_loc_0x7f700

L_fn_0x7b330_loc_0x7f69d:
    // 0x7f69d: MOVZX EAX, [R12+RDX]
    mov x16, x12
    add x16, x16, x22
    add x7, x28, x16
    ldaprb w19, [x7]
    // 0x7f6a2: XOR EDX, EDX
    eor w22, w22, w22
    tst w22, w22
    // 0x7f6a4: JMP .+71
    cfinv
    b L_fn_0x7b330_loc_0x7f6ed

L_fn_0x7b330_loc_0x7f6a6:
    // 0x7f6a6: MOVZX EAX, [R12+RDX]
    mov x16, x12
    add x16, x16, x22
    add x7, x28, x16
    ldaprb w19, [x7]
    // 0x7f6ab: SUB RDX, R10
    subs x22, x22, x10
    // 0x7f6ae: SUB AL, [R12+RDX]
    and w17, w19, #0xff
    mov x16, x12
    add x16, x16, x22
    add x7, x28, x16
    ldaprb w16, [x7]
    lsl w17, w17, #24
    subs w17, w17, w16, lsl #24
    lsr w17, w17, #24
    bfi x19, x17, #0, #8
    // 0x7f6b2: XOR EDX, EDX
    eor w22, w22, w22
    tst w22, w22
    // 0x7f6b4: CMP RCX, 0x1
    cmp x21, #1
    // 0x7f6b8: SETNE DL
    cset w16, ne
    bfi x22, x16, #0, #8
    // 0x7f6bb: JMP .+48
    b L_fn_0x7b330_loc_0x7f6ed

L_fn_0x7b330_loc_0x7f6bd:
    // 0x7f6bd: MOV RDI, RDX
    mov x24, x22
    // 0x7f6c0: MOVZX EAX, [R12+RDX]
    mov x16, x12
    add x16, x16, x22
    add x7, x28, x16
    ldaprb w19, [x7]
    // 0x7f6c5: AND EDX, 0x3
    mov w16, #0x3
    ands w22, w22, w16
    // 0x7f6c8: JMP .+28
    cfinv
    b L_fn_0x7b330_loc_0x7f6e6

L_fn_0x7b330_loc_0x7f6ca:
    // 0x7f6ca: MOVZX EAX, [R12+RDX]
    mov x16, x12
    add x16, x16, x22
    add x7, x28, x16
    ldaprb w19, [x7]
    // 0x7f6cf: MOVZX EDX, [R12+RDX-0x1]
    mov x16, x12
    add x16, x16, x22
    sub x16, x16, #1
    add x7, x28, x16
    ldaprb w22, [x7]
    // 0x7f6d5: SHR RDX, 0x4
    lsr x0, x22, #4
    ubfx x2, x22, #3, #1
    ubfx x3, x22, #63, #1
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x22, x0
    // 0x7f6d9: JMP .+18
    cfinv
    b L_fn_0x7b330_loc_0x7f6ed

L_fn_0x7b330_loc_0x7f6db:
    // 0x7f6db: MOV RDI, RDX
    mov x24, x22
    // 0x7f6de: MOVZX EAX, [R12+RDX]
    mov x16, x12
    add x16, x16, x22
    add x7, x28, x16
    ldaprb w19, [x7]
    // 0x7f6e3: AND EDX, 0xf
    mov w16, #0xf
    ands w22, w22, w16
    cfinv

L_fn_0x7b330_loc_0x7f6e6:
    // 0x7f6e6: SUB RDI, R10
    subs x24, x24, x10
    // 0x7f6e9: SUB AL, [R12+RDI]
    and w17, w19, #0xff
    mov x16, x12
    add x16, x16, x24
    add x7, x28, x16
    ldaprb w16, [x7]
    lsl w17, w17, #24
    subs w17, w17, w16, lsl #24
    lsr w17, w17, #24
    bfi x19, x17, #0, #8

L_fn_0x7b330_loc_0x7f6ed:
    // 0x7f6ed: SHL RDX, 0xa
    lsl x0, x22, #10
    ubfx x2, x22, #54, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x22, x0
    // 0x7f6f1: ADD RDX, [RBP-0x48]
    mov x16, x25
    sub x16, x16, #72
    ldr x16, [x28, x16]
    adds x22, x22, x16
    // 0x7f6f5: MOVZX EAX, AL
    uxtb w19, w19
    // 0x7f6f8: MOV EAX, [RDX+4*RAX+0x4]
    mov x16, x22
    add x16, x16, x19, lsl #2
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_611
    ldr w19, [x28, x16]
    dmb ishld
    b L_tso_done_611
L_tso_ok_611:
    add x7, x28, x16
    ldapr w19, [x7]
L_tso_done_611:
    // 0x7f6fc: MOV RDX, [RBP-0x38]
    mov x16, x25
    sub x16, x16, #56
    ldr x22, [x28, x16]
    cfinv

L_fn_0x7b330_loc_0x7f700:
    // 0x7f700: ADD [R11], EAX
    mov x16, x11
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_612
    ldr w17, [x28, x16]
    dmb ishld
    b L_tso_done_612
L_tso_ok_612:
    add x7, x28, x16
    ldapr w17, [x7]
L_tso_done_612:
    adds w17, w17, w19
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_613
    dmb ish
    str w17, [x28, x16]
    b L_tso_done_613
L_tso_ok_613:
    add x7, x28, x16
    stlr w17, [x7]
L_tso_done_613:
    // 0x7f703: INC RCX
    cset w2, cs
    adds x21, x21, #1
    rmif x2, #63, #2
    // 0x7f706: INC EBX
    cset w2, cs
    adds w20, w20, #1
    rmif x2, #63, #2
    // 0x7f708: MOV EAX, [RBP+0xfffffe68]
    mov x16, x25
    sub x16, x16, #408
    ldr w19, [x28, x16]
    // 0x7f70e: ADD R14L, EAX
    adds w14, w14, w19
    // 0x7f711: ADD ESI, EAX
    adds w23, w23, w19
    // 0x7f713: CMP RCX, RDX
    cmp x21, x22
    // 0x7f716: JB .-236
    b.cc L_fn_0x7b330_loc_0x7f630

L_fn_0x7b330_loc_0x7f71c:
    // 0x7f71c: MOV RDX, [RBP+0xfffffe18]
    mov x16, x25
    sub x16, x16, #488
    ldr x22, [x28, x16]
    // 0x7f723: MOV RCX, [RBP+0xfffffef0]
    mov x16, x25
    sub x16, x16, #272
    ldr x21, [x28, x16]
    // 0x7f72a: MOV R11, [RBP-0x48]
    mov x16, x25
    sub x16, x16, #72
    ldr x11, [x28, x16]
    // 0x7f72e: MOV R14, R13
    mov x14, x13
    // 0x7f731: ADD R9L, EDX
    adds w9, w9, w22
    // 0x7f734: MOVSXD RAX, R9L
    sxtw x19, w9
    // 0x7f737: MOV [RCX+4*RAX], EDX
    mov x16, x21
    add x16, x16, x19, lsl #2
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_614
    dmb ish
    str w22, [x28, x16]
    b L_tso_done_614
L_tso_ok_614:
    add x7, x28, x16
    stlr w22, [x7]
L_tso_done_614:
    cfinv

L_fn_0x7b330_loc_0x7f73a:
    // 0x7f73a: MOV R9, [RBP+0xfffffea0]
    mov x16, x25
    sub x16, x16, #352
    ldr x9, [x28, x16]
    // 0x7f741: MOV R15L, [RBP-0x4c]
    mov x16, x25
    sub x16, x16, #76
    ldr w15, [x28, x16]
    // 0x7f745: MOV ECX, [RBP+0xffffff68]
    mov x16, x25
    sub x16, x16, #152
    ldr w21, [x28, x16]
    // 0x7f74b: JMP .+26
    b L_fn_0x7b330_loc_0x7f767

L_fn_0x7b330_loc_0x7f750:
    // 0x7f750: MOV EAX, R9L
    mov w19, w9
    // 0x7f753: MOV [RBP+0xffffff6c], R9L
    mov x16, x25
    sub x16, x16, #148
    str w9, [x28, x16]
    // 0x7f75a: MOV R9, [RBP+0xfffffea0]
    mov x16, x25
    sub x16, x16, #352
    ldr x9, [x28, x16]
    // 0x7f761: MOV R15L, [RBP-0x4c]
    mov x16, x25
    sub x16, x16, #76
    ldr w15, [x28, x16]
    // 0x7f765: XOR ECX, ECX
    eor w21, w21, w21
    tst w21, w21
    cfinv

L_fn_0x7b330_loc_0x7f767:
    // 0x7f767: INC R8L
    cset w2, cs
    adds w8, w8, #1
    rmif x2, #63, #2
    // 0x7f76a: CMP R15L, [RBP+0xfffffdfc]
    mov x16, x25
    sub x16, x16, #516
    ldr w16, [x28, x16]
    cmp w15, w16
    // 0x7f771: MOV EAX, ECX
    mov w19, w21
    // 0x7f773: MOV R13L, R8L
    mov w13, w8
    // 0x7f776: MOV R8, [RBP-0x58]
    mov x16, x25
    sub x16, x16, #88
    ldr x8, [x28, x16]
    // 0x7f77a: JLE .-10224
    b.le L_fn_0x7b330_loc_0x7cf90

L_fn_0x7b330_loc_0x7f780:
    // 0x7f780: MOV R13L, R15L
    mov w13, w15
    // 0x7f783: JMP .+153
    b L_fn_0x7b330_loc_0x7f821

L_fn_0x7b330_loc_0x7f790:
    // 0x7f790: MOV EAX, [R11+0x602c]
    mov x16, x11
    movz x7, #0x602c
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_615
    ldr w19, [x28, x16]
    dmb ishld
    b L_tso_done_615
L_tso_ok_615:
    add x6, x28, x16
    ldapr w19, [x6]
L_tso_done_615:
    // 0x7f797: ADD EAX, 0x20
    adds w19, w19, #32
    // 0x7f79a: MOV [RBP+0xfffffe44], EAX
    mov x16, x25
    sub x16, x16, #444
    str w19, [x28, x16]
    // 0x7f7a0: CMP [RBP-0x74], 0x8
    mov x16, x25
    sub x16, x16, #116
    ldr w17, [x28, x16]
    cmp w17, #8
    // 0x7f7a4: JGE .-11033
    b.ge L_fn_0x7b330_loc_0x7cc91

L_fn_0x7b330_loc_0x7f7aa:
    // 0x7f7aa: CMP R15L, [RBP+0xfffffdfc]
    mov x16, x25
    sub x16, x16, #516
    ldr w16, [x28, x16]
    cmp w15, w16
    // 0x7f7b1: JLE .-10544
    b.le L_fn_0x7b330_loc_0x7ce87

L_fn_0x7b330_loc_0x7f7b7:
    // 0x7f7b7: MOV RAX, [RBP-0x80]
    mov x16, x25
    sub x16, x16, #128
    ldr x19, [x28, x16]
    // 0x7f7bb: MOV R13L, R15L
    mov w13, w15
    // 0x7f7be: MOV EDX, R9L
    mov w22, w9
    // 0x7f7c1: MOV [RBP+0xffffff6c], EAX
    mov x16, x25
    sub x16, x16, #148
    str w19, [x28, x16]
    // 0x7f7c7: JMP .+119
    b L_fn_0x7b330_loc_0x7f840

L_fn_0x7b330_loc_0x7f7d0:
    // 0x7f7d0: MOV EAX, 0x8
    mov w19, #0x8
    // 0x7f7d5: XOR EDX, EDX
    eor w22, w22, w22
    tst w22, w22
    // 0x7f7d7: DIV ECX
    udiv w16, w19, w21
    msub w22, w16, w21, w19
    mov w19, w16
    // 0x7f7d9: MOV ECX, 0x1c
    mov w21, #0x1c
    // 0x7f7de: MOV EDX, [R11+4*RDX+0x640c]
    mov x16, x11
    add x16, x16, x22, lsl #2
    movz x7, #0x640c
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_616
    ldr w22, [x28, x16]
    dmb ishld
    b L_tso_done_616
L_tso_ok_616:
    add x6, x28, x16
    ldapr w22, [x6]
L_tso_done_616:
    // 0x7f7e6: ADD EAX, 0x8
    adds w19, w19, #8
    // 0x7f7e9: LZCNT ESI, EAX
    mov w0, w19
    clz w1, w0
    cmp w0, #0
    ccmp w1, #0, #0, ne
    mov w23, w1
    // 0x7f7ed: SUB ECX, ESI
    subs w21, w21, w23
    // 0x7f7ef: SHR EAX, CL
    and w1, w21, #31
    mov w4, w19
    lsr x0, x4, x1
    cbz w1, L_shift_0x7f7ef_616
    sub x5, x1, #1
    lsr x2, x4, x5
    and x2, x2, #1
    ubfx x3, x4, #31, #1
    eor x2, x2, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
L_shift_0x7f7ef_616:
    mov w19, w0
    // 0x7f7f1: SHL ECX, 0x3
    mov w4, w21
    lsl x0, x4, #3
    ubfx x2, x0, #32, #1
    eor x3, x0, x0, lsr #1
    ubfx x3, x3, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x7f7f4: XOR EAX, 0x8
    mov w16, #0x8
    eor w19, w19, w16
    tst w19, w19
    // 0x7f7f7: OR ECX, EAX
    orr w21, w21, w19
    tst w21, w21
    // 0x7f7f9: MOVZX EAX, CL
    uxtb w19, w21
    // 0x7f7fc: AND ECX, 0xf8
    mov w16, #0xf8
    ands w21, w21, w16
    // 0x7f802: ADD EDX, [R11+4*RAX+0x600c]
    mov x16, x11
    add x16, x16, x19, lsl #2
    movz x7, #0x600c
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_618
    ldr w16, [x28, x16]
    dmb ishld
    b L_tso_done_618
L_tso_ok_618:
    add x6, x28, x16
    ldapr w16, [x6]
L_tso_done_618:
    adds w22, w22, w16
    // 0x7f80a: LEA EAX, [RDX+4*RCX]
    mov x16, x22
    add x16, x16, x21, lsl #2
    mov w19, w16
    // 0x7f80d: MOV [RBP+0xfffffe44], EAX
    mov x16, x25
    sub x16, x16, #444
    str w19, [x28, x16]
    // 0x7f813: CMP [RBP-0x74], 0x8
    mov x16, x25
    sub x16, x16, #116
    ldr w17, [x28, x16]
    cmp w17, #8
    // 0x7f817: JL .-111
    b.lt L_fn_0x7b330_loc_0x7f7aa

L_fn_0x7b330_loc_0x7f819:
    // 0x7f819: JMP .-11149
    b L_fn_0x7b330_loc_0x7cc91

L_fn_0x7b330_loc_0x7f81e:
    // 0x7f81e: MOV R13L, R9L
    mov w13, w9

L_fn_0x7b330_loc_0x7f821:
    // 0x7f821: MOV EDX, R9L
    mov w22, w9
    // 0x7f824: JMP .+26
    b L_fn_0x7b330_loc_0x7f840

L_fn_0x7b330_loc_0x7f826:
    // 0x7f826: MOV EAX, [RBP-0x4c]
    mov x16, x25
    sub x16, x16, #76
    ldr w19, [x28, x16]
    // 0x7f829: MOV R13L, EAX
    mov w13, w19
    // 0x7f82c: MOV [RBP+0xffffff6c], EAX
    mov x16, x25
    sub x16, x16, #148
    str w19, [x28, x16]
    // 0x7f832: MOV RAX, [RBP+0xfffffea0]
    mov x16, x25
    sub x16, x16, #352
    ldr x19, [x28, x16]
    // 0x7f839: MOV EDX, EAX
    mov w22, w19
    // 0x7f83b: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7f840:
    // 0x7f840: MOV R10L, R13L
    mov w10, w13
    // 0x7f843: LEA EAX, [RDX-0x2]
    mov x16, x22
    sub x16, x16, #2
    mov w19, w16
    // 0x7f846: MOV [RBP-0x68], RDX
    mov x16, x25
    sub x16, x16, #104
    str x22, [x28, x16]
    // 0x7f84a: IMUL R10L, R8L
    smull x0, w10, w8
    cmp x0, w0, sxtw
    cset w2, ne
    mov w10, w0
    orr w2, w2, w2, lsl #1
    rmif x2, #0, #3
    // 0x7f84e: CMP R13L, EAX
    cmp w13, w19
    // 0x7f851: JGE .+569
    b.ge L_fn_0x7b330_loc_0x7fa90

L_fn_0x7b330_loc_0x7f857:
    // 0x7f857: MOV RDX, [RBP+0xfffffec8]
    mov x16, x25
    sub x16, x16, #312
    ldr x22, [x28, x16]
    // 0x7f85e: MOV R9, [RBP-0x80]
    mov x16, x25
    sub x16, x16, #128
    ldr x9, [x28, x16]
    // 0x7f862: MOV [RBP+0xffffff50], R13
    mov x16, x25
    sub x16, x16, #176
    str x13, [x28, x16]
    // 0x7f869: CMP R13L, R9L
    cmp w13, w9
    // 0x7f86c: JE .+1133
    b.eq L_fn_0x7b330_loc_0x7fcdf

L_fn_0x7b330_loc_0x7f872:
    // 0x7f872: MOV R8L, R13L
    mov w8, w13
    // 0x7f875: XOR EAX, EAX
    eor w19, w19, w19
    tst w19, w19
    // 0x7f877: MOV [RBP-0x40], RAX
    mov x16, x25
    sub x16, x16, #64
    str x19, [x28, x16]
    // 0x7f87b: NOP [RAX+RAX]
    nop
    cfinv

L_fn_0x7b330_loc_0x7f880:
    // 0x7f880: MOVSXD RAX, R10L
    sxtw x19, w10
    // 0x7f883: LEA R13, [RAX+2*RAX]
    mov x16, x19
    add x16, x16, x19, lsl #1
    mov x13, x16
    // 0x7f887: SHL R13, 0x4
    lsl x0, x13, #4
    ubfx x2, x13, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x13, x0
    // 0x7f88b: MOV EAX, [R14+R13+0x28]
    mov x16, x14
    add x16, x16, x13
    add x16, x16, #40
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_619
    ldr w19, [x28, x16]
    dmb ishld
    b L_tso_done_619
L_tso_ok_619:
    add x7, x28, x16
    ldapr w19, [x7]
L_tso_done_619:
    // 0x7f890: TEST EAX, EAX
    tst w19, w19
    // 0x7f892: JE .+168
    cfinv
    b.eq L_fn_0x7b330_loc_0x7f940

L_fn_0x7b330_loc_0x7f898:
    // 0x7f898: MOV RSI, [RBP-0x40]
    mov x16, x25
    sub x16, x16, #64
    ldr x23, [x28, x16]
    // 0x7f89c: MOV ECX, EAX
    mov w21, w19
    // 0x7f89e: LEA RBX, [R14+R13+0x28]
    mov x16, x14
    add x16, x16, x13
    add x16, x16, #40
    mov x20, x16
    // 0x7f8a3: SHR ECX, 0x8
    mov w4, w21
    lsr x0, x4, #8
    ubfx x2, x4, #7, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x7f8a6: SUB R8L, ECX
    subs w8, w8, w21
    // 0x7f8a9: MOVZX ECX, AL
    uxtb w21, w19
    // 0x7f8ac: LEA R14, [RSI+0x1]
    mov x16, x23
    add x16, x16, #1
    mov x14, x16
    // 0x7f8b0: CMP R14, 0x1009
    movz x16, #0x1009
    cmp x14, x16
    // 0x7f8b7: JB .+66
    b.cc L_fn_0x7b330_loc_0x7f8fb

L_fn_0x7b330_loc_0x7f8b9:
    // 0x7f8b9: MOV [RBP+0xffffff78], ECX
    mov x16, x25
    sub x16, x16, #136
    str w21, [x28, x16]
    // 0x7f8bf: MOV ESI, 0x39
    mov w23, #0x39
    // 0x7f8c4: LEA RDI, [RIP+0x1c856f5]
    movz x16, #0x4fc0, lsl #0
    movk x16, #0x1d0, lsl #16
    mov x24, x16
    // 0x7f8cb: LEA RDX, [RIP+0x1c85723]
    movz x16, #0x4ff5, lsl #0
    movk x16, #0x1d0, lsl #16
    mov x22, x16
    // 0x7f8d2: LEA RCX, [RIP+0x1c85728]
    movz x16, #0x5001, lsl #0
    movk x16, #0x1d0, lsl #16
    mov x21, x16
    // 0x7f8d9: MOV R15L, R8L
    mov w15, w8
    // 0x7f8dc: CALL .-98337
    sub x26, x26, #8
    movz x16, #0xf8e1, lsl #0
    movk x16, #0x7, lsl #16
    str x16, [x28, x26]
    bl _fn_0x678c0
    // 0x7f8e1: MOV ECX, [RBP+0xffffff78]
    mov x16, x25
    sub x16, x16, #136
    ldr w21, [x28, x16]
    // 0x7f8e7: MOV R9, [RBP-0x80]
    mov x16, x25
    sub x16, x16, #128
    ldr x9, [x28, x16]
    // 0x7f8eb: MOV RDX, [RBP+0xfffffec8]
    mov x16, x25
    sub x16, x16, #312
    ldr x22, [x28, x16]
    // 0x7f8f2: MOV R8L, R15L
    mov w8, w15
    // 0x7f8f5: TEST EAX, EAX
    tst w19, w19
    // 0x7f8f7: JE .+2
    cfinv
    b.eq L_fn_0x7b330_loc_0x7f8fb

L_fn_0x7b330_loc_0x7f8f9:
    // 0x7f8f9: INT 0x41
    // int 0x41: debugger break, no debugger attached

L_fn_0x7b330_loc_0x7f8fb:
    // 0x7f8fb: MOV RSI, [RBP+0xffffff58]
    mov x16, x25
    sub x16, x16, #168
    ldr x23, [x28, x16]
    // 0x7f902: MOV RDI, [RBP-0x40]
    mov x16, x25
    sub x16, x16, #64
    ldr x24, [x28, x16]
    // 0x7f906: SUB R8L, ECX
    subs w8, w8, w21
    // 0x7f909: MOV ECX, [RSI+R13+0x4]
    mov x16, x23
    add x16, x16, x13
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_620
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_620
L_tso_ok_620:
    add x7, x28, x16
    ldapr w21, [x7]
L_tso_done_620:
    // 0x7f90e: SHL RDI, 0x4
    lsl x0, x24, #4
    ubfx x2, x24, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x24, x0
    // 0x7f912: LEA RAX, [RSI+R13+0x4]
    mov x16, x23
    add x16, x16, x13
    add x16, x16, #4
    mov x19, x16
    // 0x7f917: MOV [RDX+RDI], ECX
    mov x16, x22
    add x16, x16, x24
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_621
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_621
L_tso_ok_621:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_621:
    // 0x7f91a: MOV [RDX+RDI+0xc], 0x0
    mov w17, #0x0
    mov x16, x22
    add x16, x16, x24
    add x16, x16, #12
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_622
    dmb ish
    str w17, [x28, x16]
    b L_tso_done_622
L_tso_ok_622:
    add x7, x28, x16
    stlr w17, [x7]
L_tso_done_622:
    // 0x7f922: MOV ECX, [RBX]
    mov x16, x20
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_623
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_623
L_tso_ok_623:
    add x7, x28, x16
    ldapr w21, [x7]
L_tso_done_623:
    // 0x7f924: SHR ECX, 0x8
    mov w4, w21
    lsr x0, x4, #8
    ubfx x2, x4, #7, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x7f927: MOV [RDX+RDI+0x8], ECX
    mov x16, x22
    add x16, x16, x24
    add x16, x16, #8
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_624
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_624
L_tso_ok_624:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_624:
    // 0x7f92b: MOVZX ECX, [RBX]
    mov x16, x20
    add x7, x28, x16
    ldaprb w21, [x7]
    // 0x7f92e: MOV [RDX+RDI+0x4], ECX
    mov x16, x22
    add x16, x16, x24
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_625
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_625
L_tso_ok_625:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_625:
    // 0x7f932: JMP .+24
    cfinv
    b L_fn_0x7b330_loc_0x7f94c

L_fn_0x7b330_loc_0x7f940:
    // 0x7f940: LEA RAX, [R14+R13+0x4]
    mov x16, x14
    add x16, x16, x13
    add x16, x16, #4
    mov x19, x16
    // 0x7f945: MOV RSI, R14
    mov x23, x14
    // 0x7f948: MOV R14, [RBP-0x40]
    mov x16, x25
    sub x16, x16, #64
    ldr x14, [x28, x16]

L_fn_0x7b330_loc_0x7f94c:
    // 0x7f94c: MOV R10L, [RSI+R13+0x2c]
    mov x16, x23
    add x16, x16, x13
    add x16, x16, #44
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_626
    ldr w10, [x28, x16]
    dmb ishld
    b L_tso_done_626
L_tso_ok_626:
    add x7, x28, x16
    ldapr w10, [x7]
L_tso_done_626:
    // 0x7f951: MOV EDI, [RAX]
    mov x16, x19
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_627
    ldr w24, [x28, x16]
    dmb ishld
    b L_tso_done_627
L_tso_ok_627:
    add x7, x28, x16
    ldapr w24, [x7]
L_tso_done_627:
    // 0x7f953: SUB R8L, [RSI+R13+0x20]
    mov x16, x23
    add x16, x16, x13
    add x16, x16, #32
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_628
    ldr w16, [x28, x16]
    dmb ishld
    b L_tso_done_628
L_tso_ok_628:
    add x7, x28, x16
    ldapr w16, [x7]
L_tso_done_628:
    subs w8, w8, w16
    // 0x7f958: SUB R8L, [RSI+R13+0x24]
    mov x16, x23
    add x16, x16, x13
    add x16, x16, #36
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_629
    ldr w16, [x28, x16]
    dmb ishld
    b L_tso_done_629
L_tso_ok_629:
    add x7, x28, x16
    ldapr w16, [x7]
L_tso_done_629:
    subs w8, w8, w16
    // 0x7f95d: MOVSXD RCX, R10L
    sxtw x21, w10
    // 0x7f960: LEA RAX, [RCX+2*RCX]
    mov x16, x21
    add x16, x16, x21, lsl #1
    mov x19, x16
    // 0x7f964: XOR ECX, ECX
    eor w21, w21, w21
    tst w21, w21
    // 0x7f966: SHL RAX, 0x4
    lsl x0, x19, #4
    ubfx x2, x19, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x19, x0
    // 0x7f96a: CMP [RSI+RAX+0x4], EDI
    mov x16, x23
    add x16, x16, x19
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_630
    ldr w17, [x28, x16]
    dmb ishld
    b L_tso_done_630
L_tso_ok_630:
    add x7, x28, x16
    ldapr w17, [x7]
L_tso_done_630:
    cmp w17, w24
    // 0x7f96e: JE .+112
    b.eq L_fn_0x7b330_loc_0x7f9e0

L_fn_0x7b330_loc_0x7f970:
    // 0x7f970: MOV RSI, [RBP+0xffffff58]
    mov x16, x25
    sub x16, x16, #168
    ldr x23, [x28, x16]
    // 0x7f977: MOV ECX, -0x1
    movz w21, #0xffff
    movk w21, #0xffff, lsl #16
    // 0x7f97c: CMP [RSI+RAX+0x8], EDI
    mov x16, x23
    add x16, x16, x19
    add x16, x16, #8
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_631
    ldr w17, [x28, x16]
    dmb ishld
    b L_tso_done_631
L_tso_ok_631:
    add x7, x28, x16
    ldapr w17, [x7]
L_tso_done_631:
    cmp w17, w24
    // 0x7f980: JE .+94
    b.eq L_fn_0x7b330_loc_0x7f9e0

L_fn_0x7b330_loc_0x7f982:
    // 0x7f982: MOV RSI, [RBP+0xffffff58]
    mov x16, x25
    sub x16, x16, #168
    ldr x23, [x28, x16]
    // 0x7f989: MOV ECX, -0x2
    movz w21, #0xfffe
    movk w21, #0xffff, lsl #16
    // 0x7f98e: CMP [RSI+RAX+0xc], EDI
    mov x16, x23
    add x16, x16, x19
    add x16, x16, #12
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_632
    ldr w17, [x28, x16]
    dmb ishld
    b L_tso_done_632
L_tso_ok_632:
    add x7, x28, x16
    ldapr w17, [x7]
L_tso_done_632:
    cmp w17, w24
    // 0x7f992: JE .+76
    b.eq L_fn_0x7b330_loc_0x7f9e0

L_fn_0x7b330_loc_0x7f994:
    // 0x7f994: MOV RSI, [RBP+0xffffff58]
    mov x16, x25
    sub x16, x16, #168
    ldr x23, [x28, x16]
    // 0x7f99b: MOV ECX, -0x3
    movz w21, #0xfffd
    movk w21, #0xffff, lsl #16
    // 0x7f9a0: CMP [RSI+RAX+0x10], EDI
    mov x16, x23
    add x16, x16, x19
    add x16, x16, #16
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_633
    ldr w17, [x28, x16]
    dmb ishld
    b L_tso_done_633
L_tso_ok_633:
    add x7, x28, x16
    ldapr w17, [x7]
L_tso_done_633:
    cmp w17, w24
    // 0x7f9a4: JE .+58
    b.eq L_fn_0x7b330_loc_0x7f9e0

L_fn_0x7b330_loc_0x7f9a6:
    // 0x7f9a6: MOV RSI, [RBP+0xffffff58]
    mov x16, x25
    sub x16, x16, #168
    ldr x23, [x28, x16]
    // 0x7f9ad: MOV ECX, -0x4
    movz w21, #0xfffc
    movk w21, #0xffff, lsl #16
    // 0x7f9b2: CMP [RSI+RAX+0x14], EDI
    mov x16, x23
    add x16, x16, x19
    add x16, x16, #20
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_634
    ldr w17, [x28, x16]
    dmb ishld
    b L_tso_done_634
L_tso_ok_634:
    add x7, x28, x16
    ldapr w17, [x7]
L_tso_done_634:
    cmp w17, w24
    // 0x7f9b6: JE .+40
    b.eq L_fn_0x7b330_loc_0x7f9e0

L_fn_0x7b330_loc_0x7f9b8:
    // 0x7f9b8: MOV RSI, [RBP+0xffffff58]
    mov x16, x25
    sub x16, x16, #168
    ldr x23, [x28, x16]
    // 0x7f9bf: MOV ECX, -0x5
    movz w21, #0xfffb
    movk w21, #0xffff, lsl #16
    // 0x7f9c4: CMP [RSI+RAX+0x18], EDI
    mov x16, x23
    add x16, x16, x19
    add x16, x16, #24
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_635
    ldr w17, [x28, x16]
    dmb ishld
    b L_tso_done_635
L_tso_ok_635:
    add x7, x28, x16
    ldapr w17, [x7]
L_tso_done_635:
    cmp w17, w24
    // 0x7f9c8: JE .+22
    b.eq L_fn_0x7b330_loc_0x7f9e0

L_fn_0x7b330_loc_0x7f9ca:
    // 0x7f9ca: MOV RSI, [RBP+0xffffff58]
    mov x16, x25
    sub x16, x16, #168
    ldr x23, [x28, x16]
    // 0x7f9d1: MOV ECX, -0x6
    movz w21, #0xfffa
    movk w21, #0xffff, lsl #16
    // 0x7f9d6: CMP [RSI+RAX+0x1c], EDI
    mov x16, x23
    add x16, x16, x19
    add x16, x16, #28
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_636
    ldr w17, [x28, x16]
    dmb ishld
    b L_tso_done_636
L_tso_ok_636:
    add x7, x28, x16
    ldapr w17, [x7]
L_tso_done_636:
    cmp w17, w24
    // 0x7f9da: JNE .+6
    b.ne L_fn_0x7b330_loc_0x7f9e2

L_fn_0x7b330_loc_0x7f9dc:
    // 0x7f9dc: NOP [RAX]
    nop

L_fn_0x7b330_loc_0x7f9e0:
    // 0x7f9e0: MOV EDI, ECX
    mov w24, w21

L_fn_0x7b330_loc_0x7f9e2:
    // 0x7f9e2: MOV RCX, [RBP+0xffffff58]
    mov x16, x25
    sub x16, x16, #168
    ldr x21, [x28, x16]
    // 0x7f9e9: LEA RBX, [RCX+R13+0x20]
    mov x16, x21
    add x16, x16, x13
    add x16, x16, #32
    mov x20, x16
    // 0x7f9ee: LEA R13, [RCX+RAX+0x4]
    mov x16, x21
    add x16, x16, x19
    add x16, x16, #4
    mov x13, x16
    // 0x7f9f3: LEA RCX, [R14+0x1]
    mov x16, x14
    add x16, x16, #1
    mov x21, x16
    // 0x7f9f7: CMP RCX, 0x1009
    movz x16, #0x1009
    cmp x21, x16
    // 0x7f9fe: MOV RAX, RCX
    mov x19, x21
    // 0x7fa01: MOV [RBP-0x40], RCX
    mov x16, x25
    sub x16, x16, #64
    str x21, [x28, x16]
    // 0x7fa05: JB .+74
    b.cc L_fn_0x7b330_loc_0x7fa51

L_fn_0x7b330_loc_0x7fa07:
    // 0x7fa07: MOV [RBP-0x70], EDI
    mov x16, x25
    sub x16, x16, #112
    str w24, [x28, x16]
    // 0x7fa0a: MOV ESI, 0x39
    mov w23, #0x39
    // 0x7fa0f: LEA RDI, [RIP+0x1c855aa]
    movz x16, #0x4fc0, lsl #0
    movk x16, #0x1d0, lsl #16
    mov x24, x16
    // 0x7fa16: LEA RDX, [RIP+0x1c855d8]
    movz x16, #0x4ff5, lsl #0
    movk x16, #0x1d0, lsl #16
    mov x22, x16
    // 0x7fa1d: LEA RCX, [RIP+0x1c855dd]
    movz x16, #0x5001, lsl #0
    movk x16, #0x1d0, lsl #16
    mov x21, x16
    // 0x7fa24: MOV R15L, R10L
    mov w15, w10
    // 0x7fa27: MOV [RBP+0xffffff78], R8L
    mov x16, x25
    sub x16, x16, #136
    str w8, [x28, x16]
    // 0x7fa2e: CALL .-98675
    sub x26, x26, #8
    movz x16, #0xfa33, lsl #0
    movk x16, #0x7, lsl #16
    str x16, [x28, x26]
    bl _fn_0x678c0
    // 0x7fa33: MOV EDI, [RBP-0x70]
    mov x16, x25
    sub x16, x16, #112
    ldr w24, [x28, x16]
    // 0x7fa36: MOV R8L, [RBP+0xffffff78]
    mov x16, x25
    sub x16, x16, #136
    ldr w8, [x28, x16]
    // 0x7fa3d: MOV R9, [RBP-0x80]
    mov x16, x25
    sub x16, x16, #128
    ldr x9, [x28, x16]
    // 0x7fa41: MOV RDX, [RBP+0xfffffec8]
    mov x16, x25
    sub x16, x16, #312
    ldr x22, [x28, x16]
    // 0x7fa48: MOV R10L, R15L
    mov w10, w15
    // 0x7fa4b: TEST EAX, EAX
    tst w19, w19
    // 0x7fa4d: JE .+2
    cfinv
    b.eq L_fn_0x7b330_loc_0x7fa51

L_fn_0x7b330_loc_0x7fa4f:
    // 0x7fa4f: INT 0x41
    // int 0x41: debugger break, no debugger attached

L_fn_0x7b330_loc_0x7fa51:
    // 0x7fa51: MOV EAX, [R13]
    mov x16, x13
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_637
    ldr w19, [x28, x16]
    dmb ishld
    b L_tso_done_637
L_tso_ok_637:
    add x7, x28, x16
    ldapr w19, [x7]
L_tso_done_637:
    // 0x7fa55: SHL R14, 0x4
    lsl x0, x14, #4
    ubfx x2, x14, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x14, x0
    // 0x7fa59: CMP R8L, R9L
    cmp w8, w9
    // 0x7fa5c: MOV [RDX+R14], EAX
    mov x16, x22
    add x16, x16, x14
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_638
    dmb ish
    str w19, [x28, x16]
    b L_tso_done_638
L_tso_ok_638:
    add x7, x28, x16
    stlr w19, [x7]
L_tso_done_638:
    // 0x7fa60: MOV EAX, [RBX+0x4]
    mov x16, x20
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_639
    ldr w19, [x28, x16]
    dmb ishld
    b L_tso_done_639
L_tso_ok_639:
    add x7, x28, x16
    ldapr w19, [x7]
L_tso_done_639:
    // 0x7fa63: MOV [RDX+R14+0x4], EAX
    mov x16, x22
    add x16, x16, x14
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_640
    dmb ish
    str w19, [x28, x16]
    b L_tso_done_640
L_tso_ok_640:
    add x7, x28, x16
    stlr w19, [x7]
L_tso_done_640:
    // 0x7fa68: MOV EAX, [RBX]
    mov x16, x20
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_641
    ldr w19, [x28, x16]
    dmb ishld
    b L_tso_done_641
L_tso_ok_641:
    add x7, x28, x16
    ldapr w19, [x7]
L_tso_done_641:
    // 0x7fa6a: MOV [RDX+R14+0x8], EAX
    mov x16, x22
    add x16, x16, x14
    add x16, x16, #8
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_642
    dmb ish
    str w19, [x28, x16]
    b L_tso_done_642
L_tso_ok_642:
    add x7, x28, x16
    stlr w19, [x7]
L_tso_done_642:
    // 0x7fa6f: MOV [RDX+R14+0xc], EDI
    mov x16, x22
    add x16, x16, x14
    add x16, x16, #12
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_643
    dmb ish
    str w24, [x28, x16]
    b L_tso_done_643
L_tso_ok_643:
    add x7, x28, x16
    stlr w24, [x7]
L_tso_done_643:
    // 0x7fa74: MOV R14, [RBP+0xffffff58]
    mov x16, x25
    sub x16, x16, #168
    ldr x14, [x28, x16]
    // 0x7fa7b: JNE .-513
    b.ne L_fn_0x7b330_loc_0x7f880

L_fn_0x7b330_loc_0x7fa81:
    // 0x7fa81: JMP .+607
    b L_fn_0x7b330_loc_0x7fce5

L_fn_0x7b330_loc_0x7fa90:
    // 0x7fa90: CMP [RBP-0x74], 0x7
    mov x16, x25
    sub x16, x16, #116
    ldr w17, [x28, x16]
    cmp w17, #7
    // 0x7fa94: JLE .+326
    b.le L_fn_0x7b330_loc_0x7fbe0

L_fn_0x7b330_loc_0x7fa9a:
    // 0x7fa9a: MOV RAX, [RBP-0x80]
    mov x16, x25
    sub x16, x16, #128
    ldr x19, [x28, x16]
    // 0x7fa9e: ADD R13L, -0x8
    movz w16, #0xfff8
    movk w16, #0xffff, lsl #16
    adds w13, w13, w16
    // 0x7faa2: MOV RDX, [RBP+0xfffffec8]
    mov x16, x25
    sub x16, x16, #312
    ldr x22, [x28, x16]
    // 0x7faa9: CMP R13L, EAX
    cmp w13, w19
    // 0x7faac: CMOVL R13L, EAX
    csel w13, w19, w13, lt
    // 0x7fab0: CMP R13L, [RBP+0xfffffea8]
    mov x16, x25
    sub x16, x16, #344
    ldr w16, [x28, x16]
    cmp w13, w16
    // 0x7fab7: JGE .+487
    b.ge L_fn_0x7b330_loc_0x7fca4

L_fn_0x7b330_loc_0x7fabd:
    // 0x7fabd: MOVSXD R15, R13L
    sxtw x15, w13
    // 0x7fac0: IMUL R13L, R8L
    smull x0, w13, w8
    cmp x0, w0, sxtw
    cset w2, ne
    mov w13, w0
    orr w2, w2, w2, lsl #1
    rmif x2, #0, #3
    // 0x7fac4: DATA16 DATA16 CS NOP [RAX+RAX]
    nop
    cfinv

L_fn_0x7b330_loc_0x7fad0:
    // 0x7fad0: MOV RAX, [RBP+0xfffffea8]
    mov x16, x25
    sub x16, x16, #344
    ldr x19, [x28, x16]
    // 0x7fad7: MOV RCX, [RBP+0xffffff58]
    mov x16, x25
    sub x16, x16, #168
    ldr x21, [x28, x16]
    // 0x7fade: XOR EBX, EBX
    eor w20, w20, w20
    tst w20, w20
    // 0x7fae0: MOV [RBP+0xffffff50], R13
    mov x16, x25
    sub x16, x16, #176
    str x13, [x28, x16]
    // 0x7fae7: SUB EAX, R15L
    subs w19, w19, w15
    // 0x7faea: MOV [RBP-0x70], EAX
    mov x16, x25
    sub x16, x16, #112
    str w19, [x28, x16]
    // 0x7faed: NOP [RAX]
    nop

L_fn_0x7b330_loc_0x7faf0:
    // 0x7faf0: LEA RSI, [R13+RBX]
    mov x16, x13
    add x16, x16, x20
    mov x23, x16
    // 0x7faf5: MOVSXD RAX, ESI
    sxtw x19, w23
    // 0x7faf8: LEA RAX, [RAX+2*RAX]
    mov x16, x19
    add x16, x16, x19, lsl #1
    mov x19, x16
    // 0x7fafc: SHL RAX, 0x4
    lsl x0, x19, #4
    ubfx x2, x19, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x19, x0
    // 0x7fb00: MOV R14L, [RCX+RAX]
    mov x16, x21
    add x16, x16, x19
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_644
    ldr w14, [x28, x16]
    dmb ishld
    b L_tso_done_644
L_tso_ok_644:
    add x7, x28, x16
    ldapr w14, [x7]
L_tso_done_644:
    // 0x7fb04: CMP R14L, 0x7fffffff
    movz w16, #0xffff
    movk w16, #0x7fff, lsl #16
    cmp w14, w16
    // 0x7fb0b: JE .+163
    b.eq L_fn_0x7b330_loc_0x7fbb4

L_fn_0x7b330_loc_0x7fb11:
    // 0x7fb11: MOVSXD RCX, [RCX+RAX+0x4]
    mov x16, x21
    add x16, x16, x19
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_645
    ldrsw x21, [x28, x16]
    dmb ishld
    b L_tso_done_645
L_tso_ok_645:
    add x7, x28, x16
    ldapr w21, [x7]
    sxtw x21, w21
L_tso_done_645:
    // 0x7fb16: CMP [RBP+0xfffffb98], RBX
    mov x16, x25
    sub x16, x16, #1128
    ldr x17, [x28, x16]
    cmp x17, x20
    // 0x7fb1d: JNE .+33
    b.ne L_fn_0x7b330_loc_0x7fb40

L_fn_0x7b330_loc_0x7fb1f:
    // 0x7fb1f: MOV RAX, [RBP+0xfffffef0]
    mov x16, x25
    sub x16, x16, #272
    ldr x19, [x28, x16]
    // 0x7fb26: MOV R9L, [RAX+4*R15]
    mov x16, x19
    add x16, x16, x15, lsl #2
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_646
    ldr w9, [x28, x16]
    dmb ishld
    b L_tso_done_646
L_tso_ok_646:
    add x7, x28, x16
    ldapr w9, [x7]
L_tso_done_646:
    // 0x7fb2a: MOV R13L, R15L
    mov w13, w15
    // 0x7fb2d: SUB R13L, R9L
    subs w13, w13, w9
    // 0x7fb30: CMP R13L, [RBP-0x80]
    mov x16, x25
    sub x16, x16, #128
    ldr w16, [x28, x16]
    cmp w13, w16
    // 0x7fb34: JGE .+25
    b.ge L_fn_0x7b330_loc_0x7fb4f

L_fn_0x7b330_loc_0x7fb36:
    // 0x7fb36: JMP .+110
    b L_fn_0x7b330_loc_0x7fba6

L_fn_0x7b330_loc_0x7fb40:
    // 0x7fb40: MOV R9L, EBX
    mov w9, w20
    // 0x7fb43: MOV R13L, R15L
    mov w13, w15
    // 0x7fb46: SUB R13L, R9L
    subs w13, w13, w9
    // 0x7fb49: CMP R13L, [RBP-0x80]
    mov x16, x25
    sub x16, x16, #128
    ldr w16, [x28, x16]
    cmp w13, w16
    // 0x7fb4d: JL .+87
    b.lt L_fn_0x7b330_loc_0x7fba6

L_fn_0x7b330_loc_0x7fb4f:
    // 0x7fb4f: MOV EDX, [RBP-0x70]
    mov x16, x25
    sub x16, x16, #112
    ldr w22, [x28, x16]
    // 0x7fb52: MOV [RBP+0xffffff78], RSI
    mov x16, x25
    sub x16, x16, #136
    str x23, [x28, x16]
    // 0x7fb59: MOV RDI, R12
    mov x24, x12
    // 0x7fb5c: MOV RSI, R15
    mov x23, x15
    // 0x7fb5f: MOV R8, R11
    mov x8, x11
    // 0x7fb62: MOV [RBP-0x40], R10L
    mov x16, x25
    sub x16, x16, #64
    str w10, [x28, x16]
    // 0x7fb66: CALL .+46821
    sub x26, x26, #8
    movz x16, #0xfb6b, lsl #0
    movk x16, #0x7, lsl #16
    str x16, [x28, x26]
    bl _fn_0x8b250
    // 0x7fb6b: MOV ECX, [RBP+0xfffffe88]
    mov x16, x25
    sub x16, x16, #376
    ldr w21, [x28, x16]
    // 0x7fb71: ADD EAX, R14L
    adds w19, w19, w14
    // 0x7fb74: MOV R10L, [RBP-0x40]
    mov x16, x25
    sub x16, x16, #64
    ldr w10, [x28, x16]
    // 0x7fb78: MOV R11, [RBP-0x48]
    mov x16, x25
    sub x16, x16, #72
    ldr x11, [x28, x16]
    // 0x7fb7c: MOV RDX, [RBP+0xfffffec8]
    mov x16, x25
    sub x16, x16, #312
    ldr x22, [x28, x16]
    // 0x7fb83: CMP EAX, ECX
    cmp w19, w21
    // 0x7fb85: CMOVLE ECX, EAX
    csel w21, w19, w21, le
    // 0x7fb88: CMOVL R10L, [RBP+0xffffff78]
    mov x16, x25
    sub x16, x16, #136
    ldr w16, [x28, x16]
    csel w10, w16, w10, lt
    // 0x7fb90: MOV [RBP+0xfffffe88], ECX
    mov x16, x25
    sub x16, x16, #376
    str w21, [x28, x16]
    // 0x7fb96: MOV ECX, [RBP+0xffffff64]
    mov x16, x25
    sub x16, x16, #156
    ldr w21, [x28, x16]
    // 0x7fb9c: CMOVL ECX, R13L
    csel w21, w13, w21, lt
    // 0x7fba0: MOV [RBP+0xffffff64], ECX
    mov x16, x25
    sub x16, x16, #156
    str w21, [x28, x16]

L_fn_0x7b330_loc_0x7fba6:
    // 0x7fba6: MOV RCX, [RBP+0xffffff58]
    mov x16, x25
    sub x16, x16, #168
    ldr x21, [x28, x16]
    // 0x7fbad: MOV R13, [RBP+0xffffff50]
    mov x16, x25
    sub x16, x16, #176
    ldr x13, [x28, x16]

L_fn_0x7b330_loc_0x7fbb4:
    // 0x7fbb4: INC RBX
    cset w2, cs
    adds x20, x20, #1
    rmif x2, #63, #2
    // 0x7fbb7: CMP RBX, [RBP-0x38]
    mov x16, x25
    sub x16, x16, #56
    ldr x16, [x28, x16]
    cmp x20, x16
    // 0x7fbbb: JB .-209
    b.cc L_fn_0x7b330_loc_0x7faf0

L_fn_0x7b330_loc_0x7fbc1:
    // 0x7fbc1: INC R15
    cset w2, cs
    adds x15, x15, #1
    rmif x2, #63, #2
    // 0x7fbc4: ADD R13, [RBP-0x38]
    mov x16, x25
    sub x16, x16, #56
    ldr x16, [x28, x16]
    adds x13, x13, x16
    // 0x7fbc8: CMP R15, [RBP+0xfffffe60]
    mov x16, x25
    sub x16, x16, #416
    ldr x16, [x28, x16]
    cmp x15, x16
    // 0x7fbcf: JL .-261
    b.lt L_fn_0x7b330_loc_0x7fad0

L_fn_0x7b330_loc_0x7fbd5:
    // 0x7fbd5: JMP .+202
    b L_fn_0x7b330_loc_0x7fca4

L_fn_0x7b330_loc_0x7fbe0:
    // 0x7fbe0: MOV ECX, [RBP+0xffffff6c]
    mov x16, x25
    sub x16, x16, #148
    ldr w21, [x28, x16]
    // 0x7fbe6: MOV RAX, [RBP-0x80]
    mov x16, x25
    sub x16, x16, #128
    ldr x19, [x28, x16]
    // 0x7fbea: MOV RDX, [RBP+0xfffffec8]
    mov x16, x25
    sub x16, x16, #312
    ldr x22, [x28, x16]
    // 0x7fbf1: ADD ECX, -0x8
    movz w16, #0xfff8
    movk w16, #0xffff, lsl #16
    adds w21, w21, w16
    // 0x7fbf4: CMP ECX, EAX
    cmp w21, w19
    // 0x7fbf6: CMOVL ECX, EAX
    csel w21, w19, w21, lt
    // 0x7fbf9: MOV RAX, [RBP+0xfffffea8]
    mov x16, x25
    sub x16, x16, #344
    ldr x19, [x28, x16]
    // 0x7fc00: CMP ECX, EAX
    cmp w21, w19
    // 0x7fc02: JGE .+149
    b.ge L_fn_0x7b330_loc_0x7fc9d

L_fn_0x7b330_loc_0x7fc08:
    // 0x7fc08: MOVSXD R14, ECX
    sxtw x14, w21
    // 0x7fc0b: MOV R10L, [RBP+0xffffff64]
    mov x16, x25
    sub x16, x16, #156
    ldr w10, [x28, x16]
    // 0x7fc12: SUB EAX, ECX
    subs w19, w19, w21
    // 0x7fc14: LEA RBX, [R14+2*R14]
    mov x16, x14
    add x16, x16, x14, lsl #1
    mov x20, x16
    // 0x7fc18: SHL RBX, 0x4
    lsl x0, x20, #4
    ubfx x2, x20, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x20, x0
    // 0x7fc1c: ADD RBX, [RBP+0xfffffb58]
    mov x16, x25
    sub x16, x16, #1192
    ldr x16, [x28, x16]
    adds x20, x20, x16
    // 0x7fc23: DATA16 DATA16 DATA16 CS NOP [RAX+RAX]
    nop
    cfinv

L_fn_0x7b330_loc_0x7fc30:
    // 0x7fc30: MOV R13L, [RBX-0x4]
    mov x16, x20
    sub x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_647
    ldr w13, [x28, x16]
    dmb ishld
    b L_tso_done_647
L_tso_ok_647:
    add x7, x28, x16
    ldapr w13, [x7]
L_tso_done_647:
    // 0x7fc34: CMP R13L, 0x7fffffff
    movz w16, #0xffff
    movk w16, #0x7fff, lsl #16
    cmp w13, w16
    // 0x7fc3b: JE .+69
    b.eq L_fn_0x7b330_loc_0x7fc82

L_fn_0x7b330_loc_0x7fc3d:
    // 0x7fc3d: MOVSXD RCX, [RBX]
    mov x16, x20
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_648
    ldrsw x21, [x28, x16]
    dmb ishld
    b L_tso_done_648
L_tso_ok_648:
    add x7, x28, x16
    ldapr w21, [x7]
    sxtw x21, w21
L_tso_done_648:
    // 0x7fc40: MOV RDI, R12
    mov x24, x12
    // 0x7fc43: MOV RSI, R14
    mov x23, x14
    // 0x7fc46: MOV EDX, EAX
    mov w22, w19
    // 0x7fc48: MOV R8, R11
    mov x8, x11
    // 0x7fc4b: XOR R9L, R9L
    eor w9, w9, w9
    tst w9, w9
    // 0x7fc4e: MOV R15L, R10L
    mov w15, w10
    // 0x7fc51: MOV [RBP-0x40], EAX
    mov x16, x25
    sub x16, x16, #64
    str w19, [x28, x16]
    // 0x7fc54: CALL .+46583
    sub x26, x26, #8
    movz x16, #0xfc59, lsl #0
    movk x16, #0x7, lsl #16
    str x16, [x28, x26]
    bl _fn_0x8b250
    // 0x7fc59: MOV ECX, [RBP+0xfffffe88]
    mov x16, x25
    sub x16, x16, #376
    ldr w21, [x28, x16]
    // 0x7fc5f: ADD EAX, R13L
    adds w19, w19, w13
    // 0x7fc62: MOV R11, [RBP-0x48]
    mov x16, x25
    sub x16, x16, #72
    ldr x11, [x28, x16]
    // 0x7fc66: MOV RDX, [RBP+0xfffffec8]
    mov x16, x25
    sub x16, x16, #312
    ldr x22, [x28, x16]
    // 0x7fc6d: MOV R10L, R15L
    mov w10, w15
    // 0x7fc70: CMP EAX, ECX
    cmp w19, w21
    // 0x7fc72: CMOVLE ECX, EAX
    csel w21, w19, w21, le
    // 0x7fc75: MOV EAX, [RBP-0x40]
    mov x16, x25
    sub x16, x16, #64
    ldr w19, [x28, x16]
    // 0x7fc78: CMOVL R10L, R14L
    csel w10, w14, w10, lt
    // 0x7fc7c: MOV [RBP+0xfffffe88], ECX
    mov x16, x25
    sub x16, x16, #376
    str w21, [x28, x16]

L_fn_0x7b330_loc_0x7fc82:
    // 0x7fc82: INC R14
    cset w2, cs
    adds x14, x14, #1
    rmif x2, #63, #2
    // 0x7fc85: ADD RBX, 0x30
    adds x20, x20, #48
    // 0x7fc89: DEC EAX
    cset w2, cs
    subs w19, w19, #1
    rmif x2, #63, #2
    // 0x7fc8b: CMP R14, [RBP+0xfffffe60]
    mov x16, x25
    sub x16, x16, #416
    ldr x16, [x28, x16]
    cmp x14, x16
    // 0x7fc92: MOV [RBP+0xffffff64], R10L
    mov x16, x25
    sub x16, x16, #156
    str w10, [x28, x16]
    // 0x7fc99: JL .-107
    b.lt L_fn_0x7b330_loc_0x7fc30

L_fn_0x7b330_loc_0x7fc9b:
    // 0x7fc9b: JMP .+7
    b L_fn_0x7b330_loc_0x7fca4

L_fn_0x7b330_loc_0x7fc9d:
    // 0x7fc9d: MOV R10L, [RBP+0xffffff64]
    mov x16, x25
    sub x16, x16, #156
    ldr w10, [x28, x16]

L_fn_0x7b330_loc_0x7fca4:
    // 0x7fca4: MOV R14, [RBP+0xffffff58]
    mov x16, x25
    sub x16, x16, #168
    ldr x14, [x28, x16]
    // 0x7fcab: MOVSXD RAX, R10L
    sxtw x19, w10
    // 0x7fcae: MOV ECX, [RBP+0xffffff64]
    mov x16, x25
    sub x16, x16, #156
    ldr w21, [x28, x16]
    // 0x7fcb4: LEA RAX, [RAX+2*RAX]
    mov x16, x19
    add x16, x16, x19, lsl #1
    mov x19, x16
    // 0x7fcb8: SHL RAX, 0x4
    lsl x0, x19, #4
    ubfx x2, x19, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x19, x0
    // 0x7fcbc: MOV EAX, [R14+RAX+0x4]
    mov x16, x14
    add x16, x16, x19
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_649
    ldr w19, [x28, x16]
    dmb ishld
    b L_tso_done_649
L_tso_ok_649:
    add x7, x28, x16
    ldapr w19, [x7]
L_tso_done_649:
    // 0x7fcc1: MOV R13L, ECX
    mov w13, w21
    // 0x7fcc4: MOV [RBP+0xfffffbb0], RAX
    mov x16, x25
    sub x16, x16, #1104
    str x19, [x28, x16]
    // 0x7fccb: MOV R9, [RBP-0x80]
    mov x16, x25
    sub x16, x16, #128
    ldr x9, [x28, x16]
    // 0x7fccf: MOV [RBP+0xffffff50], R13
    mov x16, x25
    sub x16, x16, #176
    str x13, [x28, x16]
    // 0x7fcd6: CMP R13L, R9L
    cmp w13, w9
    // 0x7fcd9: JNE .-1133
    b.ne L_fn_0x7b330_loc_0x7f872

L_fn_0x7b330_loc_0x7fcdf:
    // 0x7fcdf: XOR EAX, EAX
    eor w19, w19, w19
    tst w19, w19
    // 0x7fce1: MOV [RBP-0x40], RAX
    mov x16, x25
    sub x16, x16, #64
    str x19, [x28, x16]
    cfinv

L_fn_0x7b330_loc_0x7fce5:
    // 0x7fce5: MOV RAX, [RBP-0x40]
    mov x16, x25
    sub x16, x16, #64
    ldr x19, [x28, x16]
    // 0x7fce9: SHL RAX, 0x4
    lsl x0, x19, #4
    ubfx x2, x19, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x19, x0
    // 0x7fced: LEA RCX, [RDX+RAX]
    mov x16, x22
    add x16, x16, x19
    mov x21, x16
    // 0x7fcf1: LEA RAX, [RDX+RAX-0x10]
    mov x16, x22
    add x16, x16, x19
    sub x16, x16, #16
    mov x19, x16
    // 0x7fcf6: CMP RAX, RDX
    cmp x19, x22
    // 0x7fcf9: JBE .+68
    b.ls L_fn_0x7b330_loc_0x7fd3f

L_fn_0x7b330_loc_0x7fcfb:
    // 0x7fcfb: MOV RSI, [RBP+0xfffffb48]
    mov x16, x25
    sub x16, x16, #1208
    ldr x23, [x28, x16]
    // 0x7fd02: DATA16 DATA16 DATA16 DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7fd10:
    // 0x7fd10: Prefix(0xc5) Prefix(0xf8) VMOVUPS X0, [RSI-0x10]
    mov x16, x23
    sub x16, x16, #16
    ldr q0, [x28, x16]
    movi v16.16b, #0
    // 0x7fd15: Prefix(0xc5) Prefix(0xf8) VMOVUPS [RBP-0x6b0], X0
    mov x16, x25
    sub x16, x16, #1712
    str q0, [x28, x16]
    // 0x7fd1d: Prefix(0xc5) Prefix(0xf8) VMOVUPS X0, [RAX]
    mov x16, x19
    ldr q0, [x28, x16]
    movi v16.16b, #0
    // 0x7fd21: Prefix(0xc5) Prefix(0xf8) VMOVUPS [RSI-0x10], X0
    mov x16, x23
    sub x16, x16, #16
    str q0, [x28, x16]
    // 0x7fd26: Prefix(0xc5) Prefix(0xf8) VMOVUPS X0, [RBP-0x6b0]
    mov x16, x25
    sub x16, x16, #1712
    ldr q0, [x28, x16]
    movi v16.16b, #0
    // 0x7fd2e: Prefix(0xc5) Prefix(0xf8) VMOVUPS [RAX], X0
    mov x16, x19
    str q0, [x28, x16]
    // 0x7fd32: ADD RAX, -0x10
    movz x16, #0xfff0, lsl #0
    movk x16, #0xffff, lsl #16
    movk x16, #0xffff, lsl #32
    movk x16, #0xffff, lsl #48
    adds x19, x19, x16
    // 0x7fd36: CMP RAX, RSI
    cmp x19, x23
    // 0x7fd39: LEA RSI, [RSI+0x10]
    mov x16, x23
    add x16, x16, #16
    mov x23, x16
    // 0x7fd3d: JA .-47
    b.hi L_fn_0x7b330_loc_0x7fd10

L_fn_0x7b330_loc_0x7fd3f:
    // 0x7fd3f: MOV RSI, [RBP+0xfffffdb0]
    mov x16, x25
    sub x16, x16, #592
    ldr x23, [x28, x16]
    // 0x7fd46: LEA RDI, [RBP+0xfffffda0]
    mov x16, x25
    sub x16, x16, #608
    mov x24, x16
    // 0x7fd4d: SHL RSI, 0x4
    lsl x0, x23, #4
    ubfx x2, x23, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x23, x0
    // 0x7fd51: SAR RSI, 0x4
    asr x0, x23, #4
    ubfx x2, x23, #3, #1
    mov x3, #0
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x23, x0
    // 0x7fd55: CALL .+61158
    sub x26, x26, #8
    movz x16, #0xfd5a, lsl #0
    movk x16, #0x7, lsl #16
    str x16, [x28, x26]
    bl _fn_0x8ec40
    // 0x7fd5a: MOV R13, [RBP+0xffffff50]
    mov x16, x25
    sub x16, x16, #176
    ldr x13, [x28, x16]
    // 0x7fd61: CMP R13L, [RBP+0xffffff64]
    mov x16, x25
    sub x16, x16, #156
    ldr w16, [x28, x16]
    cmp w13, w16
    // 0x7fd68: JE .+3986
    b.eq L_fn_0x7b330_loc_0x80d00

L_fn_0x7b330_loc_0x7fd6e:
    // 0x7fd6e: MOV RDI, [RBP+0xfffff9c8]
    mov x16, x25
    sub x16, x16, #1592
    ldr x24, [x28, x16]
    // 0x7fd75: MOV ESI, 0x100
    mov w23, #0x100
    // 0x7fd7a: CALL .+524977
    sub x26, x26, #8
    movz x16, #0xfd7f, lsl #0
    movk x16, #0x7, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x7fd7f: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x7fd83: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x7fd88: JB .+46
    b.cc L_fn_0x7b330_loc_0x7fdb8

L_fn_0x7b330_loc_0x7fd8a:
    // 0x7fd8a: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x7fd91: DATA16 DATA16 DATA16 DATA16 DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7fda0:
    // 0x7fda0: MOV ECX, [RDX+RAX+0x404]
    mov x16, x22
    add x16, x16, x19
    add x16, x16, #1028
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_650
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_650
L_tso_ok_650:
    add x7, x28, x16
    ldapr w21, [x7]
L_tso_done_650:
    // 0x7fda7: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7fda9: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x7fdab: MOV [RDX+RAX+0x404], ECX
    mov x16, x22
    add x16, x16, x19
    add x16, x16, #1028
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_651
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_651
L_tso_ok_651:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_651:
    // 0x7fdb2: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x7fdb6: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x7fda0

L_fn_0x7b330_loc_0x7fdb8:
    // 0x7fdb8: MOV RDI, [RBP+0xfffff9d0]
    mov x16, x25
    sub x16, x16, #1584
    ldr x24, [x28, x16]
    // 0x7fdbf: MOV ESI, 0x100
    mov w23, #0x100
    // 0x7fdc4: CALL .+524903
    sub x26, x26, #8
    movz x16, #0xfdc9, lsl #0
    movk x16, #0x7, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x7fdc9: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x7fdcd: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x7fdd2: JB .+36
    b.cc L_fn_0x7b330_loc_0x7fdf8

L_fn_0x7b330_loc_0x7fdd4:
    // 0x7fdd4: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x7fddb: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7fde0:
    // 0x7fde0: MOV ECX, [RDX+RAX+0x804]
    mov x16, x22
    add x16, x16, x19
    add x16, x16, #2052
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_652
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_652
L_tso_ok_652:
    add x7, x28, x16
    ldapr w21, [x7]
L_tso_done_652:
    // 0x7fde7: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7fde9: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x7fdeb: MOV [RDX+RAX+0x804], ECX
    mov x16, x22
    add x16, x16, x19
    add x16, x16, #2052
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_653
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_653
L_tso_ok_653:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_653:
    // 0x7fdf2: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x7fdf6: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x7fde0

L_fn_0x7b330_loc_0x7fdf8:
    // 0x7fdf8: MOV RDI, [RBP+0xfffff9d8]
    mov x16, x25
    sub x16, x16, #1576
    ldr x24, [x28, x16]
    // 0x7fdff: MOV ESI, 0x100
    mov w23, #0x100
    // 0x7fe04: CALL .+524839
    sub x26, x26, #8
    movz x16, #0xfe09, lsl #0
    movk x16, #0x7, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x7fe09: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x7fe0d: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x7fe12: JB .+36
    b.cc L_fn_0x7b330_loc_0x7fe38

L_fn_0x7b330_loc_0x7fe14:
    // 0x7fe14: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x7fe1b: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7fe20:
    // 0x7fe20: MOV ECX, [RDX+RAX+0xc04]
    mov x16, x22
    add x16, x16, x19
    add x16, x16, #3076
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_654
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_654
L_tso_ok_654:
    add x7, x28, x16
    ldapr w21, [x7]
L_tso_done_654:
    // 0x7fe27: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7fe29: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x7fe2b: MOV [RDX+RAX+0xc04], ECX
    mov x16, x22
    add x16, x16, x19
    add x16, x16, #3076
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_655
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_655
L_tso_ok_655:
    add x7, x28, x16
    stlr w21, [x7]
L_tso_done_655:
    // 0x7fe32: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x7fe36: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x7fe20

L_fn_0x7b330_loc_0x7fe38:
    // 0x7fe38: MOV RDI, [RBP+0xfffff9e0]
    mov x16, x25
    sub x16, x16, #1568
    ldr x24, [x28, x16]
    // 0x7fe3f: MOV ESI, 0x100
    mov w23, #0x100
    // 0x7fe44: CALL .+524775
    sub x26, x26, #8
    movz x16, #0xfe49, lsl #0
    movk x16, #0x7, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x7fe49: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x7fe4d: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x7fe52: JB .+36
    b.cc L_fn_0x7b330_loc_0x7fe78

L_fn_0x7b330_loc_0x7fe54:
    // 0x7fe54: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x7fe5b: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7fe60:
    // 0x7fe60: MOV ECX, [RDX+RAX+0x1004]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x1004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_656
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_656
L_tso_ok_656:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_656:
    // 0x7fe67: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7fe69: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x7fe6b: MOV [RDX+RAX+0x1004], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x1004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_657
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_657
L_tso_ok_657:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_657:
    // 0x7fe72: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x7fe76: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x7fe60

L_fn_0x7b330_loc_0x7fe78:
    // 0x7fe78: MOV RDI, [RBP+0xfffff9e8]
    mov x16, x25
    sub x16, x16, #1560
    ldr x24, [x28, x16]
    // 0x7fe7f: MOV ESI, 0x100
    mov w23, #0x100
    // 0x7fe84: CALL .+524711
    sub x26, x26, #8
    movz x16, #0xfe89, lsl #0
    movk x16, #0x7, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x7fe89: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x7fe8d: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x7fe92: JB .+36
    b.cc L_fn_0x7b330_loc_0x7feb8

L_fn_0x7b330_loc_0x7fe94:
    // 0x7fe94: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x7fe9b: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7fea0:
    // 0x7fea0: MOV ECX, [RDX+RAX+0x1404]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x1404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_658
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_658
L_tso_ok_658:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_658:
    // 0x7fea7: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7fea9: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x7feab: MOV [RDX+RAX+0x1404], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x1404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_659
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_659
L_tso_ok_659:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_659:
    // 0x7feb2: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x7feb6: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x7fea0

L_fn_0x7b330_loc_0x7feb8:
    // 0x7feb8: MOV RDI, [RBP+0xfffff9f0]
    mov x16, x25
    sub x16, x16, #1552
    ldr x24, [x28, x16]
    // 0x7febf: MOV ESI, 0x100
    mov w23, #0x100
    // 0x7fec4: CALL .+524647
    sub x26, x26, #8
    movz x16, #0xfec9, lsl #0
    movk x16, #0x7, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x7fec9: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x7fecd: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x7fed2: JB .+36
    b.cc L_fn_0x7b330_loc_0x7fef8

L_fn_0x7b330_loc_0x7fed4:
    // 0x7fed4: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x7fedb: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7fee0:
    // 0x7fee0: MOV ECX, [RDX+RAX+0x1804]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x1804
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_660
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_660
L_tso_ok_660:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_660:
    // 0x7fee7: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7fee9: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x7feeb: MOV [RDX+RAX+0x1804], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x1804
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_661
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_661
L_tso_ok_661:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_661:
    // 0x7fef2: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x7fef6: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x7fee0

L_fn_0x7b330_loc_0x7fef8:
    // 0x7fef8: MOV RDI, [RBP+0xfffff9f8]
    mov x16, x25
    sub x16, x16, #1544
    ldr x24, [x28, x16]
    // 0x7feff: MOV ESI, 0x100
    mov w23, #0x100
    // 0x7ff04: CALL .+524583
    sub x26, x26, #8
    movz x16, #0xff09, lsl #0
    movk x16, #0x7, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x7ff09: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x7ff0d: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x7ff12: JB .+36
    b.cc L_fn_0x7b330_loc_0x7ff38

L_fn_0x7b330_loc_0x7ff14:
    // 0x7ff14: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x7ff1b: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7ff20:
    // 0x7ff20: MOV ECX, [RDX+RAX+0x1c04]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x1c04
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_662
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_662
L_tso_ok_662:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_662:
    // 0x7ff27: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7ff29: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x7ff2b: MOV [RDX+RAX+0x1c04], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x1c04
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_663
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_663
L_tso_ok_663:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_663:
    // 0x7ff32: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x7ff36: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x7ff20

L_fn_0x7b330_loc_0x7ff38:
    // 0x7ff38: MOV RDI, [RBP+0xfffffa00]
    mov x16, x25
    sub x16, x16, #1536
    ldr x24, [x28, x16]
    // 0x7ff3f: MOV ESI, 0x100
    mov w23, #0x100
    // 0x7ff44: CALL .+524519
    sub x26, x26, #8
    movz x16, #0xff49, lsl #0
    movk x16, #0x7, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x7ff49: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x7ff4d: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x7ff52: JB .+36
    b.cc L_fn_0x7b330_loc_0x7ff78

L_fn_0x7b330_loc_0x7ff54:
    // 0x7ff54: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x7ff5b: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7ff60:
    // 0x7ff60: MOV ECX, [RDX+RAX+0x2004]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x2004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_664
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_664
L_tso_ok_664:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_664:
    // 0x7ff67: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7ff69: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x7ff6b: MOV [RDX+RAX+0x2004], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x2004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_665
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_665
L_tso_ok_665:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_665:
    // 0x7ff72: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x7ff76: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x7ff60

L_fn_0x7b330_loc_0x7ff78:
    // 0x7ff78: MOV RDI, [RBP+0xfffffa08]
    mov x16, x25
    sub x16, x16, #1528
    ldr x24, [x28, x16]
    // 0x7ff7f: MOV ESI, 0x100
    mov w23, #0x100
    // 0x7ff84: CALL .+524455
    sub x26, x26, #8
    movz x16, #0xff89, lsl #0
    movk x16, #0x7, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x7ff89: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x7ff8d: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x7ff92: JB .+36
    b.cc L_fn_0x7b330_loc_0x7ffb8

L_fn_0x7b330_loc_0x7ff94:
    // 0x7ff94: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x7ff9b: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7ffa0:
    // 0x7ffa0: MOV ECX, [RDX+RAX+0x2404]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x2404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_666
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_666
L_tso_ok_666:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_666:
    // 0x7ffa7: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7ffa9: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x7ffab: MOV [RDX+RAX+0x2404], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x2404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_667
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_667
L_tso_ok_667:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_667:
    // 0x7ffb2: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x7ffb6: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x7ffa0

L_fn_0x7b330_loc_0x7ffb8:
    // 0x7ffb8: MOV RDI, [RBP+0xfffffa10]
    mov x16, x25
    sub x16, x16, #1520
    ldr x24, [x28, x16]
    // 0x7ffbf: MOV ESI, 0x100
    mov w23, #0x100
    // 0x7ffc4: CALL .+524391
    sub x26, x26, #8
    movz x16, #0xffc9, lsl #0
    movk x16, #0x7, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x7ffc9: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x7ffcd: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x7ffd2: JB .+36
    b.cc L_fn_0x7b330_loc_0x7fff8

L_fn_0x7b330_loc_0x7ffd4:
    // 0x7ffd4: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x7ffdb: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x7ffe0:
    // 0x7ffe0: MOV ECX, [RDX+RAX+0x2804]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x2804
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_668
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_668
L_tso_ok_668:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_668:
    // 0x7ffe7: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x7ffe9: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x7ffeb: MOV [RDX+RAX+0x2804], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x2804
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_669
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_669
L_tso_ok_669:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_669:
    // 0x7fff2: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x7fff6: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x7ffe0

L_fn_0x7b330_loc_0x7fff8:
    // 0x7fff8: MOV RDI, [RBP+0xfffffa18]
    mov x16, x25
    sub x16, x16, #1512
    ldr x24, [x28, x16]
    // 0x7ffff: MOV ESI, 0x100
    mov w23, #0x100
    // 0x80004: CALL .+524327
    sub x26, x26, #8
    movz x16, #0x9, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x80009: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x8000d: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x80012: JB .+36
    b.cc L_fn_0x7b330_loc_0x80038

L_fn_0x7b330_loc_0x80014:
    // 0x80014: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x8001b: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x80020:
    // 0x80020: MOV ECX, [RDX+RAX+0x2c04]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x2c04
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_670
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_670
L_tso_ok_670:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_670:
    // 0x80027: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x80029: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x8002b: MOV [RDX+RAX+0x2c04], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x2c04
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_671
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_671
L_tso_ok_671:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_671:
    // 0x80032: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x80036: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x80020

L_fn_0x7b330_loc_0x80038:
    // 0x80038: MOV RDI, [RBP+0xfffffa20]
    mov x16, x25
    sub x16, x16, #1504
    ldr x24, [x28, x16]
    // 0x8003f: MOV ESI, 0x100
    mov w23, #0x100
    // 0x80044: CALL .+524263
    sub x26, x26, #8
    movz x16, #0x49, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x80049: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x8004d: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x80052: JB .+36
    b.cc L_fn_0x7b330_loc_0x80078

L_fn_0x7b330_loc_0x80054:
    // 0x80054: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x8005b: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x80060:
    // 0x80060: MOV ECX, [RDX+RAX+0x3004]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x3004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_672
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_672
L_tso_ok_672:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_672:
    // 0x80067: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x80069: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x8006b: MOV [RDX+RAX+0x3004], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x3004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_673
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_673
L_tso_ok_673:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_673:
    // 0x80072: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x80076: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x80060

L_fn_0x7b330_loc_0x80078:
    // 0x80078: MOV RDI, [RBP+0xfffffa28]
    mov x16, x25
    sub x16, x16, #1496
    ldr x24, [x28, x16]
    // 0x8007f: MOV ESI, 0x100
    mov w23, #0x100
    // 0x80084: CALL .+524199
    sub x26, x26, #8
    movz x16, #0x89, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x80089: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x8008d: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x80092: JB .+36
    b.cc L_fn_0x7b330_loc_0x800b8

L_fn_0x7b330_loc_0x80094:
    // 0x80094: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x8009b: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x800a0:
    // 0x800a0: MOV ECX, [RDX+RAX+0x3404]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x3404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_674
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_674
L_tso_ok_674:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_674:
    // 0x800a7: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x800a9: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x800ab: MOV [RDX+RAX+0x3404], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x3404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_675
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_675
L_tso_ok_675:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_675:
    // 0x800b2: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x800b6: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x800a0

L_fn_0x7b330_loc_0x800b8:
    // 0x800b8: MOV RDI, [RBP+0xfffffa30]
    mov x16, x25
    sub x16, x16, #1488
    ldr x24, [x28, x16]
    // 0x800bf: MOV ESI, 0x100
    mov w23, #0x100
    // 0x800c4: CALL .+524135
    sub x26, x26, #8
    movz x16, #0xc9, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x800c9: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x800cd: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x800d2: JB .+36
    b.cc L_fn_0x7b330_loc_0x800f8

L_fn_0x7b330_loc_0x800d4:
    // 0x800d4: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x800db: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x800e0:
    // 0x800e0: MOV ECX, [RDX+RAX+0x3804]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x3804
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_676
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_676
L_tso_ok_676:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_676:
    // 0x800e7: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x800e9: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x800eb: MOV [RDX+RAX+0x3804], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x3804
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_677
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_677
L_tso_ok_677:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_677:
    // 0x800f2: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x800f6: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x800e0

L_fn_0x7b330_loc_0x800f8:
    // 0x800f8: MOV RDI, [RBP+0xfffffa38]
    mov x16, x25
    sub x16, x16, #1480
    ldr x24, [x28, x16]
    // 0x800ff: MOV ESI, 0x100
    mov w23, #0x100
    // 0x80104: CALL .+524071
    sub x26, x26, #8
    movz x16, #0x109, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x80109: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x8010d: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x80112: JB .+36
    b.cc L_fn_0x7b330_loc_0x80138

L_fn_0x7b330_loc_0x80114:
    // 0x80114: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x8011b: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x80120:
    // 0x80120: MOV ECX, [RDX+RAX+0x3c04]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x3c04
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_678
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_678
L_tso_ok_678:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_678:
    // 0x80127: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x80129: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x8012b: MOV [RDX+RAX+0x3c04], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x3c04
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_679
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_679
L_tso_ok_679:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_679:
    // 0x80132: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x80136: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x80120

L_fn_0x7b330_loc_0x80138:
    // 0x80138: MOV RDI, [RBP+0xfffffa40]
    mov x16, x25
    sub x16, x16, #1472
    ldr x24, [x28, x16]
    // 0x8013f: MOV ESI, 0x100
    mov w23, #0x100
    // 0x80144: CALL .+524007
    sub x26, x26, #8
    movz x16, #0x149, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x80149: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x8014d: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x80152: JB .+36
    b.cc L_fn_0x7b330_loc_0x80178

L_fn_0x7b330_loc_0x80154:
    // 0x80154: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x8015b: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x80160:
    // 0x80160: MOV ECX, [RDX+RAX+0x4004]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x4004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_680
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_680
L_tso_ok_680:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_680:
    // 0x80167: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x80169: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x8016b: MOV [RDX+RAX+0x4004], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x4004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_681
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_681
L_tso_ok_681:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_681:
    // 0x80172: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x80176: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x80160

L_fn_0x7b330_loc_0x80178:
    // 0x80178: MOV RDI, [RBP+0xfffffa48]
    mov x16, x25
    sub x16, x16, #1464
    ldr x24, [x28, x16]
    // 0x8017f: MOV ESI, 0x100
    mov w23, #0x100
    // 0x80184: CALL .+523943
    sub x26, x26, #8
    movz x16, #0x189, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x80189: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x8018d: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x80192: JB .+36
    b.cc L_fn_0x7b330_loc_0x801b8

L_fn_0x7b330_loc_0x80194:
    // 0x80194: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x8019b: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x801a0:
    // 0x801a0: MOV ECX, [RDX+RAX+0x4404]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x4404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_682
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_682
L_tso_ok_682:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_682:
    // 0x801a7: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x801a9: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x801ab: MOV [RDX+RAX+0x4404], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x4404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_683
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_683
L_tso_ok_683:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_683:
    // 0x801b2: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x801b6: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x801a0

L_fn_0x7b330_loc_0x801b8:
    // 0x801b8: MOV RDI, [RBP+0xfffffa50]
    mov x16, x25
    sub x16, x16, #1456
    ldr x24, [x28, x16]
    // 0x801bf: MOV ESI, 0x100
    mov w23, #0x100
    // 0x801c4: CALL .+523879
    sub x26, x26, #8
    movz x16, #0x1c9, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x801c9: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x801cd: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x801d2: JB .+36
    b.cc L_fn_0x7b330_loc_0x801f8

L_fn_0x7b330_loc_0x801d4:
    // 0x801d4: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x801db: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x801e0:
    // 0x801e0: MOV ECX, [RDX+RAX+0x4804]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x4804
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_684
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_684
L_tso_ok_684:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_684:
    // 0x801e7: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x801e9: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x801eb: MOV [RDX+RAX+0x4804], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x4804
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_685
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_685
L_tso_ok_685:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_685:
    // 0x801f2: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x801f6: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x801e0

L_fn_0x7b330_loc_0x801f8:
    // 0x801f8: MOV RDI, [RBP+0xfffffa58]
    mov x16, x25
    sub x16, x16, #1448
    ldr x24, [x28, x16]
    // 0x801ff: MOV ESI, 0x100
    mov w23, #0x100
    // 0x80204: CALL .+523815
    sub x26, x26, #8
    movz x16, #0x209, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x80209: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x8020d: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x80212: JB .+36
    b.cc L_fn_0x7b330_loc_0x80238

L_fn_0x7b330_loc_0x80214:
    // 0x80214: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x8021b: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x80220:
    // 0x80220: MOV ECX, [RDX+RAX+0x4c04]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x4c04
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_686
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_686
L_tso_ok_686:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_686:
    // 0x80227: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x80229: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x8022b: MOV [RDX+RAX+0x4c04], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x4c04
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_687
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_687
L_tso_ok_687:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_687:
    // 0x80232: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x80236: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x80220

L_fn_0x7b330_loc_0x80238:
    // 0x80238: MOV RDI, [RBP+0xfffffa60]
    mov x16, x25
    sub x16, x16, #1440
    ldr x24, [x28, x16]
    // 0x8023f: MOV ESI, 0x100
    mov w23, #0x100
    // 0x80244: CALL .+523751
    sub x26, x26, #8
    movz x16, #0x249, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x80249: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x8024d: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x80252: JB .+36
    b.cc L_fn_0x7b330_loc_0x80278

L_fn_0x7b330_loc_0x80254:
    // 0x80254: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x8025b: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x80260:
    // 0x80260: MOV ECX, [RDX+RAX+0x5004]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x5004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_688
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_688
L_tso_ok_688:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_688:
    // 0x80267: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x80269: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x8026b: MOV [RDX+RAX+0x5004], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x5004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_689
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_689
L_tso_ok_689:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_689:
    // 0x80272: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x80276: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x80260

L_fn_0x7b330_loc_0x80278:
    // 0x80278: MOV RDI, [RBP+0xfffffa68]
    mov x16, x25
    sub x16, x16, #1432
    ldr x24, [x28, x16]
    // 0x8027f: MOV ESI, 0x100
    mov w23, #0x100
    // 0x80284: CALL .+523687
    sub x26, x26, #8
    movz x16, #0x289, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x80289: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x8028d: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x80292: JB .+36
    b.cc L_fn_0x7b330_loc_0x802b8

L_fn_0x7b330_loc_0x80294:
    // 0x80294: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x8029b: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x802a0:
    // 0x802a0: MOV ECX, [RDX+RAX+0x5404]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x5404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_690
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_690
L_tso_ok_690:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_690:
    // 0x802a7: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x802a9: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x802ab: MOV [RDX+RAX+0x5404], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x5404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_691
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_691
L_tso_ok_691:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_691:
    // 0x802b2: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x802b6: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x802a0

L_fn_0x7b330_loc_0x802b8:
    // 0x802b8: MOV RDI, [RBP+0xfffffa70]
    mov x16, x25
    sub x16, x16, #1424
    ldr x24, [x28, x16]
    // 0x802bf: MOV ESI, 0x100
    mov w23, #0x100
    // 0x802c4: CALL .+523623
    sub x26, x26, #8
    movz x16, #0x2c9, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x802c9: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x802cd: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x802d2: JB .+36
    b.cc L_fn_0x7b330_loc_0x802f8

L_fn_0x7b330_loc_0x802d4:
    // 0x802d4: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x802db: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x802e0:
    // 0x802e0: MOV ECX, [RDX+RAX+0x5804]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x5804
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_692
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_692
L_tso_ok_692:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_692:
    // 0x802e7: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x802e9: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x802eb: MOV [RDX+RAX+0x5804], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x5804
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_693
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_693
L_tso_ok_693:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_693:
    // 0x802f2: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x802f6: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x802e0

L_fn_0x7b330_loc_0x802f8:
    // 0x802f8: MOV RDI, [RBP+0xfffffa78]
    mov x16, x25
    sub x16, x16, #1416
    ldr x24, [x28, x16]
    // 0x802ff: MOV ESI, 0x100
    mov w23, #0x100
    // 0x80304: CALL .+523559
    sub x26, x26, #8
    movz x16, #0x309, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x80309: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x8030d: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x80312: JB .+36
    b.cc L_fn_0x7b330_loc_0x80338

L_fn_0x7b330_loc_0x80314:
    // 0x80314: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x8031b: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x80320:
    // 0x80320: MOV ECX, [RDX+RAX+0x5c04]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x5c04
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_694
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_694
L_tso_ok_694:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_694:
    // 0x80327: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x80329: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x8032b: MOV [RDX+RAX+0x5c04], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x5c04
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_695
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_695
L_tso_ok_695:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_695:
    // 0x80332: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x80336: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x80320

L_fn_0x7b330_loc_0x80338:
    // 0x80338: MOV RDI, [RBP+0xfffffa80]
    mov x16, x25
    sub x16, x16, #1408
    ldr x24, [x28, x16]
    // 0x8033f: MOV ESI, 0x100
    mov w23, #0x100
    // 0x80344: CALL .+523495
    sub x26, x26, #8
    movz x16, #0x349, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x80349: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x8034d: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x80352: JB .+36
    b.cc L_fn_0x7b330_loc_0x80378

L_fn_0x7b330_loc_0x80354:
    // 0x80354: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x8035b: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x80360:
    // 0x80360: MOV ECX, [RDX+RAX+0x6004]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x6004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_696
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_696
L_tso_ok_696:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_696:
    // 0x80367: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x80369: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x8036b: MOV [RDX+RAX+0x6004], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x6004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_697
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_697
L_tso_ok_697:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_697:
    // 0x80372: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x80376: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x80360

L_fn_0x7b330_loc_0x80378:
    // 0x80378: MOV RDI, [RBP+0xfffffa88]
    mov x16, x25
    sub x16, x16, #1400
    ldr x24, [x28, x16]
    // 0x8037f: MOV ESI, 0x100
    mov w23, #0x100
    // 0x80384: CALL .+523431
    sub x26, x26, #8
    movz x16, #0x389, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x80389: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x8038d: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x80392: JB .+36
    b.cc L_fn_0x7b330_loc_0x803b8

L_fn_0x7b330_loc_0x80394:
    // 0x80394: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x8039b: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x803a0:
    // 0x803a0: MOV ECX, [RDX+RAX+0x6404]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x6404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_698
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_698
L_tso_ok_698:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_698:
    // 0x803a7: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x803a9: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x803ab: MOV [RDX+RAX+0x6404], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x6404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_699
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_699
L_tso_ok_699:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_699:
    // 0x803b2: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x803b6: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x803a0

L_fn_0x7b330_loc_0x803b8:
    // 0x803b8: MOV RDI, [RBP+0xfffffa90]
    mov x16, x25
    sub x16, x16, #1392
    ldr x24, [x28, x16]
    // 0x803bf: MOV ESI, 0x100
    mov w23, #0x100
    // 0x803c4: CALL .+523367
    sub x26, x26, #8
    movz x16, #0x3c9, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x803c9: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x803cd: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x803d2: JB .+36
    b.cc L_fn_0x7b330_loc_0x803f8

L_fn_0x7b330_loc_0x803d4:
    // 0x803d4: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x803db: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x803e0:
    // 0x803e0: MOV ECX, [RDX+RAX+0x6804]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x6804
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_700
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_700
L_tso_ok_700:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_700:
    // 0x803e7: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x803e9: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x803eb: MOV [RDX+RAX+0x6804], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x6804
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_701
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_701
L_tso_ok_701:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_701:
    // 0x803f2: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x803f6: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x803e0

L_fn_0x7b330_loc_0x803f8:
    // 0x803f8: MOV RDI, [RBP+0xfffffa98]
    mov x16, x25
    sub x16, x16, #1384
    ldr x24, [x28, x16]
    // 0x803ff: MOV ESI, 0x100
    mov w23, #0x100
    // 0x80404: CALL .+523303
    sub x26, x26, #8
    movz x16, #0x409, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x80409: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x8040d: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x80412: JB .+36
    b.cc L_fn_0x7b330_loc_0x80438

L_fn_0x7b330_loc_0x80414:
    // 0x80414: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x8041b: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x80420:
    // 0x80420: MOV ECX, [RDX+RAX+0x6c04]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x6c04
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_702
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_702
L_tso_ok_702:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_702:
    // 0x80427: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x80429: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x8042b: MOV [RDX+RAX+0x6c04], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x6c04
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_703
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_703
L_tso_ok_703:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_703:
    // 0x80432: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x80436: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x80420

L_fn_0x7b330_loc_0x80438:
    // 0x80438: MOV RDI, [RBP+0xfffffaa0]
    mov x16, x25
    sub x16, x16, #1376
    ldr x24, [x28, x16]
    // 0x8043f: MOV ESI, 0x100
    mov w23, #0x100
    // 0x80444: CALL .+523239
    sub x26, x26, #8
    movz x16, #0x449, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x80449: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x8044d: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x80452: JB .+36
    b.cc L_fn_0x7b330_loc_0x80478

L_fn_0x7b330_loc_0x80454:
    // 0x80454: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x8045b: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x80460:
    // 0x80460: MOV ECX, [RDX+RAX+0x7004]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x7004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_704
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_704
L_tso_ok_704:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_704:
    // 0x80467: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x80469: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x8046b: MOV [RDX+RAX+0x7004], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x7004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_705
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_705
L_tso_ok_705:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_705:
    // 0x80472: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x80476: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x80460

L_fn_0x7b330_loc_0x80478:
    // 0x80478: MOV RDI, [RBP+0xfffffaa8]
    mov x16, x25
    sub x16, x16, #1368
    ldr x24, [x28, x16]
    // 0x8047f: MOV ESI, 0x100
    mov w23, #0x100
    // 0x80484: CALL .+523175
    sub x26, x26, #8
    movz x16, #0x489, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x80489: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x8048d: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x80492: JB .+36
    b.cc L_fn_0x7b330_loc_0x804b8

L_fn_0x7b330_loc_0x80494:
    // 0x80494: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x8049b: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x804a0:
    // 0x804a0: MOV ECX, [RDX+RAX+0x7404]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x7404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_706
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_706
L_tso_ok_706:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_706:
    // 0x804a7: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x804a9: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x804ab: MOV [RDX+RAX+0x7404], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x7404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_707
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_707
L_tso_ok_707:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_707:
    // 0x804b2: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x804b6: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x804a0

L_fn_0x7b330_loc_0x804b8:
    // 0x804b8: MOV RDI, [RBP+0xfffffab0]
    mov x16, x25
    sub x16, x16, #1360
    ldr x24, [x28, x16]
    // 0x804bf: MOV ESI, 0x100
    mov w23, #0x100
    // 0x804c4: CALL .+523111
    sub x26, x26, #8
    movz x16, #0x4c9, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x804c9: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x804cd: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x804d2: JB .+36
    b.cc L_fn_0x7b330_loc_0x804f8

L_fn_0x7b330_loc_0x804d4:
    // 0x804d4: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x804db: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x804e0:
    // 0x804e0: MOV ECX, [RDX+RAX+0x7804]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x7804
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_708
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_708
L_tso_ok_708:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_708:
    // 0x804e7: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x804e9: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x804eb: MOV [RDX+RAX+0x7804], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x7804
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_709
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_709
L_tso_ok_709:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_709:
    // 0x804f2: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x804f6: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x804e0

L_fn_0x7b330_loc_0x804f8:
    // 0x804f8: MOV RDI, [RBP+0xfffffab8]
    mov x16, x25
    sub x16, x16, #1352
    ldr x24, [x28, x16]
    // 0x804ff: MOV ESI, 0x100
    mov w23, #0x100
    // 0x80504: CALL .+523047
    sub x26, x26, #8
    movz x16, #0x509, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x80509: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x8050d: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x80512: JB .+36
    b.cc L_fn_0x7b330_loc_0x80538

L_fn_0x7b330_loc_0x80514:
    // 0x80514: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x8051b: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x80520:
    // 0x80520: MOV ECX, [RDX+RAX+0x7c04]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x7c04
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_710
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_710
L_tso_ok_710:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_710:
    // 0x80527: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x80529: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x8052b: MOV [RDX+RAX+0x7c04], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x7c04
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_711
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_711
L_tso_ok_711:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_711:
    // 0x80532: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x80536: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x80520

L_fn_0x7b330_loc_0x80538:
    // 0x80538: MOV RDI, [RBP+0xfffffac0]
    mov x16, x25
    sub x16, x16, #1344
    ldr x24, [x28, x16]
    // 0x8053f: MOV ESI, 0x100
    mov w23, #0x100
    // 0x80544: CALL .+522983
    sub x26, x26, #8
    movz x16, #0x549, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x80549: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x8054d: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x80552: JB .+36
    b.cc L_fn_0x7b330_loc_0x80578

L_fn_0x7b330_loc_0x80554:
    // 0x80554: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x8055b: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x80560:
    // 0x80560: MOV ECX, [RDX+RAX+0x8004]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x8004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_712
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_712
L_tso_ok_712:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_712:
    // 0x80567: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x80569: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x8056b: MOV [RDX+RAX+0x8004], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x8004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_713
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_713
L_tso_ok_713:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_713:
    // 0x80572: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x80576: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x80560

L_fn_0x7b330_loc_0x80578:
    // 0x80578: MOV RDI, [RBP+0xfffffac8]
    mov x16, x25
    sub x16, x16, #1336
    ldr x24, [x28, x16]
    // 0x8057f: MOV ESI, 0x100
    mov w23, #0x100
    // 0x80584: CALL .+522919
    sub x26, x26, #8
    movz x16, #0x589, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x80589: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x8058d: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x80592: JB .+36
    b.cc L_fn_0x7b330_loc_0x805b8

L_fn_0x7b330_loc_0x80594:
    // 0x80594: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x8059b: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x805a0:
    // 0x805a0: MOV ECX, [RDX+RAX+0x8404]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x8404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_714
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_714
L_tso_ok_714:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_714:
    // 0x805a7: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x805a9: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x805ab: MOV [RDX+RAX+0x8404], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x8404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_715
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_715
L_tso_ok_715:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_715:
    // 0x805b2: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x805b6: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x805a0

L_fn_0x7b330_loc_0x805b8:
    // 0x805b8: MOV RDI, [RBP+0xfffffad0]
    mov x16, x25
    sub x16, x16, #1328
    ldr x24, [x28, x16]
    // 0x805bf: MOV ESI, 0x100
    mov w23, #0x100
    // 0x805c4: CALL .+522855
    sub x26, x26, #8
    movz x16, #0x5c9, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x805c9: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x805cd: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x805d2: JB .+36
    b.cc L_fn_0x7b330_loc_0x805f8

L_fn_0x7b330_loc_0x805d4:
    // 0x805d4: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x805db: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x805e0:
    // 0x805e0: MOV ECX, [RDX+RAX+0x8804]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x8804
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_716
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_716
L_tso_ok_716:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_716:
    // 0x805e7: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x805e9: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x805eb: MOV [RDX+RAX+0x8804], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x8804
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_717
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_717
L_tso_ok_717:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_717:
    // 0x805f2: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x805f6: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x805e0

L_fn_0x7b330_loc_0x805f8:
    // 0x805f8: MOV RDI, [RBP+0xfffffad8]
    mov x16, x25
    sub x16, x16, #1320
    ldr x24, [x28, x16]
    // 0x805ff: MOV ESI, 0x100
    mov w23, #0x100
    // 0x80604: CALL .+522791
    sub x26, x26, #8
    movz x16, #0x609, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x80609: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x8060d: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x80612: JB .+36
    b.cc L_fn_0x7b330_loc_0x80638

L_fn_0x7b330_loc_0x80614:
    // 0x80614: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x8061b: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x80620:
    // 0x80620: MOV ECX, [RDX+RAX+0x8c04]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x8c04
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_718
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_718
L_tso_ok_718:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_718:
    // 0x80627: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x80629: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x8062b: MOV [RDX+RAX+0x8c04], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x8c04
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_719
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_719
L_tso_ok_719:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_719:
    // 0x80632: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x80636: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x80620

L_fn_0x7b330_loc_0x80638:
    // 0x80638: MOV RDI, [RBP+0xfffffae0]
    mov x16, x25
    sub x16, x16, #1312
    ldr x24, [x28, x16]
    // 0x8063f: MOV ESI, 0x100
    mov w23, #0x100
    // 0x80644: CALL .+522727
    sub x26, x26, #8
    movz x16, #0x649, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x80649: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x8064d: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x80652: JB .+36
    b.cc L_fn_0x7b330_loc_0x80678

L_fn_0x7b330_loc_0x80654:
    // 0x80654: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x8065b: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x80660:
    // 0x80660: MOV ECX, [RDX+RAX+0x9004]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x9004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_720
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_720
L_tso_ok_720:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_720:
    // 0x80667: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x80669: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x8066b: MOV [RDX+RAX+0x9004], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x9004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_721
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_721
L_tso_ok_721:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_721:
    // 0x80672: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x80676: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x80660

L_fn_0x7b330_loc_0x80678:
    // 0x80678: MOV RDI, [RBP+0xfffffae8]
    mov x16, x25
    sub x16, x16, #1304
    ldr x24, [x28, x16]
    // 0x8067f: MOV ESI, 0x100
    mov w23, #0x100
    // 0x80684: CALL .+522663
    sub x26, x26, #8
    movz x16, #0x689, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x80689: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x8068d: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x80692: JB .+36
    b.cc L_fn_0x7b330_loc_0x806b8

L_fn_0x7b330_loc_0x80694:
    // 0x80694: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x8069b: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x806a0:
    // 0x806a0: MOV ECX, [RDX+RAX+0x9404]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x9404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_722
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_722
L_tso_ok_722:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_722:
    // 0x806a7: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x806a9: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x806ab: MOV [RDX+RAX+0x9404], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x9404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_723
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_723
L_tso_ok_723:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_723:
    // 0x806b2: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x806b6: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x806a0

L_fn_0x7b330_loc_0x806b8:
    // 0x806b8: MOV RDI, [RBP+0xfffffaf0]
    mov x16, x25
    sub x16, x16, #1296
    ldr x24, [x28, x16]
    // 0x806bf: MOV ESI, 0x100
    mov w23, #0x100
    // 0x806c4: CALL .+522599
    sub x26, x26, #8
    movz x16, #0x6c9, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x806c9: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x806cd: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x806d2: JB .+36
    b.cc L_fn_0x7b330_loc_0x806f8

L_fn_0x7b330_loc_0x806d4:
    // 0x806d4: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x806db: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x806e0:
    // 0x806e0: MOV ECX, [RDX+RAX+0x9804]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x9804
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_724
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_724
L_tso_ok_724:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_724:
    // 0x806e7: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x806e9: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x806eb: MOV [RDX+RAX+0x9804], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x9804
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_725
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_725
L_tso_ok_725:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_725:
    // 0x806f2: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x806f6: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x806e0

L_fn_0x7b330_loc_0x806f8:
    // 0x806f8: MOV RDI, [RBP+0xfffffaf8]
    mov x16, x25
    sub x16, x16, #1288
    ldr x24, [x28, x16]
    // 0x806ff: MOV ESI, 0x100
    mov w23, #0x100
    // 0x80704: CALL .+522535
    sub x26, x26, #8
    movz x16, #0x709, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x80709: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x8070d: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x80712: JB .+36
    b.cc L_fn_0x7b330_loc_0x80738

L_fn_0x7b330_loc_0x80714:
    // 0x80714: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x8071b: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x80720:
    // 0x80720: MOV ECX, [RDX+RAX+0x9c04]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x9c04
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_726
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_726
L_tso_ok_726:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_726:
    // 0x80727: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x80729: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x8072b: MOV [RDX+RAX+0x9c04], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0x9c04
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_727
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_727
L_tso_ok_727:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_727:
    // 0x80732: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x80736: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x80720

L_fn_0x7b330_loc_0x80738:
    // 0x80738: MOV RDI, [RBP+0xfffffb00]
    mov x16, x25
    sub x16, x16, #1280
    ldr x24, [x28, x16]
    // 0x8073f: MOV ESI, 0x100
    mov w23, #0x100
    // 0x80744: CALL .+522471
    sub x26, x26, #8
    movz x16, #0x749, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x80749: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x8074d: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x80752: JB .+36
    b.cc L_fn_0x7b330_loc_0x80778

L_fn_0x7b330_loc_0x80754:
    // 0x80754: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x8075b: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x80760:
    // 0x80760: MOV ECX, [RDX+RAX+0xa004]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0xa004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_728
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_728
L_tso_ok_728:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_728:
    // 0x80767: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x80769: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x8076b: MOV [RDX+RAX+0xa004], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0xa004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_729
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_729
L_tso_ok_729:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_729:
    // 0x80772: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x80776: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x80760

L_fn_0x7b330_loc_0x80778:
    // 0x80778: MOV RDI, [RBP+0xfffffb08]
    mov x16, x25
    sub x16, x16, #1272
    ldr x24, [x28, x16]
    // 0x8077f: MOV ESI, 0x100
    mov w23, #0x100
    // 0x80784: CALL .+522407
    sub x26, x26, #8
    movz x16, #0x789, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x80789: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x8078d: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x80792: JB .+36
    b.cc L_fn_0x7b330_loc_0x807b8

L_fn_0x7b330_loc_0x80794:
    // 0x80794: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x8079b: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x807a0:
    // 0x807a0: MOV ECX, [RDX+RAX+0xd00c]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0xd00c
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_730
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_730
L_tso_ok_730:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_730:
    // 0x807a7: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x807a9: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x807ab: MOV [RDX+RAX+0xd00c], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0xd00c
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_731
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_731
L_tso_ok_731:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_731:
    // 0x807b2: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x807b6: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x807a0

L_fn_0x7b330_loc_0x807b8:
    // 0x807b8: CMP [RDX+0xcc08], 0x1
    mov x16, x22
    movz x7, #0xcc08
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_732
    ldr w17, [x28, x16]
    dmb ishld
    b L_tso_done_732
L_tso_ok_732:
    add x6, x28, x16
    ldapr w17, [x6]
L_tso_done_732:
    cmp w17, #1
    // 0x807bf: JLE .+71
    b.le L_fn_0x7b330_loc_0x80808

L_fn_0x7b330_loc_0x807c1:
    // 0x807c1: MOV RDI, [RBP+0xfffffb50]
    mov x16, x25
    sub x16, x16, #1200
    ldr x24, [x28, x16]
    // 0x807c8: MOV ESI, 0x100
    mov w23, #0x100
    // 0x807cd: CALL .+522334
    sub x26, x26, #8
    movz x16, #0x7d2, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x807d2: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x807d6: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x807db: JB .+43
    b.cc L_fn_0x7b330_loc_0x80808

L_fn_0x7b330_loc_0x807dd:
    // 0x807dd: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x807e4: DATA16 DATA16 CS NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x807f0:
    // 0x807f0: MOV ECX, [RDX+RAX+0xd40c]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0xd40c
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_733
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_733
L_tso_ok_733:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_733:
    // 0x807f7: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x807f9: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x807fb: MOV [RDX+RAX+0xd40c], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0xd40c
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_734
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_734
L_tso_ok_734:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_734:
    // 0x80802: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x80806: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x807f0

L_fn_0x7b330_loc_0x80808:
    // 0x80808: MOV RDI, [RBP+0xfffffb10]
    mov x16, x25
    sub x16, x16, #1264
    ldr x24, [x28, x16]
    // 0x8080f: MOV ESI, 0x100
    mov w23, #0x100
    // 0x80814: CALL .+522263
    sub x26, x26, #8
    movz x16, #0x819, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x80819: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x8081d: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x80822: JB .+36
    b.cc L_fn_0x7b330_loc_0x80848

L_fn_0x7b330_loc_0x80824:
    // 0x80824: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x8082b: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x80830:
    // 0x80830: MOV ECX, [RDX+RAX+0xa404]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0xa404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_735
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_735
L_tso_ok_735:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_735:
    // 0x80837: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x80839: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x8083b: MOV [RDX+RAX+0xa404], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0xa404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_736
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_736
L_tso_ok_736:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_736:
    // 0x80842: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x80846: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x80830

L_fn_0x7b330_loc_0x80848:
    // 0x80848: MOV RDI, [RBP+0xfffffb18]
    mov x16, x25
    sub x16, x16, #1256
    ldr x24, [x28, x16]
    // 0x8084f: MOV ESI, 0x100
    mov w23, #0x100
    // 0x80854: CALL .+522199
    sub x26, x26, #8
    movz x16, #0x859, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x80859: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x8085d: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x80862: JB .+36
    b.cc L_fn_0x7b330_loc_0x80888

L_fn_0x7b330_loc_0x80864:
    // 0x80864: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x8086b: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x80870:
    // 0x80870: MOV ECX, [RDX+RAX+0xa804]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0xa804
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_737
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_737
L_tso_ok_737:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_737:
    // 0x80877: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x80879: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x8087b: MOV [RDX+RAX+0xa804], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0xa804
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_738
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_738
L_tso_ok_738:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_738:
    // 0x80882: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x80886: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x80870

L_fn_0x7b330_loc_0x80888:
    // 0x80888: MOV RDI, [RBP+0xfffffb20]
    mov x16, x25
    sub x16, x16, #1248
    ldr x24, [x28, x16]
    // 0x8088f: MOV ESI, 0x100
    mov w23, #0x100
    // 0x80894: CALL .+522135
    sub x26, x26, #8
    movz x16, #0x899, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x80899: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x8089d: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x808a2: JB .+36
    b.cc L_fn_0x7b330_loc_0x808c8

L_fn_0x7b330_loc_0x808a4:
    // 0x808a4: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x808ab: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x808b0:
    // 0x808b0: MOV ECX, [RDX+RAX+0xac04]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0xac04
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_739
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_739
L_tso_ok_739:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_739:
    // 0x808b7: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x808b9: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x808bb: MOV [RDX+RAX+0xac04], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0xac04
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_740
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_740
L_tso_ok_740:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_740:
    // 0x808c2: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x808c6: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x808b0

L_fn_0x7b330_loc_0x808c8:
    // 0x808c8: MOV RDI, [RBP+0xfffffb28]
    mov x16, x25
    sub x16, x16, #1240
    ldr x24, [x28, x16]
    // 0x808cf: MOV ESI, 0x100
    mov w23, #0x100
    // 0x808d4: CALL .+522071
    sub x26, x26, #8
    movz x16, #0x8d9, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x808d9: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x808dd: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x808e2: JB .+36
    b.cc L_fn_0x7b330_loc_0x80908

L_fn_0x7b330_loc_0x808e4:
    // 0x808e4: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x808eb: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x808f0:
    // 0x808f0: MOV ECX, [RDX+RAX+0xb004]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0xb004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_741
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_741
L_tso_ok_741:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_741:
    // 0x808f7: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x808f9: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x808fb: MOV [RDX+RAX+0xb004], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0xb004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_742
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_742
L_tso_ok_742:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_742:
    // 0x80902: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x80906: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x808f0

L_fn_0x7b330_loc_0x80908:
    // 0x80908: MOV RDI, [RBP+0xfffffb30]
    mov x16, x25
    sub x16, x16, #1232
    ldr x24, [x28, x16]
    // 0x8090f: MOV ESI, 0x100
    mov w23, #0x100
    // 0x80914: CALL .+522007
    sub x26, x26, #8
    movz x16, #0x919, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x80919: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x8091d: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x80922: JB .+36
    b.cc L_fn_0x7b330_loc_0x80948

L_fn_0x7b330_loc_0x80924:
    // 0x80924: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x8092b: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x80930:
    // 0x80930: MOV ECX, [RDX+RAX+0xb404]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0xb404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_743
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_743
L_tso_ok_743:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_743:
    // 0x80937: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x80939: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x8093b: MOV [RDX+RAX+0xb404], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0xb404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_744
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_744
L_tso_ok_744:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_744:
    // 0x80942: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x80946: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x80930

L_fn_0x7b330_loc_0x80948:
    // 0x80948: MOV RDI, [RBP+0xfffffb38]
    mov x16, x25
    sub x16, x16, #1224
    ldr x24, [x28, x16]
    // 0x8094f: MOV ESI, 0x100
    mov w23, #0x100
    // 0x80954: CALL .+521943
    sub x26, x26, #8
    movz x16, #0x959, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x80959: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x8095d: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x80962: JB .+36
    b.cc L_fn_0x7b330_loc_0x80988

L_fn_0x7b330_loc_0x80964:
    // 0x80964: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x8096b: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x80970:
    // 0x80970: MOV ECX, [RDX+RAX+0xc808]
    mov x16, x22
    add x16, x16, x19
    movz x7, #0xc808
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_745
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_745
L_tso_ok_745:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_745:
    // 0x80977: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x80979: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x8097b: MOV [RDX+RAX+0xc808], ECX
    mov x16, x22
    add x16, x16, x19
    movz x7, #0xc808
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_746
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_746
L_tso_ok_746:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_746:
    // 0x80982: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x80986: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x80970

L_fn_0x7b330_loc_0x80988:
    // 0x80988: MOV RDI, [RBP+0xfffffb40]
    mov x16, x25
    sub x16, x16, #1216
    ldr x24, [x28, x16]
    // 0x8098f: MOV ESI, 0x100
    mov w23, #0x100
    // 0x80994: CALL .+521879
    sub x26, x26, #8
    movz x16, #0x999, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x100030
    // 0x80999: MOV RDI, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x24, [x28, x16]
    // 0x8099d: CMP EAX, 0x2328
    mov w16, #0x2328
    cmp w19, w16
    // 0x809a2: JB .+36
    b.cc L_fn_0x7b330_loc_0x809c8

L_fn_0x7b330_loc_0x809a4:
    // 0x809a4: MOV RAX, -0x400
    movz x19, #0xfc00, lsl #0
    movk x19, #0xffff, lsl #16
    movk x19, #0xffff, lsl #32
    movk x19, #0xffff, lsl #48
    // 0x809ab: NOP [RAX+RAX]
    nop

L_fn_0x7b330_loc_0x809b0:
    // 0x809b0: MOV ECX, [RDI+RAX+0xcc08]
    mov x16, x24
    add x16, x16, x19
    movz x7, #0xcc08
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_747
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_747
L_tso_ok_747:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_747:
    // 0x809b7: INC ECX
    cset w2, cs
    adds w21, w21, #1
    rmif x2, #63, #2
    // 0x809b9: SHR ECX, 0x1
    mov w4, w21
    lsr x0, x4, #1
    ubfx x2, x4, #0, #1
    ubfx x3, x4, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x809bb: MOV [RDI+RAX+0xcc08], ECX
    mov x16, x24
    add x16, x16, x19
    movz x7, #0xcc08
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_748
    dmb ish
    str w21, [x28, x16]
    b L_tso_done_748
L_tso_ok_748:
    add x6, x28, x16
    stlr w21, [x6]
L_tso_done_748:
    // 0x809c2: ADD RAX, 0x4
    adds x19, x19, #4
    // 0x809c6: JNE .-24
    cfinv
    b.ne L_fn_0x7b330_loc_0x809b0

L_fn_0x7b330_loc_0x809c8:
    // 0x809c8: MOV R10, [RBP+0xfffffec8]
    mov x16, x25
    sub x16, x16, #312
    ldr x10, [x28, x16]
    // 0x809cf: MOV RSI, [RBP-0x48]
    mov x16, x25
    sub x16, x16, #72
    ldr x23, [x28, x16]
    // 0x809d3: MOV RCX, [RBP-0x80]
    mov x16, x25
    sub x16, x16, #128
    ldr x21, [x28, x16]
    // 0x809d7: CMP [RBP-0x40], 0x0
    mov x16, x25
    sub x16, x16, #64
    ldr w17, [x28, x16]
    cmp w17, #0
    // 0x809db: JLE .+743
    b.le L_fn_0x7b330_loc_0x80cc8

L_fn_0x7b330_loc_0x809e1:
    // 0x809e1: MOVSXD RAX, [RBP-0x40]
    mov x16, x25
    sub x16, x16, #64
    ldrsw x19, [x28, x16]
    // 0x809e5: XOR EDX, EDX
    eor w22, w22, w22
    tst w22, w22
    // 0x809e7: MOV [RBP+0xffffff78], RAX
    mov x16, x25
    sub x16, x16, #136
    str x19, [x28, x16]
    // 0x809ee: JMP .+253
    cfinv
    b L_fn_0x7b330_loc_0x80af0

L_fn_0x7b330_loc_0x80a00:
    // 0x80a00: MOV ECX, [RDI+0xcc08]
    mov x16, x24
    movz x7, #0xcc08
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_749
    ldr w21, [x28, x16]
    dmb ishld
    b L_tso_done_749
L_tso_ok_749:
    add x6, x28, x16
    ldapr w21, [x6]
L_tso_done_749:
    // 0x80a06: CMP ECX, 0x1
    cmp w21, #1
    // 0x80a09: JE .+44
    b.eq L_fn_0x7b330_loc_0x80a37

L_fn_0x7b330_loc_0x80a0b:
    // 0x80a0b: TEST ECX, ECX
    tst w21, w21
    // 0x80a0d: JNE .+77
    cfinv
    b.ne L_fn_0x7b330_loc_0x80a5c

L_fn_0x7b330_loc_0x80a0f:
    // 0x80a0f: CMP EAX, 0x7fff07
    movz w16, #0xff07
    movk w16, #0x7f, lsl #16
    cmp w19, w16
    // 0x80a14: JG .+144
    b.gt L_fn_0x7b330_loc_0x80aaa

L_fn_0x7b330_loc_0x80a1a:
    // 0x80a1a: ADD EAX, 0xf8
    adds w19, w19, #248
    // 0x80a1f: MOV ECX, 0x70
    mov w21, #0x70
    // 0x80a24: LZCNT EDX, EAX
    mov w0, w19
    clz w1, w0
    cmp w0, #0
    ccmp w1, #0, #0, ne
    mov w22, w1
    // 0x80a28: AND EAX, 0xf
    mov w16, #0xf
    ands w19, w19, w16
    // 0x80a2b: SHL EDX, 0x4
    mov w4, w22
    lsl x0, x4, #4
    ubfx x2, x0, #32, #1
    eor x3, x0, x0, lsr #1
    ubfx x3, x3, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w22, w0
    // 0x80a2e: SUB ECX, EDX
    subs w21, w21, w22
    // 0x80a30: OR ECX, EAX
    orr w21, w21, w19
    tst w21, w21
    // 0x80a32: JMP .+133
    cfinv
    b L_fn_0x7b330_loc_0x80abc

L_fn_0x7b330_loc_0x80a37:
    // 0x80a37: ADD EAX, 0x8
    adds w19, w19, #8
    // 0x80a3a: MOV ECX, 0x1c
    mov w21, #0x1c
    // 0x80a3f: LZCNT EDX, EAX
    mov w0, w19
    clz w1, w0
    cmp w0, #0
    ccmp w1, #0, #0, ne
    mov w22, w1
    // 0x80a43: SUB ECX, EDX
    subs w21, w21, w22
    // 0x80a45: SHR EAX, CL
    and w1, w21, #31
    mov w4, w19
    lsr x0, x4, x1
    cbz w1, L_shift_0x80a45_749
    sub x5, x1, #1
    lsr x2, x4, x5
    and x2, x2, #1
    ubfx x3, x4, #31, #1
    eor x2, x2, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
L_shift_0x80a45_749:
    mov w19, w0
    // 0x80a47: SHL ECX, 0x3
    mov w4, w21
    lsl x0, x4, #3
    ubfx x2, x0, #32, #1
    eor x3, x0, x0, lsr #1
    ubfx x3, x3, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x80a4a: XOR EAX, 0x8
    mov w16, #0x8
    eor w19, w19, w16
    tst w19, w19
    // 0x80a4d: OR ECX, EAX
    orr w21, w21, w19
    tst w21, w21
    // 0x80a4f: MOVZX EAX, CL
    uxtb w19, w21
    // 0x80a52: ADD [RDI+4*RAX+0xcc0c], 0x5
    mov x16, x24
    add x16, x16, x19, lsl #2
    movz x7, #0xcc0c
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_751
    ldr w17, [x28, x16]
    dmb ishld
    b L_tso_done_751
L_tso_ok_751:
    add x6, x28, x16
    ldapr w17, [x6]
L_tso_done_751:
    adds w17, w17, #5
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_752
    dmb ish
    str w17, [x28, x16]
    b L_tso_done_752
L_tso_ok_752:
    add x6, x28, x16
    stlr w17, [x6]
L_tso_done_752:
    // 0x80a5a: JMP .+52
    cfinv
    b L_fn_0x7b330_loc_0x80a90

L_fn_0x7b330_loc_0x80a5c:
    // 0x80a5c: XOR EDX, EDX
    eor w22, w22, w22
    tst w22, w22
    // 0x80a5e: DIV ECX
    udiv w16, w19, w21
    msub w22, w16, w21, w19
    mov w19, w16
    // 0x80a60: MOV ECX, 0x1c
    mov w21, #0x1c
    // 0x80a65: ADD EAX, 0x8
    adds w19, w19, #8
    // 0x80a68: LZCNT R14L, EAX
    mov w0, w19
    clz w1, w0
    cmp w0, #0
    ccmp w1, #0, #0, ne
    mov w14, w1
    // 0x80a6d: SUB ECX, R14L
    subs w21, w21, w14
    // 0x80a70: SHR EAX, CL
    and w1, w21, #31
    mov w4, w19
    lsr x0, x4, x1
    cbz w1, L_shift_0x80a70_752
    sub x5, x1, #1
    lsr x2, x4, x5
    and x2, x2, #1
    ubfx x3, x4, #31, #1
    eor x2, x2, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
L_shift_0x80a70_752:
    mov w19, w0
    // 0x80a72: SHL ECX, 0x3
    mov w4, w21
    lsl x0, x4, #3
    ubfx x2, x0, #32, #1
    eor x3, x0, x0, lsr #1
    ubfx x3, x3, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w21, w0
    // 0x80a75: XOR EAX, 0x8
    mov w16, #0x8
    eor w19, w19, w16
    tst w19, w19
    // 0x80a78: OR ECX, EAX
    orr w21, w21, w19
    tst w21, w21
    // 0x80a7a: MOVZX EAX, CL
    uxtb w19, w21
    // 0x80a7d: ADD [RDI+4*RAX+0xcc0c], 0x5
    mov x16, x24
    add x16, x16, x19, lsl #2
    movz x7, #0xcc0c
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_754
    ldr w17, [x28, x16]
    dmb ishld
    b L_tso_done_754
L_tso_ok_754:
    add x6, x28, x16
    ldapr w17, [x6]
L_tso_done_754:
    adds w17, w17, #5
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_755
    dmb ish
    str w17, [x28, x16]
    b L_tso_done_755
L_tso_ok_755:
    add x6, x28, x16
    stlr w17, [x6]
L_tso_done_755:
    // 0x80a85: MOVZX EAX, DL
    uxtb w19, w22
    // 0x80a88: ADD [RDI+4*RAX+0xd00c], 0x5
    mov x16, x24
    add x16, x16, x19, lsl #2
    movz x7, #0xd00c
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_756
    ldr w17, [x28, x16]
    dmb ishld
    b L_tso_done_756
L_tso_ok_756:
    add x6, x28, x16
    ldapr w17, [x6]
L_tso_done_756:
    adds w17, w17, #5
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_757
    dmb ish
    str w17, [x28, x16]
    b L_tso_done_757
L_tso_ok_757:
    add x6, x28, x16
    stlr w17, [x6]
L_tso_done_757:
    cfinv

L_fn_0x7b330_loc_0x80a90:
    // 0x80a90: MOV EAX, 0xe0
    mov w19, #0xe0
    // 0x80a95: MOV RDX, [RBP-0x40]
    mov x16, x25
    sub x16, x16, #64
    ldr x22, [x28, x16]
    // 0x80a99: ADD EBX, EAX
    adds w20, w20, w19
    // 0x80a9b: CMP R8L, 0x7
    cmp w8, #7
    // 0x80a9f: JL .+489
    b.lt L_fn_0x7b330_loc_0x80c8e

L_fn_0x7b330_loc_0x80aa5:
    // 0x80aa5: JMP .+453
    b L_fn_0x7b330_loc_0x80c6f

L_fn_0x7b330_loc_0x80aaa:
    // 0x80aaa: ADD EAX, -0x7eff00
    movz w16, #0x100
    movk w16, #0xff81, lsl #16
    adds w19, w19, w16
    // 0x80aaf: LZCNT ECX, EAX
    mov w0, w19
    clz w1, w0
    cmp w0, #0
    ccmp w1, #0, #0, ne
    mov w21, w1
    // 0x80ab3: OR ECX, 0xf0
    mov w16, #0xf0
    orr w21, w21, w16
    tst w21, w21
    // 0x80ab9: XOR ECX, 0xf
    mov w16, #0xf
    eor w21, w21, w16
    tst w21, w21
    cfinv

L_fn_0x7b330_loc_0x80abc:
    // 0x80abc: MOVZX EAX, CL
    uxtb w19, w21
    // 0x80abf: MOV RDX, [RBP-0x40]
    mov x16, x25
    sub x16, x16, #64
    ldr x22, [x28, x16]
    // 0x80ac3: ADD [RDI+4*RAX+0xcc0c], 0x5
    mov x16, x24
    add x16, x16, x19, lsl #2
    movz x7, #0xcc0c
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_758
    ldr w17, [x28, x16]
    dmb ishld
    b L_tso_done_758
L_tso_ok_758:
    add x6, x28, x16
    ldapr w17, [x6]
L_tso_done_758:
    adds w17, w17, #5
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_759
    dmb ish
    str w17, [x28, x16]
    b L_tso_done_759
L_tso_ok_759:
    add x6, x28, x16
    stlr w17, [x6]
L_tso_done_759:
    // 0x80acb: MOV EAX, 0xe0
    mov w19, #0xe0
    // 0x80ad0: ADD EBX, EAX
    adds w20, w20, w19
    // 0x80ad2: CMP R8L, 0x7
    cmp w8, #7
    // 0x80ad6: JGE .+403
    b.ge L_fn_0x7b330_loc_0x80c6f

L_fn_0x7b330_loc_0x80adc:
    // 0x80adc: JMP .+429
    b L_fn_0x7b330_loc_0x80c8e

L_fn_0x7b330_loc_0x80af0:
    // 0x80af0: MOV R13, RDX
    mov x13, x22
    // 0x80af3: MOV EBX, ECX
    mov w20, w21
    // 0x80af5: MOV [RBP-0x40], RDX
    mov x16, x25
    sub x16, x16, #64
    str x22, [x28, x16]
    // 0x80af9: MOVSXD RDX, ECX
    sxtw x22, w21
    // 0x80afc: MOV R9L, 0x5
    mov w9, #0x5
    // 0x80b02: MOV RSI, R12
    mov x23, x12
    // 0x80b05: SHL R13, 0x4
    lsl x0, x13, #4
    ubfx x2, x13, #60, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x13, x0
    // 0x80b09: MOVSXD R14, [R10+R13+0x4]
    mov x16, x10
    add x16, x16, x13
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_760
    ldrsw x14, [x28, x16]
    dmb ishld
    b L_tso_done_760
L_tso_ok_760:
    add x7, x28, x16
    ldapr w14, [x7]
    sxtw x14, w14
L_tso_done_760:
    // 0x80b0e: MOV R8L, [R10+R13]
    mov x16, x10
    add x16, x16, x13
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_761
    ldr w8, [x28, x16]
    dmb ishld
    b L_tso_done_761
L_tso_ok_761:
    add x7, x28, x16
    ldapr w8, [x7]
L_tso_done_761:
    // 0x80b12: LEA EAX, [R14+RBX]
    mov x16, x14
    add x16, x16, x20
    mov w19, w16
    // 0x80b16: MOV RCX, R14
    mov x21, x14
    // 0x80b19: ADD EAX, [R10+R13+0x8]
    mov x16, x10
    add x16, x16, x13
    add x16, x16, #8
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_762
    ldr w16, [x28, x16]
    dmb ishld
    b L_tso_done_762
L_tso_ok_762:
    add x7, x28, x16
    ldapr w16, [x7]
L_tso_done_762:
    adds w19, w19, w16
    // 0x80b1e: MOV R15L, R8L
    mov w15, w8
    // 0x80b21: MOV [RBP-0x80], RAX
    mov x16, x25
    sub x16, x16, #128
    str x19, [x28, x16]
    // 0x80b25: CALL .+43158
    sub x26, x26, #8
    movz x16, #0xb2a, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x8b3c0
    // 0x80b2a: MOV R10, [RBP+0xfffffec8]
    mov x16, x25
    sub x16, x16, #312
    ldr x10, [x28, x16]
    // 0x80b31: TEST R14, R14
    tst x14, x14
    // 0x80b34: LEA R8, [R10+R13+0x8]
    mov x16, x10
    add x16, x16, x13
    add x16, x16, #8
    mov x8, x16
    // 0x80b39: JLE .+209
    cfinv
    b.le L_fn_0x7b330_loc_0x80c10

L_fn_0x7b330_loc_0x80b3f:
    // 0x80b3f: MOV RDI, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x24, [x28, x16]
    // 0x80b43: MOV R9, RBX
    mov x9, x20
    // 0x80b46: MOV ECX, R14L
    mov w21, w14
    // 0x80b49: MOVSXD RDX, R15L
    sxtw x22, w15
    // 0x80b4c: NOP [RAX]
    nop

L_fn_0x7b330_loc_0x80b50:
    // 0x80b50: MOVSXD RBX, EBX
    sxtw x20, w20
    // 0x80b53: MOV RSI, RBX
    mov x23, x20
    // 0x80b56: MOVZX EAX, [R12+RBX]
    mov x16, x12
    add x16, x16, x20
    add x7, x28, x16
    ldaprb w19, [x7]
    // 0x80b5b: INC EBX
    cset w2, cs
    adds w20, w20, #1
    rmif x2, #63, #2
    // 0x80b5d: SUB RSI, RDX
    subs x23, x23, x22
    // 0x80b60: SUB AL, [R12+RSI]
    and w17, w19, #0xff
    mov x16, x12
    add x16, x16, x23
    add x7, x28, x16
    ldaprb w16, [x7]
    lsl w17, w17, #24
    subs w17, w17, w16, lsl #24
    lsr w17, w17, #24
    bfi x19, x17, #0, #8
    // 0x80b64: MOVZX EAX, AL
    uxtb w19, w19
    // 0x80b67: ADD [RDI+4*RAX+0x9c04], 0x5
    mov x16, x24
    add x16, x16, x19, lsl #2
    movz x7, #0x9c04
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_763
    ldr w17, [x28, x16]
    dmb ishld
    b L_tso_done_763
L_tso_ok_763:
    add x6, x28, x16
    ldapr w17, [x6]
L_tso_done_763:
    adds w17, w17, #5
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_764
    dmb ish
    str w17, [x28, x16]
    b L_tso_done_764
L_tso_ok_764:
    add x6, x28, x16
    stlr w17, [x6]
L_tso_done_764:
    // 0x80b6f: DEC RCX
    cset w2, cs
    subs x21, x21, #1
    rmif x2, #63, #2
    // 0x80b72: JNE .-36
    cfinv
    b.ne L_fn_0x7b330_loc_0x80b50

L_fn_0x7b330_loc_0x80b74:
    // 0x80b74: CMP [R10+R13+0xc], 0x0
    mov x16, x10
    add x16, x16, x13
    add x16, x16, #12
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_765
    ldr w17, [x28, x16]
    dmb ishld
    b L_tso_done_765
L_tso_ok_765:
    add x7, x28, x16
    ldapr w17, [x7]
L_tso_done_765:
    cmp w17, #0
    // 0x80b7a: LEA RCX, [R10+R13+0xc]
    mov x16, x10
    add x16, x16, x13
    add x16, x16, #12
    mov x21, x16
    // 0x80b7f: MOV ESI, 0x3
    mov w23, #0x3
    // 0x80b84: SETLE DL
    cset w16, le
    bfi x22, x16, #0, #8
    // 0x80b87: CMP R14L, 0x4
    cmp w14, #4
    // 0x80b8b: CMOVL ESI, R14L
    csel w23, w14, w23, lt
    // 0x80b8f: CMP R14L, 0x2
    cmp w14, #2
    // 0x80b93: JLE .+27
    b.le L_fn_0x7b330_loc_0x80bb0

L_fn_0x7b330_loc_0x80b95:
    // 0x80b95: LEA EAX, [R14-0x3]
    mov x16, x14
    sub x16, x16, #3
    mov w19, w16
    // 0x80b99: MOV EBX, 0xff
    mov w20, #0xff
    // 0x80b9e: CMP EAX, 0x100
    cmp w19, #256
    // 0x80ba3: CMOVGE EAX, EBX
    csel w19, w20, w19, ge
    // 0x80ba6: CDQE
    sxtw x19, w19
    // 0x80ba8: ADD [RDI+4*RAX+0xc808], 0x5
    mov x16, x24
    add x16, x16, x19, lsl #2
    movz x7, #0xc808
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_766
    ldr w17, [x28, x16]
    dmb ishld
    b L_tso_done_766
L_tso_ok_766:
    add x6, x28, x16
    ldapr w17, [x6]
L_tso_done_766:
    adds w17, w17, #5
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_767
    dmb ish
    str w17, [x28, x16]
    b L_tso_done_767
L_tso_ok_767:
    add x6, x28, x16
    stlr w17, [x6]
L_tso_done_767:
    cfinv

L_fn_0x7b330_loc_0x80bb0:
    // 0x80bb0: MOV R13, [RBP+0xffffff50]
    mov x16, x25
    sub x16, x16, #176
    ldr x13, [x28, x16]
    // 0x80bb7: MOV R14L, ESI
    mov w14, w23
    // 0x80bba: MOV RBX, R9
    mov x20, x9
    // 0x80bbd: MOV R11L, [R8]
    mov x16, x8
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_768
    ldr w11, [x28, x16]
    dmb ishld
    b L_tso_done_768
L_tso_ok_768:
    add x7, x28, x16
    ldapr w11, [x7]
L_tso_done_768:
    // 0x80bc0: SHL R14L, 0x3
    mov w4, w14
    lsl x0, x4, #3
    ubfx x2, x0, #32, #1
    eor x3, x0, x0, lsr #1
    ubfx x3, x3, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w14, w0
    // 0x80bc4: CMP R11L, 0x1
    cmp w11, #1
    // 0x80bc8: JNE .+108
    b.ne L_fn_0x7b330_loc_0x80c36

L_fn_0x7b330_loc_0x80bca:
    // 0x80bca: MOV ESI, 0x1396
    mov w23, #0x1396
    // 0x80bcf: LEA RDI, [RIP+0x1c83eba]
    movz x16, #0x4a90, lsl #0
    movk x16, #0x1d0, lsl #16
    mov x24, x16
    // 0x80bd6: LEA RDX, [RIP+0x1c8443a]
    movz x16, #0x5017, lsl #0
    movk x16, #0x1d0, lsl #16
    mov x22, x16
    // 0x80bdd: LEA RCX, [RIP+0x1c8444b]
    movz x16, #0x502f, lsl #0
    movk x16, #0x1d0, lsl #16
    mov x21, x16
    // 0x80be4: CALL .-103209
    sub x26, x26, #8
    movz x16, #0xbe9, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x678c0
    // 0x80be9: TEST EAX, EAX
    tst w19, w19
    // 0x80beb: JE .+2
    cfinv
    b.eq L_fn_0x7b330_loc_0x80bef

L_fn_0x7b330_loc_0x80bed:
    // 0x80bed: INT 0x41
    // int 0x41: debugger break, no debugger attached

L_fn_0x7b330_loc_0x80bef:
    // 0x80bef: MOV RDI, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x24, [x28, x16]
    // 0x80bf3: MOV R10, [RBP+0xfffffec8]
    mov x16, x25
    sub x16, x16, #312
    ldr x10, [x28, x16]
    // 0x80bfa: MOV RSI, [RBP-0x48]
    mov x16, x25
    sub x16, x16, #72
    ldr x23, [x28, x16]
    // 0x80bfe: MOV RCX, [RBP-0x80]
    mov x16, x25
    sub x16, x16, #128
    ldr x21, [x28, x16]
    // 0x80c02: MOV RDX, [RBP-0x40]
    mov x16, x25
    sub x16, x16, #64
    ldr x22, [x28, x16]
    // 0x80c06: JMP .+144
    b L_fn_0x7b330_loc_0x80c9b

L_fn_0x7b330_loc_0x80c10:
    // 0x80c10: CMP [R10+R13+0xc], 0x0
    mov x16, x10
    add x16, x16, x13
    add x16, x16, #12
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_769
    ldr w17, [x28, x16]
    dmb ishld
    b L_tso_done_769
L_tso_ok_769:
    add x7, x28, x16
    ldapr w17, [x7]
L_tso_done_769:
    cmp w17, #0
    // 0x80c16: LEA RCX, [R10+R13+0xc]
    mov x16, x10
    add x16, x16, x13
    add x16, x16, #12
    mov x21, x16
    // 0x80c1b: MOV RDI, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x24, [x28, x16]
    // 0x80c1f: MOV R13, [RBP+0xffffff50]
    mov x16, x25
    sub x16, x16, #176
    ldr x13, [x28, x16]
    // 0x80c26: SETLE DL
    cset w16, le
    bfi x22, x16, #0, #8
    // 0x80c29: MOV R11L, [R8]
    mov x16, x8
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_770
    ldr w11, [x28, x16]
    dmb ishld
    b L_tso_done_770
L_tso_ok_770:
    add x7, x28, x16
    ldapr w11, [x7]
L_tso_done_770:
    // 0x80c2c: SHL R14L, 0x3
    mov w4, w14
    lsl x0, x4, #3
    ubfx x2, x0, #32, #1
    eor x3, x0, x0, lsr #1
    ubfx x3, x3, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w14, w0
    // 0x80c30: CMP R11L, 0x1
    cmp w11, #1
    // 0x80c34: JE .-108
    b.eq L_fn_0x7b330_loc_0x80bca

L_fn_0x7b330_loc_0x80c36:
    // 0x80c36: MOV EAX, [RCX]
    mov x16, x21
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_771
    ldr w19, [x28, x16]
    dmb ishld
    b L_tso_done_771
L_tso_ok_771:
    add x7, x28, x16
    ldapr w19, [x7]
L_tso_done_771:
    // 0x80c38: MOV RSI, [RBP-0x48]
    mov x16, x25
    sub x16, x16, #72
    ldr x23, [x28, x16]
    // 0x80c3c: LEA R8L, [R11-0x2]
    mov x16, x11
    sub x16, x16, #2
    mov w8, w16
    // 0x80c40: MOV R9, R13
    mov x9, x13
    // 0x80c43: MOV R13, RBX
    mov x13, x20
    // 0x80c46: MOV EBX, 0x7
    mov w20, #0x7
    // 0x80c4b: CMP R8L, 0x8
    cmp w8, #8
    // 0x80c4f: CMOVL EBX, R8L
    csel w20, w8, w20, lt
    // 0x80c53: ADD EBX, R14L
    adds w20, w20, w14
    // 0x80c56: TEST DL, DL
    and w17, w22, #0xff
    and w16, w22, #0xff
    lsl w17, w17, #24
    ands w17, w17, w16, lsl #24
    // 0x80c58: JE .-606
    cfinv
    b.eq L_fn_0x7b330_loc_0x80a00

L_fn_0x7b330_loc_0x80c5e:
    // 0x80c5e: SHL EAX, 0x5
    mov w4, w19
    lsl x0, x4, #5
    ubfx x2, x0, #32, #1
    eor x3, x0, x0, lsr #1
    ubfx x3, x3, #31, #1
    orr x2, x3, x2, lsl #1
    cmn wzr, w0, lsl #0
    rmif x2, #0, #3
    mov w19, w0
    // 0x80c61: NEG EAX
    negs w19, w19
    // 0x80c63: MOV RDX, [RBP-0x40]
    mov x16, x25
    sub x16, x16, #64
    ldr x22, [x28, x16]
    // 0x80c67: ADD EBX, EAX
    adds w20, w20, w19
    // 0x80c69: CMP R8L, 0x7
    cmp w8, #7
    // 0x80c6d: JL .+31
    b.lt L_fn_0x7b330_loc_0x80c8e

L_fn_0x7b330_loc_0x80c6f:
    // 0x80c6f: ADD R11L, -0x9
    movz w16, #0xfff7
    movk w16, #0xffff, lsl #16
    adds w11, w11, w16
    // 0x80c73: MOV EAX, 0xff
    mov w19, #0xff
    // 0x80c78: CMP R11L, 0x100
    cmp w11, #256
    // 0x80c7f: CMOVGE R11L, EAX
    csel w11, w19, w11, ge
    // 0x80c83: MOVSXD RAX, R11L
    sxtw x19, w11
    // 0x80c86: ADD [RDI+4*RAX+0xc408], 0x5
    mov x16, x24
    add x16, x16, x19, lsl #2
    movz x7, #0xc408
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_772
    ldr w17, [x28, x16]
    dmb ishld
    b L_tso_done_772
L_tso_ok_772:
    add x6, x28, x16
    ldapr w17, [x6]
L_tso_done_772:
    adds w17, w17, #5
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_773
    dmb ish
    str w17, [x28, x16]
    b L_tso_done_773
L_tso_ok_773:
    add x6, x28, x16
    stlr w17, [x6]
L_tso_done_773:
    cfinv

L_fn_0x7b330_loc_0x80c8e:
    // 0x80c8e: MOV RCX, [RBP-0x80]
    mov x16, x25
    sub x16, x16, #128
    ldr x21, [x28, x16]
    // 0x80c92: MOV R14L, EBX
    mov w14, w20
    // 0x80c95: MOV RBX, R13
    mov x20, x13
    // 0x80c98: MOV R13, R9
    mov x13, x9

L_fn_0x7b330_loc_0x80c9b:
    // 0x80c9b: AND EBX, 0x7
    mov w16, #0x7
    ands w20, w20, w16
    // 0x80c9e: MOVSXD RAX, R14L
    sxtw x19, w14
    // 0x80ca1: INC RDX
    cset w2, cs
    adds x22, x22, #1
    rmif x2, #63, #2
    // 0x80ca4: SHL RBX, 0xa
    lsl x0, x20, #10
    ubfx x2, x20, #54, #1
    eor x3, x2, x0, lsr #63
    orr x2, x3, x2, lsl #1
    cmn xzr, x0
    rmif x2, #0, #3
    mov x20, x0
    // 0x80ca8: ADD [RDI+4*RAX+0xa004], 0x5
    mov x16, x24
    add x16, x16, x19, lsl #2
    movz x7, #0xa004
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_774
    ldr w17, [x28, x16]
    dmb ishld
    b L_tso_done_774
L_tso_ok_774:
    add x6, x28, x16
    ldapr w17, [x6]
L_tso_done_774:
    adds w17, w17, #5
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_775
    dmb ish
    str w17, [x28, x16]
    b L_tso_done_775
L_tso_ok_775:
    add x6, x28, x16
    stlr w17, [x6]
L_tso_done_775:
    // 0x80cb0: ADD RBX, RDI
    adds x20, x20, x24
    // 0x80cb3: ADD [RBX+4*RAX+0xa404], 0x5
    mov x16, x20
    add x16, x16, x19, lsl #2
    movz x7, #0xa404
    add x16, x16, x7
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_776
    ldr w17, [x28, x16]
    dmb ishld
    b L_tso_done_776
L_tso_ok_776:
    add x6, x28, x16
    ldapr w17, [x6]
L_tso_done_776:
    adds w17, w17, #5
    add x6, x16, #3
    eor x6, x6, x16
    tbz x6, #4, L_tso_ok_777
    dmb ish
    str w17, [x28, x16]
    b L_tso_done_777
L_tso_ok_777:
    add x6, x28, x16
    stlr w17, [x6]
L_tso_done_777:
    // 0x80cbb: CMP RDX, [RBP+0xffffff78]
    mov x16, x25
    sub x16, x16, #136
    ldr x16, [x28, x16]
    cmp x22, x16
    // 0x80cc2: JNE .-472
    b.ne L_fn_0x7b330_loc_0x80af0

L_fn_0x7b330_loc_0x80cc8:
    // 0x80cc8: MOV RBX, RSI
    mov x20, x23
    // 0x80ccb: CALL .+40640
    sub x26, x26, #8
    movz x16, #0xcd0, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x8ab90
    // 0x80cd0: MOV RCX, [RBP-0x68]
    mov x16, x25
    sub x16, x16, #104
    ldr x21, [x28, x16]
    // 0x80cd4: MOV R8, [RBP-0x58]
    mov x16, x25
    sub x16, x16, #88
    ldr x8, [x28, x16]
    // 0x80cd8: MOV R14, [RBP+0xffffff58]
    mov x16, x25
    sub x16, x16, #168
    ldr x14, [x28, x16]
    // 0x80cdf: MOV EAX, R13L
    mov w19, w13
    // 0x80ce2: CMP R13L, ECX
    cmp w13, w21
    // 0x80ce5: MOV R9L, ECX
    mov w9, w21
    // 0x80ce8: JL .-16590
    b.ge L_fn_0x7b330_skip_777
    b L_fn_0x7b330_loc_0x7cc20
L_fn_0x7b330_skip_777:

L_fn_0x7b330_loc_0x80cee:
    // 0x80cee: CMP [RBP+0xfffffdb0], 0x0
    mov x16, x25
    sub x16, x16, #592
    ldr x17, [x28, x16]
    cmp x17, #0
    // 0x80cf6: JNE .+32
    b.ne L_fn_0x7b330_loc_0x80d18

L_fn_0x7b330_loc_0x80cf8:
    // 0x80cf8: JMP .+1538
    b L_fn_0x7b330_loc_0x812ff

L_fn_0x7b330_loc_0x80d00:
    // 0x80d00: MOV EAX, R13L
    mov w19, w13
    // 0x80d03: MOV [RBP+0xffffff64], R13L
    mov x16, x25
    sub x16, x16, #156
    str w13, [x28, x16]
    // 0x80d0a: CMP [RBP+0xfffffdb0], 0x0
    mov x16, x25
    sub x16, x16, #592
    ldr x17, [x28, x16]
    cmp x17, #0
    // 0x80d12: JE .+1511
    b.eq L_fn_0x7b330_loc_0x812ff

L_fn_0x7b330_loc_0x80d18:
    // 0x80d18: MOV RDI, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x24, [x28, x16]
    // 0x80d1c: MOV ESI, 0xd40c
    mov w23, #0xd40c
    // 0x80d21: CALL .-120566
    sub x26, x26, #8
    movz x16, #0xd26, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x63630
    // 0x80d26: CMP [RBP+0xfffffdb0], 0x0
    mov x16, x25
    sub x16, x16, #592
    ldr w17, [x28, x16]
    cmp w17, #0
    // 0x80d2d: MOV R15, R12
    mov x15, x12
    // 0x80d30: JLE .+100
    b.le L_fn_0x7b330_loc_0x80d96

L_fn_0x7b330_loc_0x80d32:
    // 0x80d32: MOV R14, [RBP+0xfffffe38]
    mov x16, x25
    sub x16, x16, #456
    ldr x14, [x28, x16]
    // 0x80d39: MOV EBX, 0x8
    mov w20, #0x8
    // 0x80d3e: XOR R12L, R12L
    eor w12, w12, w12
    tst w12, w12
    // 0x80d41: DATA16 DATA16 DATA16 DATA16 DATA16 CS NOP [RAX+RAX]
    nop
    cfinv

L_fn_0x7b330_loc_0x80d50:
    // 0x80d50: MOV R13, [RBP+0xfffffda0]
    mov x16, x25
    sub x16, x16, #608
    ldr x13, [x28, x16]
    // 0x80d57: MOV RDI, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x24, [x28, x16]
    // 0x80d5b: MOVSXD R14, R14L
    sxtw x14, w14
    // 0x80d5e: MOV R9L, 0x1
    mov w9, #0x1
    // 0x80d64: MOV RSI, R15
    mov x23, x15
    // 0x80d67: MOV RDX, R14
    mov x22, x14
    // 0x80d6a: MOV R8L, [R13+RBX-0x8]
    mov x16, x13
    add x16, x16, x20
    sub x16, x16, #8
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_779
    ldr w8, [x28, x16]
    dmb ishld
    b L_tso_done_779
L_tso_ok_779:
    add x7, x28, x16
    ldapr w8, [x7]
L_tso_done_779:
    // 0x80d6f: MOVSXD RCX, [R13+RBX-0x4]
    mov x16, x13
    add x16, x16, x20
    sub x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_780
    ldrsw x21, [x28, x16]
    dmb ishld
    b L_tso_done_780
L_tso_ok_780:
    add x7, x28, x16
    ldapr w21, [x7]
    sxtw x21, w21
L_tso_done_780:
    // 0x80d74: CALL .+42567
    sub x26, x26, #8
    movz x16, #0xd79, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x8b3c0
    // 0x80d79: ADD R14L, [R13+RBX-0x4]
    mov x16, x13
    add x16, x16, x20
    sub x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_781
    ldr w16, [x28, x16]
    dmb ishld
    b L_tso_done_781
L_tso_ok_781:
    add x7, x28, x16
    ldapr w16, [x7]
L_tso_done_781:
    adds w14, w14, w16
    // 0x80d7e: MOVSXD RAX, [RBP+0xfffffdb0]
    mov x16, x25
    sub x16, x16, #592
    ldrsw x19, [x28, x16]
    // 0x80d85: INC R12
    cset w2, cs
    adds x12, x12, #1
    rmif x2, #63, #2
    // 0x80d88: ADD R14L, [R13+RBX]
    mov x16, x13
    add x16, x16, x20
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_782
    ldr w16, [x28, x16]
    dmb ishld
    b L_tso_done_782
L_tso_ok_782:
    add x7, x28, x16
    ldapr w16, [x7]
L_tso_done_782:
    adds w14, w14, w16
    // 0x80d8d: ADD RBX, 0x10
    adds x20, x20, #16
    // 0x80d91: CMP R12, RAX
    cmp x12, x19
    // 0x80d94: JL .-70
    b.lt L_fn_0x7b330_loc_0x80d50

L_fn_0x7b330_loc_0x80d96:
    // 0x80d96: MOV RAX, [RBP+0xfffffea8]
    mov x16, x25
    sub x16, x16, #344
    ldr x19, [x28, x16]
    // 0x80d9d: MOV EDX, [RBP+0xffffff64]
    mov x16, x25
    sub x16, x16, #156
    ldr w22, [x28, x16]
    // 0x80da3: MOV R14, [RBP+0xfffffbb0]
    mov x16, x25
    sub x16, x16, #1104
    ldr x14, [x28, x16]
    // 0x80daa: MOV RBX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x20, [x28, x16]
    // 0x80dae: MOV R12, R15
    mov x12, x15
    // 0x80db1: SUB EAX, EDX
    subs w19, w19, w22
    // 0x80db3: TEST EAX, EAX
    tst w19, w19
    // 0x80db5: JLE .+26
    cfinv
    b.le L_fn_0x7b330_loc_0x80dd1

L_fn_0x7b330_loc_0x80db7:
    // 0x80db7: MOVSXD RCX, EAX
    sxtw x21, w19
    // 0x80dba: MOVSXD RDX, EDX
    sxtw x22, w22
    // 0x80dbd: MOV R9L, 0x1
    mov w9, #0x1
    // 0x80dc3: MOV RDI, RBX
    mov x24, x20
    // 0x80dc6: MOV RSI, R12
    mov x23, x12
    // 0x80dc9: MOV R8L, R14L
    mov w8, w14
    // 0x80dcc: CALL .+42479
    sub x26, x26, #8
    movz x16, #0xdd1, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x8b3c0

L_fn_0x7b330_loc_0x80dd1:
    // 0x80dd1: MOV R9, [RBP+0xfffffea8]
    mov x16, x25
    sub x16, x16, #344
    ldr x9, [x28, x16]
    // 0x80dd8: MOV R13, [RBP+0xfffffd90]
    mov x16, x25
    sub x16, x16, #624
    ldr x13, [x28, x16]
    // 0x80ddf: MOV [RBP+0xffffff08], 0x4e800000
    movz w17, #0x0
    movk w17, #0x4e80, lsl #16
    mov x16, x25
    sub x16, x16, #248
    str w17, [x28, x16]
    // 0x80de9: LEA RSI, [RBP+0xffffff08]
    mov x16, x25
    sub x16, x16, #248
    mov x23, x16
    // 0x80df0: MOV RDX, RBX
    mov x22, x20
    // 0x80df3: LEA RCX, [RBP+0xfffff950]
    mov x16, x25
    sub x16, x16, #1712
    mov x21, x16
    // 0x80dfa: MOV R8, R12
    mov x8, x12
    // 0x80dfd: MOV RDI, R13
    mov x24, x13
    // 0x80e00: PUSH [RBP+0xfffffe10]
    mov x16, x25
    sub x16, x16, #496
    ldr x16, [x28, x16]
    sub x26, x26, #8
    str x16, [x28, x26]
    // 0x80e06: PUSH RBX
    sub x26, x26, #8
    str x20, [x28, x26]
    // 0x80e07: PUSH [RBP+0xfffffe38]
    mov x16, x25
    sub x16, x16, #456
    ldr x16, [x28, x16]
    sub x26, x26, #8
    str x16, [x28, x26]
    // 0x80e0d: LEA RAX, [RBP+0xfffffda0]
    mov x16, x25
    sub x16, x16, #608
    mov x19, x16
    // 0x80e14: PUSH RAX
    sub x26, x26, #8
    str x19, [x28, x26]
    // 0x80e15: PUSH R14
    sub x26, x26, #8
    str x14, [x28, x26]
    // 0x80e17: PUSH [RBP+0xfffffeb8]
    mov x16, x25
    sub x16, x16, #328
    ldr x16, [x28, x16]
    sub x26, x26, #8
    str x16, [x28, x26]
    // 0x80e1d: PUSH [RBP+0xfffffd88]
    mov x16, x25
    sub x16, x16, #632
    ldr x16, [x28, x16]
    sub x26, x26, #8
    str x16, [x28, x26]
    // 0x80e23: PUSH [RBP+0xffffff58]
    mov x16, x25
    sub x16, x16, #168
    ldr x16, [x28, x16]
    sub x26, x26, #8
    str x16, [x28, x26]
    // 0x80e29: CALL .+42642
    sub x26, x26, #8
    movz x16, #0xe2e, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x8b4c0
    // 0x80e2e: ADD RSP, 0x40
    adds x26, x26, #64
    // 0x80e32: CMP RAX, [RBP+0xfffffe60]
    mov x16, x25
    sub x16, x16, #416
    ldr x16, [x28, x16]
    cmp x19, x16
    // 0x80e39: MOV R14, RAX
    mov x14, x19
    // 0x80e3c: JGE .+114
    b.ge L_fn_0x7b330_loc_0x80eb0

L_fn_0x7b330_loc_0x80e3e:
    // 0x80e3e: MOV RAX, [RBP+0xfffffeb8]
    mov x16, x25
    sub x16, x16, #328
    ldr x19, [x28, x16]
    // 0x80e45: CMP [RAX+0x68], 0x1a820
    mov x16, x19
    add x16, x16, #104
    add x7, x16, #7
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_783
    ldr x17, [x28, x16]
    dmb ishld
    b L_tso_done_783
L_tso_ok_783:
    add x7, x28, x16
    ldapr x17, [x7]
L_tso_done_783:
    movz x0, #0xa820, lsl #0
    movk x0, #0x1, lsl #16
    cmp x17, x0
    // 0x80e4d: JE .+37
    b.eq L_fn_0x7b330_loc_0x80e74

L_fn_0x7b330_loc_0x80e4f:
    // 0x80e4f: MOV RBX, [RBP+0xfffffd98]
    mov x16, x25
    sub x16, x16, #616
    ldr x20, [x28, x16]
    // 0x80e56: MOV RDX, [RBP+0xfffffd40]
    mov x16, x25
    sub x16, x16, #704
    ldr x22, [x28, x16]
    // 0x80e5d: MOV ESI, 0x1a820
    movz w23, #0xa820
    movk w23, #0x1, lsl #16
    // 0x80e62: MOV RDI, RBX
    mov x24, x20
    // 0x80e65: CALL .-103706
    sub x26, x26, #8
    movz x16, #0xe6a, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x67950
    // 0x80e6a: MOV RAX, [RBX]
    mov x16, x20
    add x7, x16, #7
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_784
    ldr x19, [x28, x16]
    dmb ishld
    b L_tso_done_784
L_tso_ok_784:
    add x7, x28, x16
    ldapr x19, [x7]
L_tso_done_784:
    // 0x80e6d: MOV [RAX], -0x1
    movz x17, #0xffff, lsl #0
    movk x17, #0xffff, lsl #16
    movk x17, #0xffff, lsl #32
    movk x17, #0xffff, lsl #48
    mov x16, x19
    add x7, x16, #7
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_785
    dmb ish
    str x17, [x28, x16]
    b L_tso_done_785
L_tso_ok_785:
    add x7, x28, x16
    stlr x17, [x7]
L_tso_done_785:

L_fn_0x7b330_loc_0x80e74:
    // 0x80e74: MOV R13, [RBP+0xfffffd80]
    mov x16, x25
    sub x16, x16, #640
    ldr x13, [x28, x16]
    // 0x80e7b: MOV RCX, [RBP+0xfffffd98]
    mov x16, x25
    sub x16, x16, #616
    ldr x21, [x28, x16]
    // 0x80e82: MOV RSI, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x23, [x28, x16]
    // 0x80e86: MOV EDX, 0xd40c
    mov w22, #0xd40c
    // 0x80e8b: IMUL RAX, R13, 0xd40c
    movz x3, #0xd40c
    mul x0, x13, x3
    smulh x2, x13, x3
    cmp x2, x0, asr #63
    cset w2, ne
    mov x19, x0
    orr w2, w2, w2, lsl #1
    rmif x2, #0, #3
    // 0x80e92: MOV RBX, [RCX]
    mov x16, x21
    add x7, x16, #7
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_786
    ldr x20, [x28, x16]
    dmb ishld
    b L_tso_done_786
L_tso_ok_786:
    add x7, x28, x16
    ldapr x20, [x7]
L_tso_done_786:
    // 0x80e95: LEA RDI, [RBX+RAX+0x8]
    mov x16, x20
    add x16, x16, x19
    add x16, x16, #8
    mov x24, x16
    // 0x80e9a: CALL .+29841505
    sub x26, x26, #8
    movz x16, #0xe9f, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x1cf6700
    // 0x80e9f: MOV EAX, [RBP+0xfffff950]
    mov x16, x25
    sub x16, x16, #1712
    ldr w19, [x28, x16]
    // 0x80ea5: MOV [RBX+4*R13], EAX
    mov x16, x20
    add x16, x16, x13, lsl #2
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_787
    dmb ish
    str w19, [x28, x16]
    b L_tso_done_787
L_tso_ok_787:
    add x7, x28, x16
    stlr w19, [x7]
L_tso_done_787:
    // 0x80ea9: MOV R13, [RBP+0xfffffd90]
    mov x16, x25
    sub x16, x16, #624
    ldr x13, [x28, x16]

L_fn_0x7b330_loc_0x80eb0:
    // 0x80eb0: MOV RAX, [RBP+0x28]
    mov x16, x25
    add x16, x16, #40
    ldr x19, [x28, x16]
    // 0x80eb4: Prefix(0xc5) Prefix(0xfa) VMOVSS X0, [RBP-0xf8]
    mov x16, x25
    sub x16, x16, #248
    movi v0.16b, #0
    ldr s0, [x28, x16]
    movi v16.16b, #0
    // 0x80ebc: MOV R10, [RBP+0xfffffeb8]
    mov x16, x25
    sub x16, x16, #328
    ldr x10, [x28, x16]
    // 0x80ec3: Prefix(0xc5) Prefix(0xf8) VUCOMISS X0, [RAX]
    str q16, [sp, #-16]!
    mov x16, x19
    ldr s16, [x28, x16]
    fcmp s0, s16
    cset w2, vs
    axflag
    rmif x2, #0, #1
    ldr q16, [sp], #16
    // 0x80ec7: JAE .+56
    b.cs L_fn_0x7b330_loc_0x80f01

L_fn_0x7b330_loc_0x80ec9:
    // 0x80ec9: MOV EAX, [RBP+0xfffff950]
    mov x16, x25
    sub x16, x16, #1712
    ldr w19, [x28, x16]
    // 0x80ecf: MOV RCX, [RBP+0x20]
    mov x16, x25
    add x16, x16, #32
    ldr x21, [x28, x16]
    // 0x80ed3: MOV RDI, [RBP+0xfffffde8]
    mov x16, x25
    sub x16, x16, #536
    ldr x24, [x28, x16]
    // 0x80eda: MOV RSI, [RBP+0xffffff58]
    mov x16, x25
    sub x16, x16, #168
    ldr x23, [x28, x16]
    // 0x80ee1: MOV RDX, R14
    mov x22, x14
    // 0x80ee4: MOV [RCX], EAX
    mov x16, x21
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_788
    dmb ish
    str w19, [x28, x16]
    b L_tso_done_788
L_tso_ok_788:
    add x7, x28, x16
    stlr w19, [x7]
L_tso_done_788:
    // 0x80ee6: MOV RCX, [RBP+0x28]
    mov x16, x25
    add x16, x16, #40
    ldr x21, [x28, x16]
    // 0x80eea: Prefix(0xc5) Prefix(0xfa) VMOVSS [RCX], X0
    mov x16, x21
    str s0, [x28, x16]
    // 0x80eee: CALL .+29841421
    sub x26, x26, #8
    movz x16, #0xef3, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x1cf6700
    // 0x80ef3: MOV R10, [RBP+0xfffffeb8]
    mov x16, x25
    sub x16, x16, #328
    ldr x10, [x28, x16]
    // 0x80efa: MOV [RBP+0xfffffe20], R14
    mov x16, x25
    sub x16, x16, #480
    str x14, [x28, x16]

L_fn_0x7b330_loc_0x80f01:
    // 0x80f01: MOV RBX, [RBP+0xfffffd80]
    mov x16, x25
    sub x16, x16, #640
    ldr x20, [x28, x16]
    // 0x80f08: MOV R14, [RBP+0xffffff58]
    mov x16, x25
    sub x16, x16, #168
    ldr x14, [x28, x16]
    // 0x80f0f: MOV RCX, [RBP-0x68]
    mov x16, x25
    sub x16, x16, #104
    ldr x21, [x28, x16]
    // 0x80f13: JMP .+443
    b L_fn_0x7b330_loc_0x810d3

L_fn_0x7b330_loc_0x80f20:
    // 0x80f20: SUB RSP, 0x8
    subs x26, x26, #8
    // 0x80f24: MOV R9, [RBP+0xfffffee8]
    mov x16, x25
    sub x16, x16, #280
    ldr x9, [x28, x16]
    // 0x80f2b: MOV RCX, [RBP+0xfffffde8]
    mov x16, x25
    sub x16, x16, #536
    ldr x21, [x28, x16]
    // 0x80f32: MOV R8, [RBP+0x10]
    mov x16, x25
    add x16, x16, #16
    ldr x8, [x28, x16]
    // 0x80f36: LEA RAX, [RBP+0xfffffda0]
    mov x16, x25
    sub x16, x16, #608
    mov x19, x16
    // 0x80f3d: LEA RDI, [RBP+0xfffffdf0]
    mov x16, x25
    sub x16, x16, #528
    mov x24, x16
    // 0x80f44: LEA RSI, [RBP+0xfffffe80]
    mov x16, x25
    sub x16, x16, #384
    mov x23, x16
    // 0x80f4b: PUSH RAX
    sub x26, x26, #8
    str x19, [x28, x26]
    // 0x80f4c: PUSH R13
    sub x26, x26, #8
    str x13, [x28, x26]
    // 0x80f4e: PUSH [RBP+0xfffffde0]
    mov x16, x25
    sub x16, x16, #544
    ldr x16, [x28, x16]
    sub x26, x26, #8
    str x16, [x28, x26]
    // 0x80f54: PUSH [RBP+0x18]
    mov x16, x25
    add x16, x16, #24
    ldr x16, [x28, x16]
    sub x26, x26, #8
    str x16, [x28, x26]
    // 0x80f57: PUSH [RBP+0xfffffea8]
    mov x16, x25
    sub x16, x16, #344
    ldr x16, [x28, x16]
    sub x26, x26, #8
    str x16, [x28, x26]
    // 0x80f5d: PUSH R12
    sub x26, x26, #8
    str x12, [x28, x26]
    // 0x80f5f: PUSH [RBP+0xfffffdd0]
    mov x16, x25
    sub x16, x16, #560
    ldr x16, [x28, x16]
    sub x26, x26, #8
    str x16, [x28, x26]
    // 0x80f65: PUSH R10
    sub x26, x26, #8
    str x10, [x28, x26]
    // 0x80f67: PUSH 0x8
    sub x26, x26, #8
    movz x16, #0x8
    str x16, [x28, x26]
    // 0x80f69: CALL .+36578
    sub x26, x26, #8
    movz x16, #0xf6e, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x89e50
    // 0x80f6e: ADD RSP, 0x50
    adds x26, x26, #80
    // 0x80f72: CMP RAX, [RBP+0xfffffe60]
    mov x16, x25
    sub x16, x16, #416
    ldr x16, [x28, x16]
    cmp x19, x16
    // 0x80f79: MOV RCX, RAX
    mov x21, x19
    // 0x80f7c: MOV [RBP+0xfffffe20], RAX
    mov x16, x25
    sub x16, x16, #480
    str x19, [x28, x16]
    // 0x80f83: JGE .+314
    b.ge L_fn_0x7b330_loc_0x810c3

L_fn_0x7b330_loc_0x80f89:
    // 0x80f89: MOV EBX, [RBP+0xfffffe80]
    mov x16, x25
    sub x16, x16, #384
    ldr w20, [x28, x16]
    // 0x80f8f: MOV RAX, [RBP+0x20]
    mov x16, x25
    add x16, x16, #32
    ldr x19, [x28, x16]
    // 0x80f93: MOV RCX, [RBP+0x28]
    mov x16, x25
    add x16, x16, #40
    ldr x21, [x28, x16]
    // 0x80f97: MOV [RAX], EBX
    mov x16, x19
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_789
    dmb ish
    str w20, [x28, x16]
    b L_tso_done_789
L_tso_ok_789:
    add x7, x28, x16
    stlr w20, [x7]
L_tso_done_789:
    // 0x80f99: MOV EAX, [RBP+0xfffffdf0]
    mov x16, x25
    sub x16, x16, #528
    ldr w19, [x28, x16]
    // 0x80f9f: MOV [RCX], EAX
    mov x16, x21
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_790
    dmb ish
    str w19, [x28, x16]
    b L_tso_done_790
L_tso_ok_790:
    add x7, x28, x16
    stlr w19, [x7]
L_tso_done_790:
    // 0x80fa1: MOV RCX, [RBP+0xfffffe08]
    mov x16, x25
    sub x16, x16, #504
    ldr x21, [x28, x16]
    // 0x80fa8: CMP [RCX+0x4], 0x7
    mov x16, x21
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_791
    ldr w17, [x28, x16]
    dmb ishld
    b L_tso_done_791
L_tso_ok_791:
    add x7, x28, x16
    ldapr w17, [x7]
L_tso_done_791:
    cmp w17, #7
    // 0x80fac: JG .-21297
    b.le L_fn_0x7b330_skip_791
    b L_fn_0x7b330_loc_0x7bc81
L_fn_0x7b330_skip_791:

L_fn_0x7b330_loc_0x80fb2:
    // 0x80fb2: MOV [RBP+0xffffff08], 0x4e800000
    movz w17, #0x0
    movk w17, #0x4e80, lsl #16
    mov x16, x25
    sub x16, x16, #248
    str w17, [x28, x16]
    // 0x80fbc: SUB RSP, 0x8
    subs x26, x26, #8
    // 0x80fc0: MOV RDX, [RBP+0xfffffd48]
    mov x16, x25
    sub x16, x16, #696
    ldr x22, [x28, x16]
    // 0x80fc7: MOV R8, [RBP+0xfffffd88]
    mov x16, x25
    sub x16, x16, #632
    ldr x8, [x28, x16]
    // 0x80fce: MOV R15, R14
    mov x15, x14
    // 0x80fd1: LEA RAX, [RBP+0xfffffda0]
    mov x16, x25
    sub x16, x16, #608
    mov x19, x16
    // 0x80fd8: MOV R9L, 0x8
    mov w9, #0x8
    // 0x80fde: LEA RDI, [RBP+0xffffff08]
    mov x16, x25
    sub x16, x16, #248
    mov x24, x16
    // 0x80fe5: LEA RSI, [RBP+0xfffff950]
    mov x16, x25
    sub x16, x16, #1712
    mov x23, x16
    // 0x80fec: MOV RCX, R14
    mov x21, x14
    // 0x80fef: PUSH RAX
    sub x26, x26, #8
    str x19, [x28, x26]
    // 0x80ff0: PUSH [RBP+0xfffffd90]
    mov x16, x25
    sub x16, x16, #624
    ldr x16, [x28, x16]
    sub x26, x26, #8
    str x16, [x28, x26]
    // 0x80ff6: PUSH [RBP+0xfffffde0]
    mov x16, x25
    sub x16, x16, #544
    ldr x16, [x28, x16]
    sub x26, x26, #8
    str x16, [x28, x26]
    // 0x80ffc: PUSH [RBP+0x18]
    mov x16, x25
    add x16, x16, #24
    ldr x16, [x28, x16]
    sub x26, x26, #8
    str x16, [x28, x26]
    // 0x80fff: PUSH [RBP+0xfffffea8]
    mov x16, x25
    sub x16, x16, #344
    ldr x16, [x28, x16]
    sub x26, x26, #8
    str x16, [x28, x26]
    // 0x81005: PUSH R12
    sub x26, x26, #8
    str x12, [x28, x26]
    // 0x81007: PUSH [RBP+0xfffffdd0]
    mov x16, x25
    sub x16, x16, #560
    ldr x16, [x28, x16]
    sub x26, x26, #8
    str x16, [x28, x26]
    // 0x8100d: PUSH [RBP+0xfffffeb8]
    mov x16, x25
    sub x16, x16, #328
    ldr x16, [x28, x16]
    sub x26, x26, #8
    str x16, [x28, x26]
    // 0x81013: PUSH [RBP+0xfffffe10]
    mov x16, x25
    sub x16, x16, #496
    ldr x16, [x28, x16]
    sub x26, x26, #8
    str x16, [x28, x26]
    // 0x81019: CALL .+36402
    sub x26, x26, #8
    movz x16, #0x101e, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x89e50
    // 0x8101e: ADD RSP, 0x50
    adds x26, x26, #80
    // 0x81022: CMP RAX, [RBP+0xfffffe60]
    mov x16, x25
    sub x16, x16, #416
    ldr x16, [x28, x16]
    cmp x19, x16
    // 0x81029: JGE .-21400
    b.lt L_fn_0x7b330_skip_792
    b L_fn_0x7b330_loc_0x7bc97
L_fn_0x7b330_skip_792:

L_fn_0x7b330_loc_0x8102f:
    // 0x8102f: MOV RCX, [RBP+0x28]
    mov x16, x25
    add x16, x16, #40
    ldr x21, [x28, x16]
    // 0x81033: Prefix(0xc5) Prefix(0xfa) VMOVSS X0, [RBP-0xf8]
    mov x16, x25
    sub x16, x16, #248
    movi v0.16b, #0
    ldr s0, [x28, x16]
    movi v16.16b, #0
    // 0x8103b: MOV R13, [RBP-0x58]
    mov x16, x25
    sub x16, x16, #88
    ldr x13, [x28, x16]
    // 0x8103f: MOV R14, RAX
    mov x14, x19
    // 0x81042: Prefix(0xc5) Prefix(0xf8) VUCOMISS X0, [RCX]
    str q16, [sp, #-16]!
    mov x16, x21
    ldr s16, [x28, x16]
    fcmp s0, s16
    cset w2, vs
    axflag
    rmif x2, #0, #1
    ldr q16, [sp], #16
    // 0x81046: JAE .-21425
    b.cc L_fn_0x7b330_skip_793
    b L_fn_0x7b330_loc_0x7bc9b
L_fn_0x7b330_skip_793:

L_fn_0x7b330_loc_0x8104c:
    // 0x8104c: MOV EBX, [RBP+0xfffff950]
    mov x16, x25
    sub x16, x16, #1712
    ldr w20, [x28, x16]
    // 0x81052: MOV RAX, [RBP+0x20]
    mov x16, x25
    add x16, x16, #32
    ldr x19, [x28, x16]
    // 0x81056: MOV RCX, [RBP+0x28]
    mov x16, x25
    add x16, x16, #40
    ldr x21, [x28, x16]
    // 0x8105a: MOV RDI, [RBP+0xfffffde8]
    mov x16, x25
    sub x16, x16, #536
    ldr x24, [x28, x16]
    // 0x81061: MOV RSI, R15
    mov x23, x15
    // 0x81064: MOV RDX, R14
    mov x22, x14
    // 0x81067: MOV [RAX], EBX
    mov x16, x19
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_795
    dmb ish
    str w20, [x28, x16]
    b L_tso_done_795
L_tso_ok_795:
    add x7, x28, x16
    stlr w20, [x7]
L_tso_done_795:
    // 0x81069: Prefix(0xc5) Prefix(0xfa) VMOVSS [RCX], X0
    mov x16, x21
    str s0, [x28, x16]
    // 0x8106d: CALL .+29841038
    sub x26, x26, #8
    movz x16, #0x1072, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x1cf6700
    // 0x81072: MOV RDI, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x24, [x28, x16]
    // 0x81076: MOV RSI, [RBP+0xfffffd48]
    mov x16, x25
    sub x16, x16, #696
    ldr x23, [x28, x16]
    // 0x8107d: MOV EDX, 0xd40c
    mov w22, #0xd40c
    // 0x81082: CALL .+29841017
    sub x26, x26, #8
    movz x16, #0x1087, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x1cf6700
    // 0x81087: MOV [RBP+0xfffffe80], EBX
    mov x16, x25
    sub x16, x16, #384
    str w20, [x28, x16]
    // 0x8108d: MOV [RBP+0xfffffe20], R14
    mov x16, x25
    sub x16, x16, #480
    str x14, [x28, x16]
    // 0x81094: MOV RAX, [RBP+0xfffffeb8]
    mov x16, x25
    sub x16, x16, #328
    ldr x19, [x28, x16]
    // 0x8109b: MOV R14, R15
    mov x14, x15
    // 0x8109e: CMP [RAX+0x4], 0x6
    mov x16, x19
    add x16, x16, #4
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_796
    ldr w17, [x28, x16]
    dmb ishld
    b L_tso_done_796
L_tso_ok_796:
    add x7, x28, x16
    ldapr w17, [x7]
L_tso_done_796:
    cmp w17, #6
    // 0x810a2: JG .-21497
    b.le L_fn_0x7b330_skip_796
    b L_fn_0x7b330_loc_0x7bcaf
L_fn_0x7b330_skip_796:

L_fn_0x7b330_loc_0x810a8:
    // 0x810a8: CMP [RAX], 0xc
    mov x16, x19
    add x7, x16, #3
    eor x7, x7, x16
    tbz x7, #4, L_tso_ok_798
    ldr w17, [x28, x16]
    dmb ishld
    b L_tso_done_798
L_tso_ok_798:
    add x7, x28, x16
    ldapr w17, [x7]
L_tso_done_798:
    cmp w17, #12
    // 0x810ab: JE .-21506
    b.ne L_fn_0x7b330_skip_798
    b L_fn_0x7b330_loc_0x7bcaf
L_fn_0x7b330_skip_798:

L_fn_0x7b330_loc_0x810b1:
    // 0x810b1: MOV R15, R14
    mov x15, x14
    // 0x810b4: CMP [RBP-0x74], 0x8
    mov x16, x25
    sub x16, x16, #116
    ldr w17, [x28, x16]
    cmp w17, #8
    // 0x810b8: JGE .-21208
    b.lt L_fn_0x7b330_skip_799
    b L_fn_0x7b330_loc_0x7bde6
L_fn_0x7b330_skip_799:

L_fn_0x7b330_loc_0x810be:
    // 0x810be: JMP .-21178
    b L_fn_0x7b330_loc_0x7be09

L_fn_0x7b330_loc_0x810c3:
    // 0x810c3: MOV RAX, [RBP+0xfffffea0]
    mov x16, x25
    sub x16, x16, #352
    ldr x19, [x28, x16]
    // 0x810ca: MOV R10, [RBP+0xfffffeb8]
    mov x16, x25
    sub x16, x16, #328
    ldr x10, [x28, x16]
    // 0x810d1: MOV ECX, EAX
    mov w21, w19

L_fn_0x7b330_loc_0x810d3:
    // 0x810d3: MOV RDX, [RBP-0x30]
    mov x16, x25
    sub x16, x16, #48
    ldr x22, [x28, x16]
    // 0x810d7: ADD [RBP+0xfffffbb8], 0xd40c
    mov x16, x25
    sub x16, x16, #1096
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x810e2: ADD [RBP+0xfffffbc0], 0xd40c
    mov x16, x25
    sub x16, x16, #1088
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x810ed: ADD [RBP+0xfffffbc8], 0xd40c
    mov x16, x25
    sub x16, x16, #1080
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x810f8: ADD [RBP+0xfffffbd0], 0xd40c
    mov x16, x25
    sub x16, x16, #1072
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x81103: ADD [RBP+0xfffffbd8], 0xd40c
    mov x16, x25
    sub x16, x16, #1064
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x8110e: ADD [RBP+0xfffffbe0], 0xd40c
    mov x16, x25
    sub x16, x16, #1056
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x81119: ADD [RBP+0xfffffbe8], 0xd40c
    mov x16, x25
    sub x16, x16, #1048
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x81124: ADD [RBP+0xfffffbf0], 0xd40c
    mov x16, x25
    sub x16, x16, #1040
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x8112f: ADD [RBP+0xfffffbf8], 0xd40c
    mov x16, x25
    sub x16, x16, #1032
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x8113a: ADD [RBP+0xfffffc00], 0xd40c
    mov x16, x25
    sub x16, x16, #1024
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x81145: ADD [RBP+0xfffffc08], 0xd40c
    mov x16, x25
    sub x16, x16, #1016
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x81150: ADD [RBP+0xfffffc10], 0xd40c
    mov x16, x25
    sub x16, x16, #1008
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x8115b: ADD [RBP+0xfffffc18], 0xd40c
    mov x16, x25
    sub x16, x16, #1000
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x81166: ADD [RBP+0xfffffc20], 0xd40c
    mov x16, x25
    sub x16, x16, #992
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x81171: ADD [RBP+0xfffffc28], 0xd40c
    mov x16, x25
    sub x16, x16, #984
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x8117c: ADD [RBP+0xfffffc30], 0xd40c
    mov x16, x25
    sub x16, x16, #976
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x81187: ADD [RBP+0xfffffc38], 0xd40c
    mov x16, x25
    sub x16, x16, #968
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x81192: ADD [RBP+0xfffffc40], 0xd40c
    mov x16, x25
    sub x16, x16, #960
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x8119d: ADD [RBP+0xfffffc48], 0xd40c
    mov x16, x25
    sub x16, x16, #952
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x811a8: ADD [RBP+0xfffffc50], 0xd40c
    mov x16, x25
    sub x16, x16, #944
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x811b3: ADD [RBP+0xfffffc58], 0xd40c
    mov x16, x25
    sub x16, x16, #936
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x811be: ADD [RBP+0xfffffc60], 0xd40c
    mov x16, x25
    sub x16, x16, #928
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x811c9: ADD [RBP+0xfffffc68], 0xd40c
    mov x16, x25
    sub x16, x16, #920
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x811d4: ADD [RBP+0xfffffc70], 0xd40c
    mov x16, x25
    sub x16, x16, #912
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x811df: ADD [RBP+0xfffffc78], 0xd40c
    mov x16, x25
    sub x16, x16, #904
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x811ea: ADD [RBP+0xfffffc80], 0xd40c
    mov x16, x25
    sub x16, x16, #896
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x811f5: ADD [RBP+0xfffffc88], 0xd40c
    mov x16, x25
    sub x16, x16, #888
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x81200: ADD [RBP+0xfffffc90], 0xd40c
    mov x16, x25
    sub x16, x16, #880
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x8120b: ADD [RBP+0xfffffc98], 0xd40c
    mov x16, x25
    sub x16, x16, #872
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x81216: ADD [RBP+0xfffffca0], 0xd40c
    mov x16, x25
    sub x16, x16, #864
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x81221: ADD [RBP+0xfffffca8], 0xd40c
    mov x16, x25
    sub x16, x16, #856
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x8122c: ADD [RBP+0xfffffcb0], 0xd40c
    mov x16, x25
    sub x16, x16, #848
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x81237: ADD [RBP+0xfffffcb8], 0xd40c
    mov x16, x25
    sub x16, x16, #840
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x81242: ADD [RBP+0xfffffcc0], 0xd40c
    mov x16, x25
    sub x16, x16, #832
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x8124d: ADD [RBP+0xfffffcc8], 0xd40c
    mov x16, x25
    sub x16, x16, #824
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x81258: ADD [RBP+0xfffffcd0], 0xd40c
    mov x16, x25
    sub x16, x16, #816
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x81263: ADD [RBP+0xfffffcd8], 0xd40c
    mov x16, x25
    sub x16, x16, #808
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x8126e: ADD [RBP+0xfffffce0], 0xd40c
    mov x16, x25
    sub x16, x16, #800
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x81279: ADD [RBP+0xfffffce8], 0xd40c
    mov x16, x25
    sub x16, x16, #792
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x81284: ADD [RBP+0xfffffcf0], 0xd40c
    mov x16, x25
    sub x16, x16, #784
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x8128f: ADD [RBP+0xfffffcf8], 0xd40c
    mov x16, x25
    sub x16, x16, #776
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x8129a: ADD [RBP+0xfffffd00], 0xd40c
    mov x16, x25
    sub x16, x16, #768
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x812a5: ADD [RBP+0xfffffd08], 0xd40c
    mov x16, x25
    sub x16, x16, #760
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x812b0: ADD [RBP+0xfffffd10], 0xd40c
    mov x16, x25
    sub x16, x16, #752
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x812bb: ADD [RBP+0xfffffd18], 0xd40c
    mov x16, x25
    sub x16, x16, #744
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x812c6: ADD [RBP+0xfffffd20], 0xd40c
    mov x16, x25
    sub x16, x16, #736
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x812d1: ADD [RBP+0xfffffd28], 0xd40c
    mov x16, x25
    sub x16, x16, #728
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x812dc: ADD [RBP+0xfffffd30], 0xd40c
    mov x16, x25
    sub x16, x16, #720
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x812e7: ADD [RBP+0xfffffd38], 0xd40c
    mov x16, x25
    sub x16, x16, #712
    ldr x17, [x28, x16]
    movz x0, #0xd40c
    adds x17, x17, x0
    str x17, [x28, x16]
    // 0x812f2: INC RBX
    cset w2, cs
    adds x20, x20, #1
    rmif x2, #63, #2
    // 0x812f5: CMP RBX, 0x2
    cmp x20, #2
    // 0x812f9: JB .-22031
    b.cs L_fn_0x7b330_skip_800
    b L_fn_0x7b330_loc_0x7bcf0
L_fn_0x7b330_skip_800:

L_fn_0x7b330_loc_0x812ff:
    // 0x812ff: MOV RAX, [RBP+0xfffffb80]
    mov x16, x25
    sub x16, x16, #1152
    ldr x19, [x28, x16]
    // 0x81306: MOV RBX, [RBP+0xfffffe20]
    mov x16, x25
    sub x16, x16, #480
    ldr x20, [x28, x16]

L_fn_0x7b330_loc_0x8130d:
    // 0x8130d: MOV RDI, RAX
    mov x24, x19
    // 0x81310: CALL .-121445
    sub x26, x26, #8
    movz x16, #0x1315, lsl #0
    movk x16, #0x8, lsl #16
    str x16, [x28, x26]
    bl _fn_0x638b0
    // 0x81315: MOV RAX, RBX
    mov x19, x20
    // 0x81318: ADD RSP, 0x6b8
    adds x26, x26, #1720
    // 0x8131f: POP RBX
    ldr x20, [x28, x26]
    add x26, x26, #8
    // 0x81320: POP R12
    ldr x12, [x28, x26]
    add x26, x26, #8
    // 0x81322: POP R13
    ldr x13, [x28, x26]
    add x26, x26, #8
    // 0x81324: POP R14
    ldr x14, [x28, x26]
    add x26, x26, #8
    // 0x81326: POP R15
    ldr x15, [x28, x26]
    add x26, x26, #8
    // 0x81328: POP RBP
    ldr x25, [x28, x26]
    add x26, x26, #8
    // 0x81329: RET
    ldr x16, [x28, x26]
    add x26, x26, #8
    ldr x30, [sp], #16
    ret
    cfinv
    ldr x30, [sp], #16
    ret

