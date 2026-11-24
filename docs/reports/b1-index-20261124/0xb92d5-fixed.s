.section .text
.global _fn_0x10
_fn_0x10:
    // 0xb92d5: MOV [RSP+RBP-0x20], BL
    mov x16, x26
    add x16, x16, x25
    sub x16, x16, #32
    dmb ish
    strb w20, [x28, x16]
