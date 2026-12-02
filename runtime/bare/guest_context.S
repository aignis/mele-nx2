#include "guest_context_abi.h"
// SPDX-License-Identifier: GPL-2.0-or-later
// ABI v2: x16 output only; no calls, stack, vectors, FP or NZCV writes.
// Switch sequence matches linked libnx __aarch64_read_tp (ThreadVars TP at TLS+504).
.macro LIFT_HOST_TP
#ifdef __SWITCH__
    mrs x16, tpidrro_el0
    ldr x16, [x16, #504]
#else
    mrs x16, tpidr_el0
#endif
.endm
.text
.global _recomp_guest_context_v2
.p2align 2
_recomp_guest_context_v2:
#if defined(__linux__) || defined(__SWITCH__)
    LIFT_HOST_TP
    add x16, x16, #:tprel_hi12:lift_host_active_context_v2
    add x16, x16, #:tprel_lo12_nc:lift_host_active_context_v2
    ldr x16, [x16]
    cbnz x16, 1f
    LIFT_HOST_TP
    add x16, x16, #:tprel_hi12:lift_host_main_context_v2
    add x16, x16, #:tprel_lo12_nc:lift_host_main_context_v2
#else
    adrp x16, lift_host_active_context_v2
    ldr x16, [x16, :lo12:lift_host_active_context_v2]
    cbnz x16, 1f
    adrp x16, lift_host_main_context_v2
    add x16, x16, :lo12:lift_host_main_context_v2
#endif
1:
    ret
