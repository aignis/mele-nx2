#include "b2_macros.inc"
.global b2_publish
.type b2_publish,%function
b2_publish:
 sub sp,sp,#32
 str x0,[sp,#16]
 mov x16,x1
 CACHE_STORE
 add sp,sp,#32
 ret
.global b2_read
.type b2_read,%function
b2_read:
 CACHE_FAST 0
 mov x0,#0
 ret
.global target_a
.type target_a,%function
target_a:
 mov x0,#0x1111
 ret
.global target_b
.type target_b,%function
target_b:
 mov x0,#0x2222
 ret
.section .note.GNU-stack,"",%progbits
