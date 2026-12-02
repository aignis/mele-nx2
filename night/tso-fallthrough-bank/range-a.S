.section .text.a,"ax"
.global _start
_start:
 mov x7,#16
.global branch_site
branch_site:
 tbnz w7,#4,target
 mov x0,#77
 mov x8,#93
 svc #0
.section .note.GNU-stack,"",%progbits
