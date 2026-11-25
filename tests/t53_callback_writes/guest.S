.text
.macro CALLBACK name,kind
.global \name
\name:
 stp x29,x30,[sp,#-16]!
 mov x0,#\kind
 mov x1,x24
 mov x2,x23
 mov x3,x22
 mov x4,x26
 bl t53_callback_body
 mov x19,x0
 ldp x29,x30,[sp],#16
 add x26,x26,#8
 ret
.endm
CALLBACK t53_guest_compare,1
CALLBACK t53_guest_once,2
.section .note.GNU-stack,"",%progbits
