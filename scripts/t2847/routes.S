// Test ABI wrapper: guest result x19 -> AAPCS x0.
.text
.global probe_call
probe_call:
 stp x19,x30,[sp,#-16]!
 bl _recomp_indirect_call
 mov x0,x19
 ldp x19,x30,[sp],#16
 ret
.global probe_jump
probe_jump:
 stp x19,x30,[sp,#-16]!
 bl _recomp_indirect_jump
 mov x0,x19
 ldp x19,x30,[sp],#16
 ret
.global target_a,target_b,host_target,_recomp_dispatch_external
target_a:
 mov x19,#111
 ret
target_b:
 mov x19,#222
 ret
host_target:
 mov x19,#333
 ret
_recomp_dispatch_external:
 mov x19,x0
 ret
