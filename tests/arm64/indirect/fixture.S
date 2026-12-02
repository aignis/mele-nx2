.text
.macro UART ch
    mov x2, #0x09000000
    mov w3, #\ch
    str w3, [x2]
.endm

// A legal host lookup: clobbers AAPCS volatile registers/flags, not x19-x28/d8-d15.
.globl recomp_lookup_guest
recomp_lookup_guest:
    adrp x1, lookup_count
    add x1, x1, :lo12:lookup_count
    ldr x2, [x1]
    add x2, x2, #1
    str x2, [x1]
    UART 76 // L
    UART 10
    cmp x0, #0x100
    b.eq 1f
    cmp x0, #0x200
    b.eq 2f
    mov x0, #0
    b 3f
1:
    adrp x0, fixture_target
    add x0, x0, :lo12:fixture_target
    b 3f
2:
    adrp x0, fixture_nested
    add x0, x0, :lo12:fixture_nested
3:
    adrp x1, lookup_clobber
    ldr x1, [x1, :lo12:lookup_clobber]
    cbz x1, 4f
    mov x8, #0xdead
    mov x9, #0xdead
    mov x10, #0xdead
    mov x11, #0xdead
    mov x12, #0xdead
    mov x13, #0xdead
    mov x14, #0xdead
    mov x15, #0xdead
    movi v0.16b, #0xaa
    movi v16.16b, #0xbb
4:
    mov x1, #1
    cmp x1, #0 // changes NZCV to 0x20000000, intentionally
    ret

.macro CAPTURE
    adrp x2, seen
    add x2, x2, :lo12:seen
    stp x8, x9, [x2]
    stp x12, x24, [x2, #16]
    stp x23, x26, [x2, #32]
    stp x27, x28, [x2, #48]
    fmov x3, d0
    str x3, [x2, #64]
    mov x3, v16.d[0]
    str x3, [x2, #72]
    mrs x3, nzcv
    str x3, [x2, #80]
.endm
fixture_target:
    CAPTURE
    adrp x1, target_count
    ldr x2, [x1, :lo12:target_count]
    add x2, x2, #1
    str x2, [x1, :lo12:target_count]
    UART 84 // T: proves the negative fixture reached a target before hanging
    UART 10
    mov x19, #0x1234
    ret

fixture_nested:
    str x30, [sp, #-16]!
    mov x0, #0x100
    bl _recomp_indirect_call
    add x19, x19, #1
    ldr x30, [sp], #16
    ret

.globl _recomp_dispatch_external
_recomp_dispatch_external:
    CAPTURE
    adrp x1, external_target
    str x0, [x1, :lo12:external_target]
    adrp x1, external_count
    ldr x2, [x1, :lo12:external_count]
    add x2, x2, #1
    str x2, [x1, :lo12:external_count]
    mov x19, #0xbeef
    ret

.macro INVOKE name, helper
.globl \name
\name:
    stp x19, x20, [sp, #-96]!
    stp x21, x22, [sp, #16]
    stp x23, x24, [sp, #32]
    stp x25, x26, [sp, #48]
    stp x27, x28, [sp, #64]
    stp x29, x30, [sp, #80]
    mov x8, #8
    mov x9, #9
    mov x12, #12
    mov x24, #24
    mov x23, #23
    mov x26, #26
    mov x27, #27
    mov x28, #28
    mov x1, #0x55
    fmov d0, x1
    mov x1, #0x66
    mov v16.d[0], x1
    mov x1, #0x60000000
    msr nzcv, x1
    adrp x1, sp_before
    mov x2, sp
    str x2, [x1, :lo12:sp_before]
    bl \helper
    adrp x1, sp_after
    mov x2, sp
    str x2, [x1, :lo12:sp_after]
    mov x0, x19
    ldp x29, x30, [sp, #80]
    ldp x27, x28, [sp, #64]
    ldp x25, x26, [sp, #48]
    ldp x23, x24, [sp, #32]
    ldp x21, x22, [sp, #16]
    ldp x19, x20, [sp], #96
    ret
.endm
INVOKE invoke_call, _recomp_indirect_call
INVOKE invoke_jump, _recomp_indirect_jump
