.text
.global test_enter_trampoline
// guest, site, rdi, rsi, rdx
 test_enter_trampoline:
 stp x19,x20,[sp,#-96]!
 stp x21,x22,[sp,#16]
 stp x23,x24,[sp,#32]
 stp x25,x26,[sp,#48]
 stp x27,x28,[sp,#64]
 stp x29,x30,[sp,#80]
 mov x28,x0
 mov x25,x0
 mov x27,#0x777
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
 movi v0.16b,#0x11
 movi v1.16b,#0x22
 movi v2.16b,#0x33
 movi v3.16b,#0x44
 movi v4.16b,#0x55
 movi v5.16b,#0x66
 movi v6.16b,#0x77
 movi v7.16b,#0x88
 mov x0,#42
 mov x16,#0xa0000000
 msr nzcv,x16
 bl _recomp_call_shim
 mov x0,x19
 ldp x29,x30,[sp,#80]
 ldp x27,x28,[sp,#64]
 ldp x25,x26,[sp,#48]
 ldp x23,x24,[sp,#32]
 ldp x21,x22,[sp,#16]
 ldp x19,x20,[sp],#96
 ret
