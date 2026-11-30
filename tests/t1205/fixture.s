.text
.globl _fn_0x100
_fn_0x100:
 str x30,[sp,#-16]!
 bl _fn_0x700
 bl _fn_0x800
 bl _fn_0x200
 adr x16,_fn_0x300
 bl _recomp_indirect_call
 bl _fn_0x400
 ldr x30,[sp],#16
 ret
.globl _fn_0x200
_fn_0x200:
 str x30,[sp,#-16]!
 bl fixture_sample
 ldr x30,[sp],#16
 ret
.globl _fn_0x300
_fn_0x300:
 b _fn_0x200
.globl _fn_0x400
_fn_0x400:
 str x30,[sp,#-16]!
 sub x19,x19,#1
 cbz x19,L_done
 bl _fn_0x400
L_done:
 ldr x30,[sp],#16
 ret
.globl _fn_0x500
_fn_0x500:
 str x30,[sp,#-16]!
 bl fixture_escape
 ldr x30,[sp],#16
 ret
.globl _fn_0x600
_fn_0x600:
 str x30,[sp,#-16]!
 adr x16,_fn_0x200
 blr x16
 ldr x30,[sp],#16
 ret
 .globl _fn_0x700
_fn_0x700:
 b _recomp_call_shim
 .globl _fn_0x800
_fn_0x800:
 adr x16,_fn_0x200
 b _recomp_indirect_jump
.section .note.GNU-stack,"",%progbits
