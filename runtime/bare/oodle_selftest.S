// P-D37: Core.xxx block 0 (Leviathan, 25087 -> 208380 bytes) for the boot self-test.
    .section .rodata
    .globl oodle_test_start
    .p2align 4
oodle_test_start:
    .incbin "V:/masseffect/me1-sw2/data/oodle/core_blk0.bin"
    .globl oodle_test_end
oodle_test_end:
