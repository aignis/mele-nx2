.text
.global run_reference
run_reference:
 stp x19,x20,[sp,#-128]!
 stp x21,x22,[sp,#16]
 stp x23,x24,[sp,#32]
 stp x25,x26,[sp,#48]
 stp x27,x28,[sp,#64]
 stp x29,x30,[sp,#80]
 str x1,[sp,#96]
 mov x28,x0
 mov x26,#0x80000
 mov x25,#0x90000
// SLICE
 ldr x1,[sp,#96]
 stp x19,x26,[x1]
 ldp x29,x30,[sp,#80]
 ldp x27,x28,[sp,#64]
 ldp x25,x26,[sp,#48]
 ldp x23,x24,[sp,#32]
 ldp x21,x22,[sp,#16]
 ldp x19,x20,[sp],#128
 ret
