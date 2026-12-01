.text
.p2align 2
.global target,_recomp_indirect_call,_recomp_indirect_jump,base_call,hook_call
 target:
 _recomp_indirect_call:
 _recomp_indirect_jump:
 ret
base_call:
 stp x29,x30,[sp,#-16]!
 mov x0,#0x2000
 bl _recomp_indirect_call
 ldp x29,x30,[sp],#16
 ret
hook_call:
 stp x29,x30,[sp,#-16]!
 mov x0,#0x2000
 mov x1,#0x1000
 mov x2,#0x1008
 bl _lift_bounded_call
 ldp x29,x30,[sp],#16
 ret
.section .note.GNU-stack,"",@progbits
