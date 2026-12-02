// Minimal snapshot of the return pattern reviewed in runtime/bare/dispatch_guest.S.
// Intentionally incorrect; the runner expects it to hang AFTER the target returns.
.text
.globl _recomp_indirect_call
_recomp_indirect_call:
    str x30, [sp, #-16]!
    str x0, [sp, #-16]!
    bl recomp_lookup_guest
    ldr x1, [sp], #16
    ldr x30, [sp], #16
    cbz x0, 9f
    blr x0
    ret
9:
    mov x0, x1
    b _recomp_dispatch_external

.globl _recomp_indirect_jump
_recomp_indirect_jump:
    str x30, [sp, #-16]!
    str x0, [sp, #-16]!
    bl recomp_lookup_guest
    ldr x1, [sp], #16
    ldr x30, [sp], #16
    cbz x0, 9f
    br x0
9:
    mov x0, x1
    b _recomp_dispatch_external
