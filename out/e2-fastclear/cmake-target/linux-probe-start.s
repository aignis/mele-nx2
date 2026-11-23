.global _start
.text
_start:
 and $-16,%rsp
 call main
 mov %eax,%edi
 call exit@PLT
