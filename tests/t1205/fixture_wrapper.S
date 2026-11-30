.text
.global fixture_run
fixture_run:
 stp x19,x30,[sp,#-16]!
 mov x19,#8
 bl _fn_0x100
 ldp x19,x30,[sp],#16
 ret
.section .note.GNU-stack,"",%progbits
