.text
.global run_reference
run_reference:
 stp x19,x20,[sp,#-144]!
 stp x21,x22,[sp,#16]
 stp x23,x24,[sp,#32]
 stp x25,x26,[sp,#48]
 stp x27,x28,[sp,#64]
 stp x29,x30,[sp,#80]
 str x1,[sp,#96]
 mov x28,x0
 mov x27,#0xf000
 movk x27,#0x2fe,lsl #16
 ldp x26,x25,[x2]
 ldp x20,x14,[x2,#16]
 ldp x15,x24,[x2,#32]
 ldp x23,x19,[x2,#48]
// SLICE
 ldr x1,[sp,#96]
 stp x26,x25,[x1]
 stp x20,x14,[x1,#16]
 stp x15,x24,[x1,#32]
 stp x23,x19,[x1,#48]
 ldp x29,x30,[sp,#80]
 ldp x27,x28,[sp,#64]
 ldp x25,x26,[sp,#48]
 ldp x23,x24,[sp,#32]
 ldp x21,x22,[sp,#16]
 ldp x19,x20,[sp],#144
 ret
