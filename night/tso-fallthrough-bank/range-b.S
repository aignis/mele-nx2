.section .text.b,"ax"
.global target
target:
 mov x0,#0
 mov x8,#93
 svc #0
.section .note.GNU-stack,"",%progbits
