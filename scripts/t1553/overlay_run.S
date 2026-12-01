.text
.global overlay_run
overlay_run:
stp x19,x30,[sp,#-16]!
bl _fn_0x1000
cmp x19,#0x55
b.ne 1f
ldp x19,x30,[sp],#16
ret
1: brk #0
