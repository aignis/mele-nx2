// SPDX-License-Identifier: GPL-2.0-or-later
// Opt-in bridge-only expansion of guest_context.S ABI v2. Re-read active TLS
// at every boundary, including return after callback context rebinding.
#pragma once
.macro LIFT_BRIDGE_HOST_TP
#ifdef __SWITCH__
    mrs x16, tpidrro_el0
    ldr x16, [x16, #504]
#else
    mrs x16, tpidr_el0
#endif
.endm
.macro LIFT_LOAD_CONTEXT_V2
#if defined(__linux__) || defined(__SWITCH__)
    LIFT_BRIDGE_HOST_TP
    add x16, x16, #:tprel_hi12:lift_host_active_context_v2
    add x16, x16, #:tprel_lo12_nc:lift_host_active_context_v2
    ldr x16, [x16]
    cbnz x16, .Lbridge_context_ready\@
    LIFT_BRIDGE_HOST_TP
    add x16, x16, #:tprel_hi12:lift_host_main_context_v2
    add x16, x16, #:tprel_lo12_nc:lift_host_main_context_v2
#else
    adrp x16, lift_host_active_context_v2
    ldr x16, [x16, :lo12:lift_host_active_context_v2]
    cbnz x16, .Lbridge_context_ready\@
    adrp x16, lift_host_main_context_v2
    add x16, x16, :lo12:lift_host_main_context_v2
#endif
.Lbridge_context_ready\@:
.endm
.macro LIFT_BRIDGE_CONTEXT
#if defined(LIFT_INLINE_BRIDGE_CONTEXT) && LIFT_INLINE_BRIDGE_CONTEXT
    LIFT_LOAD_CONTEXT_V2
#else
    bl _recomp_guest_context_v2
#endif
.endm
