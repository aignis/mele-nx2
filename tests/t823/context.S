#include "guest_context_asm.h"
.text
.global test_guest
test_guest:
 stp x29,x30,[sp,#-16]!
 sub x26,x26,#8
 str xzr,[x28,x26]
 bl _recomp_call_shim
 // Assert independently at the consumer, before executing the rewritten pattern.
 stp x16,x30,[sp,#-16]!
 bl _recomp_guest_context_v2
#ifndef CONTROL
 eor x16,x16,x18
 cbz x16,1f
 brk #0x823
1:
#endif
 ldp x16,x30,[sp],#16
#ifdef CONTROL
    stp x16, x30, [sp, #-16]!
    bl _recomp_guest_context_v2
    mov x6, x16
    ldp x16, x30, [sp], #16
#else
 mov x6,x18
#endif
#ifdef CONTROL
    stp x16, x30, [sp, #-16]!
    bl _recomp_guest_context_v2
    mov x7, x16
    ldp x16, x30, [sp], #16
#else
 mov x7,x18
#endif
 eor x7,x7,x6
 cbz x7,2f
 brk #0x823
2:
 ldr w19,[x6,#0x2e8]
 ldp x29,x30,[sp],#16
 ret
