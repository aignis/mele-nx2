.text
.global test_preserve
test_preserve:
 stp x19,x30,[sp,#-16]!
 mov x0,#123
 mov x1,#11
 mov x19,#19
 movi v0.16b,#17
 movi v31.16b,#31
 cmp x1,x1
 stp x0,x30,[sp,#-16]!
 mov x0,#42
 bl lift_fixed720_stub
 ldp x0,x30,[sp],#16
 b.ne fail
 cmp x0,#123
 b.ne fail
 cmp x1,#11
 b.ne fail
 cmp x19,#19
 b.ne fail
 umov w0,v0.b[15]
 cmp w0,#17
 b.ne fail
 umov w0,v31.b[15]
 cmp w0,#31
 b.ne fail
 mov w0,#0
 b done
fail: mov w0,#1
done: ldp x19,x30,[sp],#16
 ret
