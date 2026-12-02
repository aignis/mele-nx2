// SPDX-License-Identifier: GPL-2.0-or-later
// Host prefix mirrors are materialized at canonical C=!CF boundaries.
// Scratch x5 only. Preserves NZCV; PF/AF/DF already live in this host context.
.macro LIFT_MATERIALIZE_GUEST_FLAGS ctx, flags
    str \flags, [\ctx, #0x330]
    ubfx x5, \flags, #29, #1
    eor x5, x5, #1
    strb w5, [\ctx, #0x98]
    ubfx x5, \flags, #30, #1
    strb w5, [\ctx, #0x99]
    ubfx x5, \flags, #31, #1
    strb w5, [\ctx, #0x9a]
    ubfx x5, \flags, #28, #1
    strb w5, [\ctx, #0x9b]
.endm
