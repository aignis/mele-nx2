// Test adapter extends the real call_guest_cb with an initial guest RCX.
.text
.global probe_call8
probe_call8:
 stp x21,x30,[sp,#-16]!
 mov x21,x7
 bl call_guest_cb
 ldp x21,x30,[sp],#16
 ret
.global probe_guest_shim
probe_guest_shim:
 str x30,[sp,#-16]!
 sub x26,x26,#8
 str xzr,[x28,x26]
 mov x0,#1
 mov x1,#0x1234
 bl _recomp_call_shim
 adrp x0,probe_seen_sp
 add x0,x0,:lo12:probe_seen_sp
 str x26,[x0]
 fmov x1,d0
 adrp x0,probe_seen_float
 add x0,x0,:lo12:probe_seen_float
 str x1,[x0]
 add x26,x26,#8
 ldr x30,[sp],#16
 ret
.bss
.balign 8
.global probe_seen_sp
probe_seen_sp: .skip 8
.global probe_seen_float
probe_seen_float: .skip 8
