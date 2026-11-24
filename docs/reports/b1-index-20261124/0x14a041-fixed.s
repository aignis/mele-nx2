.section .text
.global _fn_0x10
_fn_0x10:
    // 0x14a041: Prefix(0xc5) Prefix(0xf8) VMOVUPS X2, [RSI+RBP]
    mov x16, x23
    add x16, x16, x25
    ldr q2, [x28, x16]
    dmb ishld
    movi v18.16b, #0
