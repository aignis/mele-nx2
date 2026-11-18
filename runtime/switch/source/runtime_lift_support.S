.text
.align 2
.macro RET_STUB name
.global \name
.type \name, %function
\name:
    mov x0, #0
    ret
.size \name, .-\name
.endm
RET_STUB _recomp_call_shim
RET_STUB _recomp_dispatch_external
RET_STUB _recomp_indirect_call
RET_STUB _recomp_indirect_jump
RET_STUB _recomp_save_jmp_record
RET_STUB _recomp_spin_pause
RET_STUB _recomp_spin_pause_impl
RET_STUB _recomp_spin_pause_sleep
RET_STUB _recomp_unsupported_instruction
RET_STUB _recomp_vaeskeygenassist_impl
RET_STUB _recomp_vpcmpe_stri_impl
RET_STUB _recomp_vpcmpistri_impl
RET_STUB _recomp_x87_fcos_impl
.bss
.align 3
.global _g_dispatch_l1
.type _g_dispatch_l1, %object
_g_dispatch_l1:
    .xword 0
.size _g_dispatch_l1, 8
