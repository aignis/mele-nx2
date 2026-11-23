.global _start
.section .rodata
path: .asciz "/proc/self/maps"
label: .ascii "\nMAP result hex: 0x"
.set labellen, .-label
nl: .ascii "\n"
.section .bss
.lcomm buf, 8192
.lcomm hexbuf, 16
.section .text
_start:
 mov $2,%rax; lea path(%rip),%rdi; xor %rsi,%rsi; syscall
 mov %rax,%r12
readloop:
 xor %rax,%rax; mov %r12,%rdi; lea buf(%rip),%rsi; mov $8192,%rdx; syscall
 test %rax,%rax; jle closed
 mov %rax,%rdx; mov $1,%rax; mov $1,%rdi; lea buf(%rip),%rsi; syscall
 jmp readloop
closed:
 mov $3,%rax; mov %r12,%rdi; syscall
 # Reserve entire upstream interval atomically; failures cannot change mappings.
 mov $9,%rax; mov $0x400000,%rdi; movabs $0x54ffffc00000,%rsi
 xor %rdx,%rdx; mov $0x104022,%r10; mov $-1,%r8; xor %r9,%r9; syscall
 mov %rax,%r13
 mov $1,%rax; mov $1,%rdi; lea label(%rip),%rsi; mov $labellen,%rdx; syscall
 lea hexbuf(%rip),%rdi; mov %r13,%rax; mov $16,%rcx
hexloop:
 rol $4,%rax; mov %rax,%rdx; and $15,%rdx; add $48,%dl; cmp $57,%dl; jle digit; add $39,%dl
digit: mov %dl,(%rdi); inc %rdi; loop hexloop
 mov $1,%rax; mov $1,%rdi; lea hexbuf(%rip),%rsi; mov $16,%rdx; syscall
 mov $1,%rax; mov $1,%rdi; lea nl(%rip),%rsi; mov $1,%rdx; syscall
 # Only release an address returned by this mmap, including unexpected fallback.
 cmp $-4095,%r13; jae done
 mov $11,%rax; mov %r13,%rdi; movabs $0x54ffffc00000,%rsi; syscall
done: mov $60,%rax; xor %rdi,%rdi; syscall
