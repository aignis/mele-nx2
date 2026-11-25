/* SPDX-License-Identifier: MIT
 * Translated base-RBP shape: x25 points at flag; data is [RBP-128], flag is [RBP].
 * RBP is never established from guest RSP.
 * x28 = guest base (zero for this stand-alone native arena). Offsets separate
 * data, flag and ack by 128 bytes. Preserve AAPCS callee-saved x25/x28.
 */
.text
.macro ENTER
 stp x25, x28, [sp, #-16]!
 add x25, x0, #128
 mov x28, xzr
.endm
.macro EXIT
 ldp x25, x28, [sp], #16
 ret
.endm
.macro PUBLISH name, mode
.global \name
.type \name, %function
\name:
 ENTER
 sub x16, x25, #128
.if \mode == 2
 dmb ish
.endif
 str x1, [x28, x16]
 mov x16, x25
.if \mode == 1
 add x7, x28, x16
 stlr x1, [x7]
.else
.if \mode == 2
 dmb ish
.endif
 str x1, [x28, x16]
.endif
 EXIT
.size \name, .-\name
.endm
.macro OBSERVE name, mode
.global \name
.type \name, %function
\name:
 ENTER
 mov x16, x25
.if \mode == 1
 add x7, x28, x16
 ldapr x0, [x7]
.else
 ldr x0, [x28, x16]
.if \mode == 2
 dmb ishld
.endif
.endif
 sub x16, x25, #128
 ldr x1, [x28, x16]
.if \mode == 2
 dmb ishld
.endif
 EXIT
.size \name, .-\name
.endm
PUBLISH b1_publish_weak, 0
PUBLISH b1_publish_release, 1
PUBLISH b1_publish_fenced, 2
OBSERVE b1_observe_weak, 0
OBSERVE b1_observe_acquire, 1
OBSERVE b1_observe_fenced, 2
.section .note.GNU-stack,"",%progbits
