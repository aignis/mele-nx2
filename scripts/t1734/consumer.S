.text
.global asm_context
asm_context:
 stp x29,x30,[sp,#-16]!
 bl _recomp_guest_context_v2
 mov x0,x16
 ldp x29,x30,[sp],#16
 ret
.global asm_flags
asm_flags:
 stp x29,x30,[sp,#-16]!
 bl _recomp_guest_context_v2
 mov x6,x16
 dmb ish
 strb w0,[x6,#0x9c]
 dmb ish
 strb w0,[x6,#0x9d]
 dmb ish
 strb w0,[x6,#0x9e]
 ldrb w0,[x6,#0x9c]
 ldp x29,x30,[sp],#16
 ret
.global fixture_guest
fixture_guest:
 stp x29,x30,[sp,#-16]!
 bl nested_hook
 mov x19,#0
 ldp x29,x30,[sp],#16
 ret
.global pf_bridge
pf_bridge:
 add x30,x30,#16
 ret
.section .note.GNU-stack,"",%progbits
