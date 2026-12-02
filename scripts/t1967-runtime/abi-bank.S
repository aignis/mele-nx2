// Freestanding AArch64 directed ABI bank, shared by original and hook-free wrappers.
.text
.global _start
_start:
    adrp x9, saved_sp
    mov x10, sp
    str x10, [x9, :lo12:saved_sp]
.Lagain:
    .irp n,19,20,21,22,23,24,25,26,27,28,29
    mov x\n, #\n
    .endr
    .irp n,8,9,10,11,12,13,14,15
    mov x9, #(0x800+\n)
    fmov d\n, x9
    .endr
    mov x9, #0x1000000
    msr fpcr, x9
    mov x9, #0x8000000
    msr fpsr, x9
    adrp x9, context
    add x9, x9, :lo12:context
    mov x10, #0xa0000000
    str x10, [x9, #0x330]
    adrp x0, guest
    add x0, x0, :lo12:guest
    adrp x1, guest_stack
    add x1, x1, :lo12:guest_stack
    mov x9, #0xfeed
    str x9, [x1, #1024]
    mov x9, #0xbeef
    str x9, [x1, #1008]
    mov x2, #0x1234
    mov x3, #1024
    adrp x9, cases
    ldr x4, [x9, :lo12:cases]
    add x4, x4, #17
    mov x5, #23
    mov x6, #31
    bl call_guest_cb
    adrp x9, cases
    ldr x9, [x9, :lo12:cases]
    add x9, x9, #71
    cmp x0, x9
    b.ne fail
    .irp n,19,20,21,22,23,24,25,26,27,28,29
    cmp x\n, #\n
    b.ne fail
    .endr
    .irp n,8,9,10,11,12,13,14,15
    fmov x9, d\n
    cmp x9, #(0x800+\n)
    b.ne fail
    .endr
    adrp x9, saved_sp
    ldr x9, [x9, :lo12:saved_sp]
    mov x10, sp
    cmp x9, x10
    b.ne fail
    mrs x9, fpcr
    mov x10, #0x1000000
    cmp x9, x10
    b.ne fail
    mrs x9, fpsr
    mov x10, #0x8000000
    cmp x9, x10
    b.ne fail
    adrp x9, context
    add x9, x9, :lo12:context
    ldr x9, [x9, #0x330]
    mov x10, #0x60000000
    cmp x9, x10
    b.ne fail
    adrp x9, guest_stack
    add x9, x9, :lo12:guest_stack
    ldr x10, [x9, #1024]
    mov x11, #0xfeed
    cmp x10, x11
    b.ne fail
    ldr x10, [x9, #1008]
    mov x11, #0xbeef
    cmp x10, x11
    b.ne fail
    adrp x9, cases
    ldr x10, [x9, :lo12:cases]
    add x10, x10, #1
    str x10, [x9, :lo12:cases]
    cmp x10, #128
    b.ne .Lagain
    adrp x9, hooks
    ldr x9, [x9, :lo12:hooks]
    cmp x9, #(128*EXPECT_HOOK)
    b.ne fail
    mov x0, #1
    adrp x1, message
    add x1, x1, :lo12:message
    mov x2, #28
    mov x8, #64
    svc #0
    mov x0, #0
    b exit
fail:
    mov x0, #1
exit:
    mov x8, #93
    svc #0
// Runtime context ABI: return pointer in x16, preserve x17/NZCV.
.global _recomp_guest_context_v2
_recomp_guest_context_v2:
    adrp x16, context
    add x16, x16, :lo12:context
    ret
// Model only the removed hook's inline payload/return contract, not profiler behavior.
.global pf_bridge
pf_bridge:
    adrp x9, hooks
    ldr x10, [x9, :lo12:hooks]
    add x10, x10, #1
    str x10, [x9, :lo12:hooks]
    add x30, x30, #16
    ret
guest:
    mrs x9, nzcv
    mov x10, #0xa0000000
    cmp x9, x10
    b.ne fail
    adrp x9, guest_stack
    add x9, x9, :lo12:guest_stack
    cmp x28, x9
    b.ne fail
    mov x9, #0x1234
    cmp x27, x9
    b.ne fail
    cmp x26, #1016
    b.ne fail
    ldr x10, [x28, x26]
    cbnz x10, fail
    adrp x9, cases
    ldr x9, [x9, :lo12:cases]
    add x9, x9, #17
    cmp x24, x9
    b.ne fail
    cmp x23, #23
    b.ne fail
    cmp x22, #31
    b.ne fail
    add x19, x24, x23
    add x19, x19, x22
    add x26, x26, #8  // lifted RET pops its dummy return slot
    .irp n,20,21,22,23,24,25,26,27,28,29
    mov x\n, #0x777
    .endr
    .irp n,8,9,10,11,12,13,14,15
    fmov d\n, xzr
    .endr
    msr fpcr, xzr
    msr fpsr, xzr
    mov x9, #0x60000000
    msr nzcv, x9
    ret
.section .rodata
message: .ascii "ABI_GUEST_CALLBACK_PASS 128\n"
.bss
.balign 16
context: .skip 0x340
guest_stack: .skip 2048
saved_sp: .skip 8
cases: .skip 8
hooks: .skip 8
.section .note.GNU-stack,"",@progbits
