// SPDX-License-Identifier: GPL-2.0-or-later
#include "guest_context_asm.h"
#if defined(LIFT_SAFE_DISPATCH) && LIFT_SAFE_DISPATCH
#if !defined(LIFT_SAFE_TEST_ONLY) && !defined(LIFT_SAFE_CERTIFIED_SESSION) && (!defined(LIFT_SAFE_PARTIAL_MODE) || !LIFT_SAFE_PARTIAL_MODE)
#error Safe bridge ON requires certified producer/session contracts
#endif
.text
.p2align 2
.global _lift_bounded_call
.global _lift_bounded_jump_live
_lift_bounded_call:
mov x3,#1
b .Lsafe_save
_lift_bounded_jump_live:
mov x3,#2
.Lsafe_save:
sub sp,sp,#752
stp x29,x30,[sp]
stp x0,x1,[sp,#16]
stp x2,x3,[sp,#32]
mrs x16,nzcv
str x16,[sp,#48]
mrs x16,fpcr
str x16,[sp,#56]
mrs x16,fpsr
str x16,[sp,#64]
add x16,sp,#752
str x16,[sp,#72]
str x19,[sp,#80]
str x21,[sp,#88]
str x22,[sp,#96]
str x20,[sp,#104]
str x26,[sp,#112]
str x25,[sp,#120]
str x23,[sp,#128]
str x24,[sp,#136]
str x8,[sp,#144]
str x9,[sp,#152]
str x10,[sp,#160]
str x11,[sp,#168]
str x12,[sp,#176]
str x13,[sp,#184]
str x14,[sp,#192]
str x15,[sp,#200]
stp q0,q1,[sp,#208]
stp q2,q3,[sp,#240]
stp q4,q5,[sp,#272]
stp q6,q7,[sp,#304]
stp q8,q9,[sp,#336]
stp q10,q11,[sp,#368]
stp q12,q13,[sp,#400]
stp q14,q15,[sp,#432]
stp q16,q17,[sp,#464]
stp q18,q19,[sp,#496]
stp q20,q21,[sp,#528]
stp q22,q23,[sp,#560]
stp q24,q25,[sp,#592]
stp q26,q27,[sp,#624]
stp q28,q29,[sp,#656]
stp q30,q31,[sp,#688]
bl _recomp_guest_context_v2
mov x4,x16
ldr x3,[sp,#48]
// NZCV is raw 127 state: do not infer canonical CF here.
ldrb w3,[x4,#0x9c]
ldrb w5,[x4,#0x9d]
orr x3,x3,x5,lsl #8
ldrb w5,[x4,#0x9e]
orr x3,x3,x5,lsl #16
str x3,[sp,#744]
str xzr,[sp,#720]
str xzr,[sp,#728]
str xzr,[sp,#736]
mov x0,sp
bl lift_bounded_resolve_frame
str x0,[sp,#720]
str x1,[sp,#728]
cbz x0,.Lsafe_unresolved
// Restore host-owned PF/AF/DF even if resolver/callback modified TLS.
bl _recomp_guest_context_v2
ldr x3,[sp,#744]
strb w3,[x16,#0x9c]
lsr x3,x3,#8
strb w3,[x16,#0x9d]
lsr x3,x3,#8
strb w3,[x16,#0x9e]
ldr x0,[sp,#16]
ldr x19,[sp,#80]
ldr x21,[sp,#88]
ldr x22,[sp,#96]
ldr x20,[sp,#104]
ldr x26,[sp,#112]
ldr x25,[sp,#120]
ldr x23,[sp,#128]
ldr x24,[sp,#136]
ldr x8,[sp,#144]
ldr x9,[sp,#152]
ldr x10,[sp,#160]
ldr x11,[sp,#168]
ldr x12,[sp,#176]
ldr x13,[sp,#184]
ldr x14,[sp,#192]
ldr x15,[sp,#200]
ldp q0,q1,[sp,#208]
ldp q2,q3,[sp,#240]
ldp q4,q5,[sp,#272]
ldp q6,q7,[sp,#304]
ldp q8,q9,[sp,#336]
ldp q10,q11,[sp,#368]
ldp q12,q13,[sp,#400]
ldp q14,q15,[sp,#432]
ldp q16,q17,[sp,#464]
ldp q18,q19,[sp,#496]
ldp q20,q21,[sp,#528]
ldp q22,q23,[sp,#560]
ldp q24,q25,[sp,#592]
ldp q26,q27,[sp,#624]
ldp q28,q29,[sp,#656]
ldp q30,q31,[sp,#688]
ldr x16,[sp,#56]
msr fpcr,x16
ldr x16,[sp,#64]
msr fpsr,x16
ldr x17,[sp,#48]
msr nzcv,x17
ldr x16,[sp,#720]
ldr x17,[sp,#40]
tbz x17,#1,.Lsafe_call_target
ldr x17,[sp,#728]
tbz x17,#1,.Lsafe_tail_entry
ldp x29,x30,[sp]
add sp,sp,#752
br x16
.Lsafe_tail_entry:
ldp x29,x30,[sp]
add sp,sp,#752
ldr x30,[sp],#16
br x16
.Lsafe_call_target:
blr x16
ldp x29,x30,[sp]
add sp,sp,#752
ret
.Lsafe_unresolved:
mov x0,sp
bl lift_safe_unresolved
brk #0
#endif
.section .note.GNU-stack,"",@progbits
