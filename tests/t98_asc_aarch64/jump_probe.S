// Bench-only wrapper; preserves guest registers and NZCV across the real shim.
.text
.global __wrap__recomp_call_shim
.type __wrap__recomp_call_shim,%function
__wrap__recomp_call_shim:
 .cfi_startproc
 stp x16,x30,[sp,#-80]!
 .cfi_def_cfa_offset 80
 .cfi_offset 30,-72
 stp x8,x0,[sp,#16]
 str x1,[sp,#32]
 stp x17,x0,[sp,#48]
 str x1,[sp,#64]
 movz x16,#0x9831
 movk x16,#0x5449,lsl#16
 movk x16,#0x5238,lsl#32
 movk x16,#0x544d,lsl#48
 str x16,[sp,#40]
 bl __real__recomp_call_shim
 mrs x16,nzcv
 str x16,[sp,#72]
 ldr x17,[sp,#32]
 movz x16,#0x6ec0
 movk x16,#0x1cf,lsl#16
 cmp x17,x16
 b.eq 1f
 add x16,x16,#16
 cmp x17,x16
 b.ne 2f
1:
 adrp x16,t98_map_guest_rax
 str x19,[x16,:lo12:t98_map_guest_rax]
 adrp x16,t98_map_guest_returns
 ldr x17,[x16,:lo12:t98_map_guest_returns]
 add x17,x17,#1
 str x17,[x16,:lo12:t98_map_guest_returns]
2:
 ldr x16,[sp,#72]
 msr nzcv,x16
 ldp x17,x0,[sp,#48]
 ldr x1,[sp,#64]
 ldp x16,x30,[sp]
 add sp,sp,#80
 .cfi_def_cfa_offset 0
 .cfi_restore 30
 ret
 .cfi_endproc
.size __wrap__recomp_call_shim,.-__wrap__recomp_call_shim
.section .note.GNU-stack,"",%progbits
