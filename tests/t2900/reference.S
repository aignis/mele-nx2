.text
.global run_reference
run_reference:
 stp x19,x20,[sp,#-96]!
 stp x24,x26,[sp,#16]
 stp x27,x28,[sp,#32]
 stp x29,x30,[sp,#48]
 str x1,[sp,#64]
 mov x28,x0
 mov x26,#0x80000
 sub x26,x26,#8
 mov x24,#0
 mov x27,#0
 bl _fn_0x2782100
 ldr x1,[sp,#64]
 stp x19,x26,[x1]
 ldp x29,x30,[sp,#48]
 ldp x27,x28,[sp,#32]
 ldp x24,x26,[sp,#16]
 ldp x19,x20,[sp],#96
 ret
