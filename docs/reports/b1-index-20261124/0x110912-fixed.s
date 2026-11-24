.section .text
.global _fn_0x10
_fn_0x10:
    // 0x110912: Prefix(0xc5) Prefix(0xf8) VMOVUPS [RDI+RBP+0x14], X0
    mov x16, x24
    add x16, x16, x25
    add x16, x16, #20
    dmb ish
    str q0, [x28, x16]
