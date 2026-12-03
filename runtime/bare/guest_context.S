#include "guest_context_abi.h"
// SPDX-License-Identifier: GPL-2.0-or-later
// ABI v2: x16 output only; no calls, stack, vectors, FP or NZCV writes.
// Switch sequence matches linked libnx __aarch64_read_tp (ThreadVars TP at TLS+504).
#include "guest_context_inline_asm.h"
.text
.global _recomp_guest_context_v2
.p2align 2
_recomp_guest_context_v2:
    LIFT_LOAD_CONTEXT_V2
    ret
