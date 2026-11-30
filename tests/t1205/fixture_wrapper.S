.text
.global fixture_run
fixture_run:
 stp x19,x30,[sp,#-16]!
 mov x19,#8
 bl _fn_0x100
 ldp x19,x30,[sp],#16
 ret
.global _recomp_indirect_call
_recomp_indirect_call:
 br x16
.global _recomp_indirect_jump
_recomp_indirect_jump:
 br x16
.section .note.GNU-stack,"",%progbits
