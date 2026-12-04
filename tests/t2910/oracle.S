.text
.globl hardware_ret
.type hardware_ret,@function
hardware_ret:
 mov %rsp,%r11
 lea 1f(%rip),%rax
 mov %rax,(%rdi)
 mov %rdi,%rsp
 cmp $0,%edx
 je 2f
 cmp $1,%edx
 je 3f
 ret $0xffff
2: ret $0xf8c5
3: ret $0
1:
 mov %rsp,(%rsi)
 movq $0x1234,8(%rsi)
 mov %r11,%rsp
 ret
.globl hardware_push
.type hardware_push,@function
hardware_push:
 mov %rsp,%r11
 mov %rdi,%rsp
 push %rsp
 pop %rax
 mov %rax,(%rsi)
 mov %r11,%rsp
 ret
.section .note.GNU-stack,"",@progbits
