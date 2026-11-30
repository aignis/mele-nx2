.text
.global _fn_0x100
_fn_0x100:
 str x30,[sp,#-16]!
 bl _fn_0x200
 ldr x30,[sp],#16
 ret
.global _fn_0x200
_fn_0x200:
 str x30,[sp,#-16]!
 bl observe_leaf
 cmp w0,#0
 b.eq L_set
 cmp w0,#1
 b.eq L_long
 bl _recomp_save_jmp_record
 b L_done
L_set:
 bl _recomp_guest_setjmp
 b L_done
L_long:
 bl _recomp_guest_do_longjmp
L_done:
 ldr x30,[sp],#16
 ret
.global _fn_0x300
_fn_0x300:
 str x30,[sp,#-16]!
 bl observe_reentry
 ldr x30,[sp],#16
 ret
.global _fn_0x400
_fn_0x400:
 str x30,[sp,#-16]!
 bl observe_recovered
 ldr x30,[sp],#16
 ret
.global _fn_0x500
_fn_0x500:
 str x30,[sp,#-16]!
 bl run_other_fiber
 bl observe_other
 ldr x30,[sp],#16
 ret
.section .note.GNU-stack,"",%progbits
