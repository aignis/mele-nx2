    ldr d9, [x28, x16]
    movi v25.16b, #0
    // 0xa39786: Prefix(0xc5) Prefix(0xfa) VMOVSS X6, [RDI+0x28]
    mov x16, x24
    add x16, x16, #40
    movi v6.16b, #0
    ldr s6, [x28, x16]
    movi v22.16b, #0
    // 0xa3978b: MOV R13, RSI
    mov x13, x23
    // 0xa3978e: MOV [RBP+0xffffff18], RDI
    mov x16, x25
    sub x16, x16, #232
    str x24, [x28, x16]
    // 0xa39795: Prefix(0xc4) Prefix(0xc1) Prefix(0x7a) VCVTSI2SS X0, X0, R8L
    scvtf s30, w8
    mov v0.s[0], v30.s[0]
    movi v16.16b, #0
    // 0xa3979a: MOV RDX, RAX
    mov x22, x19
    // 0xa3979d: MOV RSI, RAX
    mov x23, x19
