/* Custom resumable AArch64 exception entry for T3983 R2 page-fault probe.
 *
 * Horizon OS invokes __libnx_exception_entry(x0=error_desc, x1=ThreadExceptionFrameA64*).
 * - x0..x8, lr, sp, elr_el1, pstate, afsr0, afsr1, esr, far are in [x1].
 * - x9..x29 and q0..q31 are live from the faulting thread.
 * If the fault is an expected write-watch Data Abort inside [watch_start, watch_end),
 * we call svcSetMemoryPermission(page, 0x1000, Perm_Rw), restore all GPRs, and
 * resume the faulting instruction with svcReturnFromException(0).
 * Otherwise, we safely reject the exception via svcReturnFromException(0xf801).
 */
.section .text.__libnx_exception_entry, "ax", %progbits
.global __libnx_exception_entry
.type __libnx_exception_entry, %function
.align 2

__libnx_exception_entry:
    /* x1 == NULL or error_desc != ThreadExceptionDesc_Other (0x101) -> not ours */
    cbz     x1, .Lnot_ours
    cmp     x0, #0x101
    b.ne    .Lnot_ours

    adrp    x2, g_r2_pf_state
    add     x2, x2, :lo12:g_r2_pf_state

    /* Check watch_active != 0 */
    ldr     w3, [x2, #0]
    cbz     w3, .Lnot_ours

    /* Check far in [watch_start, watch_end) */
    ldr     x3, [x1, #0x70]             /* frame->far */
    ldr     x4, [x2, #8]                /* watch_start */
    ldr     x5, [x2, #16]               /* watch_end */
    cmp     x3, x4
    b.lo    .Lnot_ours
    cmp     x3, x5
    b.hs    .Lnot_ours

    /* Check fault_count < fault_limit */
    ldr     w4, [x2, #4]                /* fault_limit */
    ldr     x5, [x2, #24]               /* fault_count */
    cmp     x5, x4
    b.hs    .Lnot_ours

    /* Page-align FAR and guard against immediate re-fault on same page */
    and     x4, x3, #~0xfff
    ldr     x5, [x2, #48]               /* last_page */
    cmp     x4, x5
    b.eq    .Lnot_ours

    /* Save x9..x29 and locals on stack (208 bytes, 16-byte aligned); never touch FP/NEON */
    sub     sp, sp, #208
    stp     x9,  x10, [sp, #0]
    stp     x11, x12, [sp, #16]
    stp     x13, x14, [sp, #32]
    stp     x15, x16, [sp, #48]
    stp     x17, x18, [sp, #64]
    stp     x19, x20, [sp, #80]
    stp     x21, x22, [sp, #96]
    stp     x23, x24, [sp, #112]
    stp     x25, x26, [sp, #128]
    stp     x27, x28, [sp, #144]
    stp     x29, x1,  [sp, #160]
    stp     x2,  x3,  [sp, #176]        /* state, far */
    stp     x4,  x0,  [sp, #192]        /* page, error_desc */

    /* svcSetMemoryPermission(page, 0x1000, Perm_Rw=3) */
    mov     x0, x4
    mov     x1, #0x1000
    mov     w2, #3
    svc     #0x2

    /* Reload saved state/far/page/error_desc */
    ldp     x2,  x3,  [sp, #176]
    ldp     x4,  x5,  [sp, #192]
    cbnz    w0, .Lsvc_failed

    ldr     x1, [sp, #168]              /* frame */
    ldr     x6, [x2, #24]               /* fault_count */
    add     x6, x6, #1
    str     x6, [x2, #24]
    str     x4, [x2, #48]               /* last_page */
    str     x3, [x2, #56]               /* last_far */
    ldr     x6, [x1, #0x58]             /* frame->elr_el1 */
    str     x6, [x2, #64]               /* last_elr */
    ldr     w6, [x1, #0x6c]             /* frame->esr */
    str     w6, [x2, #72]               /* last_esr */
    str     wzr, [x2, #76]              /* last_svc_rc = 0 */
    str     x5, [x2, #80]               /* last_error_desc */
    dmb     ish

    /* Restore x9..x29 and resume faulting instruction via svcReturnFromException(0) */
    ldp     x9,  x10, [sp, #0]
    ldp     x11, x12, [sp, #16]
    ldp     x13, x14, [sp, #32]
    ldp     x15, x16, [sp, #48]
    ldp     x17, x18, [sp, #64]
    ldp     x19, x20, [sp, #80]
    ldp     x21, x22, [sp, #96]
    ldp     x23, x24, [sp, #112]
    ldp     x25, x26, [sp, #128]
    ldp     x27, x28, [sp, #144]
    ldr     x29, [sp, #160]
    add     sp, sp, #208

    mov     w0, wzr
    svc     #0x28
    b       .

.Lsvc_failed:
    str     w0, [x2, #76]               /* last_svc_rc */
    ldr     x6, [x2, #40]               /* svc_fail_count */
    add     x6, x6, #1
    str     x6, [x2, #40]
    ldp     x9,  x10, [sp, #0]
    ldp     x11, x12, [sp, #16]
    ldp     x13, x14, [sp, #32]
    ldp     x15, x16, [sp, #48]
    ldp     x17, x18, [sp, #64]
    ldp     x19, x20, [sp, #80]
    ldp     x21, x22, [sp, #96]
    ldp     x23, x24, [sp, #112]
    ldp     x25, x26, [sp, #128]
    ldp     x27, x28, [sp, #144]
    ldr     x29, [sp, #160]
    add     sp, sp, #208

.Lnot_ours:
    adrp    x2, g_r2_pf_state
    add     x2, x2, :lo12:g_r2_pf_state
    ldr     x3, [x2, #32]               /* unhandled_count */
    add     x3, x3, #1
    str     x3, [x2, #32]
    mov     w0, #0xf801
    svc     #0x28
    b       .

.size __libnx_exception_entry, . - __libnx_exception_entry
