// Test reference, not a replacement installed into DeepSeek's runtime.
// Preserve incoming LR THROUGH the guest target, and live volatile guest state
// around the AAPCS C lookup. x19-x28 are preserved by that C lookup's ABI.
.text
.macro SAVE
    sub sp, sp, #608
    stp x29, x30, [sp]
    str x0, [sp, #16]
    mrs x2, nzcv
    str x2, [sp, #24]
    stp x8, x9, [sp, #32]
    stp x10, x11, [sp, #48]
    stp x12, x13, [sp, #64]
    stp x14, x15, [sp, #80]
    stp q0, q1, [sp, #96]
    stp q2, q3, [sp, #128]
    stp q4, q5, [sp, #160]
    stp q6, q7, [sp, #192]
    stp q8, q9, [sp, #224]
    stp q10, q11, [sp, #256]
    stp q12, q13, [sp, #288]
    stp q14, q15, [sp, #320]
    stp q16, q17, [sp, #352]
    stp q18, q19, [sp, #384]
    stp q20, q21, [sp, #416]
    stp q22, q23, [sp, #448]
    stp q24, q25, [sp, #480]
    stp q26, q27, [sp, #512]
    stp q28, q29, [sp, #544]
    stp q30, q31, [sp, #576]
.endm
.macro RESTORE_LIVE
    ldp q0, q1, [sp, #96]
    ldp q2, q3, [sp, #128]
    ldp q4, q5, [sp, #160]
    ldp q6, q7, [sp, #192]
    ldp q8, q9, [sp, #224]
    ldp q10, q11, [sp, #256]
    ldp q12, q13, [sp, #288]
    ldp q14, q15, [sp, #320]
    ldp q16, q17, [sp, #352]
    ldp q18, q19, [sp, #384]
    ldp q20, q21, [sp, #416]
    ldp q22, q23, [sp, #448]
    ldp q24, q25, [sp, #480]
    ldp q26, q27, [sp, #512]
    ldp q28, q29, [sp, #544]
    ldp q30, q31, [sp, #576]
    ldp x8, x9, [sp, #32]
    ldp x10, x11, [sp, #48]
    ldp x12, x13, [sp, #64]
    ldp x14, x15, [sp, #80]
    ldr x0, [sp, #16] // guest address for fallback, separate from host target x16
    ldr x2, [sp, #24]
    msr nzcv, x2
.endm
.macro RELEASE
    ldp x29, x30, [sp]
    add sp, sp, #608
.endm

.globl _recomp_indirect_call
_recomp_indirect_call:
    SAVE
    bl recomp_lookup_guest
    mov x16, x0
    RESTORE_LIVE
    cbz x16, 9f
    blr x16
    RELEASE // incoming LR survives until AFTER the target returns
    ret
9:
    RELEASE
    b _recomp_dispatch_external

.globl _recomp_indirect_jump
_recomp_indirect_jump:
    SAVE
    bl recomp_lookup_guest
    mov x16, x0
    RESTORE_LIVE
    RELEASE
    cbz x16, 9f
    br x16
9:
    b _recomp_dispatch_external
