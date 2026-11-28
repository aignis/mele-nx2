#include "guest_context_asm.h"
.text
.global stress_publish
stress_publish:
 stp x26,x27,[sp,#-48]!
 stp x28,x30,[sp,#16]
 str x18,[sp,#32]
 stp x0,x30,[sp,#-16]!
 bl _recomp_guest_context_v2
 mov x18,x16
 ldp x0,x30,[sp],#16
 mov x26,x0
 eor x27,x0,#0xff
 add x28,x0,#123
 LIFT_BOUNDARY 55
 ldr x18,[sp,#32]
 ldp x28,x30,[sp,#16]
 ldp x26,x27,[sp],#48
 ret
