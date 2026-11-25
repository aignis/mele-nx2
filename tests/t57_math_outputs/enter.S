.text
.global t57_enter_trampoline
// guest, site, rdi, rsi, rdx
 t57_enter_trampoline:
 stp x19,x20,[sp,#-112]!
 stp x21,x22,[sp,#16]
 stp x23,x24,[sp,#32]
 stp x25,x26,[sp,#48]
 stp x27,x28,[sp,#64]
 stp x29,x30,[sp,#80]
 str x5,[sp,#96]
 ldr d0,[x5,#16]
 mov x28,x0
 mov x24,x2
 mov x23,x3
 mov x22,x4
 mov x26,#0x100
 mov x8,#8
 mov x9,#9
 mov x10,#10
 mov x11,#11
 mov x12,#12
 mov x13,#13
 mov x14,#14
 mov x15,#15
 mov x0,#42
 mov x16,#0xa0000000
 msr nzcv,x16
 bl _recomp_call_shim
 mrs x16,nzcv
 mov x17,#0xa0000000
 cmp x16,x17
 b.ne 1f
 cmp x8,#8
 b.ne 1f
 cmp x9,#9
 b.ne 1f
 cmp x10,#10
 b.ne 1f
 cmp x11,#11
 b.ne 1f
 cmp x12,#12
 b.ne 1f
 cmp x13,#13
 b.ne 1f
 cmp x14,#14
 b.ne 1f
 cmp x15,#15
 b.ne 1f
 cmp x26,#0x108
 b.ne 1f
 ldr x5,[sp,#96]
 str x19,[x5]
 str d0,[x5,#16]
 mov x0,x19
 b 2f
1: mov x0,#0xffff
2: ldp x29,x30,[sp,#80]
 ldp x27,x28,[sp,#64]
 ldp x25,x26,[sp,#48]
 ldp x23,x24,[sp,#32]
 ldp x21,x22,[sp,#16]
 ldp x19,x20,[sp],#112
 ret

.section .note.GNU-stack,"",%progbits
