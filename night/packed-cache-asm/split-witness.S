
.text
.global split_store_witness
split_store_witness:
 adrp x4,payload
 add x4,x4,:lo12:payload
 mov x2,#1
 orr x2,x2,x2,lsl #32
 str x2,[x4]
 // B's low store becomes visible before its high store. A was complete.
 mov w3,#2
 str w3,[x4]
 ldr x0,[x4]
 str w3,[x4,#4]
 ret
.global split_read_witness
split_read_witness:
 adrp x4,payload
 add x4,x4,:lo12:payload
 mov x2,#1
 orr x2,x2,x2,lsl #32
 str x2,[x4]
 ldr w5,[x4]
 mov x2,#2
 orr x2,x2,x2,lsl #32
 str x2,[x4]
 ldr w6,[x4,#4]
 orr x0,x5,x6,lsl #32
 ret
.bss
.balign 64
.hidden payload
payload: .zero 8
.section .note.GNU-stack,"",%progbits
