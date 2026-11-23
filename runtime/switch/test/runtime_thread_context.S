// Explicit guest adapters; actual runtime_thread calls the real call_guest_prologue.
.text
.global _fn_0x80
_fn_0x80:
 stp x29,x30,[sp,#-16]!
 bl _recomp_guest_context_v2
 mov x0,x16
 mrs x1,nzcv
 mov x2,x27
 bl runtime_test_guest
 mov x19,x0
 ldp x29,x30,[sp],#16
 ret
.global runtime_test_fiber
runtime_test_fiber:
 stp x29,x30,[sp,#-16]!
 bl runtime_test_worker
 mov x19,x0
 ldp x29,x30,[sp],#16
 ret
