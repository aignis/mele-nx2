// Independent RAM attribute experiment. MODE: 0=MMU off, 1=Normal, 2=Device.
.section .text.boot,"ax"
.globl _start
_start:
    adrp x0, __stack_top
    add x0, x0, :lo12:__stack_top
    mov sp, x0
    adrp x0, vectors
    add x0, x0, :lo12:vectors
    msr vbar_el1, x0
    isb
    mrs x0, cpacr_el1
    orr x0, x0, #(3 << 20)
    msr cpacr_el1, x0
    isb
    mrs x0, sctlr_el1
    bic x0, x0, #2
    msr sctlr_el1, x0
    isb
#if MODE != 0
    // TTBR0: 4-KiB granule, 32-bit VA, level-1 blocks. Identity map UART and RAM.
    adrp x1, table
    add x1, x1, :lo12:table
    mov x2, #0x401
    str x2, [x1]                 // 0..1 GiB: Device, AF=1
    mov x2, #0x705              // RAM: AttrIndx=1, AF=1, inner shareable
    movk x2, #0x4000, lsl #16
    str x2, [x1, #8]            // 1..2 GiB: identity block, includes code/stack
    mov x2, #0x401
    movk x2, #0x4000, lsl #16
    str x2, [x1, #16]           // 2..3 GiB: Device alias of the same RAM
    mov x2, #0xff00             // MAIR: Device-nGnRnE at 0, Normal WB at 1
    msr mair_el1, x2
    mov x2, #0x3520
    movk x2, #0x80, lsl #16     // T0SZ=32, WBWA walks, inner shareable, EPD1
    msr tcr_el1, x2
    msr ttbr0_el1, x1
    dsb sy
    isb
    tlbi vmalle1
    dsb sy
    isb
    mrs x0, sctlr_el1
    orr x0, x0, #1
    msr sctlr_el1, x0
    isb
#endif
    adrp x0, begin_message
    add x0, x0, :lo12:begin_message
    bl print
    adrp x1, buffer
    add x1, x1, :lo12:buffer
#if MODE == 2
    mov x2, #0x40000000
    add x1, x1, x2              // Same physical bytes through the Device alias
#endif
    add x1, x1, #8              // Q access aligned to 8, deliberately not 16
    movi v0.16b, #0x5a
    str q0, [x1]
    ldr q1, [x1]
    umov x2, v1.d[0]
    mov x3, #0x5a5a
    movk x3, #0x5a5a, lsl #16
    movk x3, #0x5a5a, lsl #32
    movk x3, #0x5a5a, lsl #48
    cmp x2, x3
    b.ne failure
    // VMOVUPS can be byte-aligned too. Check a second address with offset 1.
    sub x1, x1, #7
    str q0, [x1]
    ldr q1, [x1]
    umov x2, v1.d[0]
    cmp x2, x3
    b.ne failure
    adrp x0, pass_message
    add x0, x0, :lo12:pass_message
    bl print
    mov x2, #0
    b exit
failure:
    mov x2, #1
exit:
    sub sp, sp, #16
    mov x1, #0x26
    movk x1, #2, lsl #16
    stp x1, x2, [sp]
    mov x1, sp
    mov x0, #0x20
    hlt #0xf000
1:  wfi
    b 1b
print:
    mov x4, #0x09000000
1:  ldrb w5, [x0], #1
    cbz w5, 2f
    str w5, [x4]
    b 1b
2:  ret
.balign 2048
vectors:
.rept 16
    b exception
    .space 124
.endr
exception:
    mrs x0, esr_el1
    lsr x1, x0, #26
    cmp x1, #0x25               // Data Abort at current EL
    b.ne unexpected
    tbz x0, #6, unexpected     // WnR must indicate the attempted STR
    and x0, x0, #0x3f
    cmp x0, #0x21              // Alignment fault
    b.ne unexpected
    adrp x0, alignment_message
    add x0, x0, :lo12:alignment_message
    bl print
    mov x2, #1
    b exit
unexpected:
    adrp x0, unexpected_message
    add x0, x0, :lo12:unexpected_message
    bl print
    mov x2, #2
    b exit
.section .rodata
begin_message: .asciz "BEGIN unaligned Q\n"
pass_message: .asciz "RESULT: PASS\n"
alignment_message: .asciz "EXPECTED ALIGNMENT: EC=0x25 WnR=1 DFSC=0x21\n"
unexpected_message: .asciz "UNEXPECTED EXCEPTION\n"
.section .bss
.balign 4096
table: .skip 4096
.balign 16
buffer: .skip 64
