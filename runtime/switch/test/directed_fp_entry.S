// C worker adapter for the existing FP fixture, through real call_guest_thread.
.text
.global directed_fp_entry
directed_fp_entry:
 stp x29,x30,[sp,#-16]!
 mov x0,x24
 bl fp_worker
 mov x19,x0
 ldp x29,x30,[sp],#16
 ret
