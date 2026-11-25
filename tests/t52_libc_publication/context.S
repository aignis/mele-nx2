.text
.global _recomp_guest_context_v2
_recomp_guest_context_v2:
 adrp x16,t52_context
 add x16,x16,:lo12:t52_context
 ret
.bss
.balign 16
t52_context: .skip 1024
.section .note.GNU-stack,"",%progbits
