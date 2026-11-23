.text
.align 4
.global known_loop
.type known_loop,%function
known_loop:
.global known_loop_begin
known_loop_begin:
 ldar x2,[x0]
 add x2,x2,#1
 stlr x2,[x0]
 ldar w3,[x1]
 cbz w3,known_loop_begin
.global known_loop_end
known_loop_end:
 ret
.size known_loop,.-known_loop
.section .note.GNU-stack,"",%progbits
