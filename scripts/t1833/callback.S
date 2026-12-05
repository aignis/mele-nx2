.text
.global callback_strlen
callback_strlen:
 stp x29,x30,[sp,#-16]!
 sub x26,x26,#8
 str xzr,[x28,x26]
 mov x0,#42
 mov x1,#0x1000
 bl _recomp_call_shim
 add x26,x26,#8
 ldp x29,x30,[sp],#16
 ret
