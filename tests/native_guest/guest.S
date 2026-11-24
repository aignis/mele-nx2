.text
.global guest_entry
.global inner_guest
guest_entry:
 stp x29,x30,[sp,#-16]!
 mov x0,x27
 mov x1,x28
 mov x2,x26
 mov x3,x24
 bl native_body
 mov x19,x0
 // A lifted guest may change all vector lanes and FP environment.
 movi v8.16b,#0xee
 movi v15.16b,#0xdd
 msr fpcr,xzr
 msr fpsr,xzr
 ldp x29,x30,[sp],#16
 ret
inner_guest:
 stp x29,x30,[sp,#-16]!
 mov x0,x27
 mov x1,x28
 mov x2,x26
 mov x3,x24
 bl inner_body
 mov x19,x0
 add x26,x26,#8
 ldp x29,x30,[sp],#16
 ret
.global single_guest
single_guest:
 mov x19,x24
 ret
.global gate_guest
gate_guest:
 stp x29,x30,[sp,#-16]!
 mov x0,x24
 bl gate_body
 mov x19,x0
 ldp x29,x30,[sp],#16
 ret
.global exit_guest
exit_guest:
 mov x0,x24
 bl me1_thread_exit
 brk #0
.section .note.GNU-stack,"",%progbits
