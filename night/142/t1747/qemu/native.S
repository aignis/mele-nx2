.text
.globl run_case
run_case:
push %rbx
push %rbp
push %r12
push %r13
push %r14
push %r15
mov %rsp, host_sp(%rip)
vmovdqu state+128(%rip), %xmm0
vinsertf128 $1, state+384(%rip), %ymm0, %ymm0
vmovdqu state+144(%rip), %xmm1
vinsertf128 $1, state+400(%rip), %ymm1, %ymm1
vmovdqu state+160(%rip), %xmm2
vinsertf128 $1, state+416(%rip), %ymm2, %ymm2
vmovdqu state+176(%rip), %xmm3
vinsertf128 $1, state+432(%rip), %ymm3, %ymm3
vmovdqu state+192(%rip), %xmm4
vinsertf128 $1, state+448(%rip), %ymm4, %ymm4
vmovdqu state+208(%rip), %xmm5
vinsertf128 $1, state+464(%rip), %ymm5, %ymm5
vmovdqu state+224(%rip), %xmm6
vinsertf128 $1, state+480(%rip), %ymm6, %ymm6
vmovdqu state+240(%rip), %xmm7
vinsertf128 $1, state+496(%rip), %ymm7, %ymm7
vmovdqu state+256(%rip), %xmm8
vinsertf128 $1, state+512(%rip), %ymm8, %ymm8
vmovdqu state+272(%rip), %xmm9
vinsertf128 $1, state+528(%rip), %ymm9, %ymm9
vmovdqu state+288(%rip), %xmm10
vinsertf128 $1, state+544(%rip), %ymm10, %ymm10
vmovdqu state+304(%rip), %xmm11
vinsertf128 $1, state+560(%rip), %ymm11, %ymm11
vmovdqu state+320(%rip), %xmm12
vinsertf128 $1, state+576(%rip), %ymm12, %ymm12
vmovdqu state+336(%rip), %xmm13
vinsertf128 $1, state+592(%rip), %ymm13, %ymm13
vmovdqu state+352(%rip), %xmm14
vinsertf128 $1, state+608(%rip), %ymm14, %ymm14
vmovdqu state+368(%rip), %xmm15
vinsertf128 $1, state+624(%rip), %ymm15, %ymm15
mov state+0(%rip), %rax
mov state+8(%rip), %rcx
mov state+16(%rip), %rdx
mov state+24(%rip), %rbx
mov state+32(%rip), %rsp
mov state+40(%rip), %rbp
mov state+48(%rip), %rsi
mov state+56(%rip), %rdi
mov state+64(%rip), %r8
mov state+72(%rip), %r9
mov state+80(%rip), %r10
mov state+88(%rip), %r11
mov state+96(%rip), %r12
mov state+104(%rip), %r13
mov state+112(%rip), %r14
mov state+120(%rip), %r15
jmp *entry_pc(%rip)
.globl capture_native
capture_native:
mov %rax, state+0(%rip)
mov %rcx, state+8(%rip)
mov %rdx, state+16(%rip)
mov %rbx, state+24(%rip)
mov %rsp, state+32(%rip)
mov %rbp, state+40(%rip)
mov %rsi, state+48(%rip)
mov %rdi, state+56(%rip)
mov %r8, state+64(%rip)
mov %r9, state+72(%rip)
mov %r10, state+80(%rip)
mov %r11, state+88(%rip)
mov %r12, state+96(%rip)
mov %r13, state+104(%rip)
mov %r14, state+112(%rip)
mov %r15, state+120(%rip)
vmovdqu %xmm0, state+128(%rip)
vextractf128 $1, %ymm0, state+384(%rip)
vmovdqu %xmm1, state+144(%rip)
vextractf128 $1, %ymm1, state+400(%rip)
vmovdqu %xmm2, state+160(%rip)
vextractf128 $1, %ymm2, state+416(%rip)
vmovdqu %xmm3, state+176(%rip)
vextractf128 $1, %ymm3, state+432(%rip)
vmovdqu %xmm4, state+192(%rip)
vextractf128 $1, %ymm4, state+448(%rip)
vmovdqu %xmm5, state+208(%rip)
vextractf128 $1, %ymm5, state+464(%rip)
vmovdqu %xmm6, state+224(%rip)
vextractf128 $1, %ymm6, state+480(%rip)
vmovdqu %xmm7, state+240(%rip)
vextractf128 $1, %ymm7, state+496(%rip)
vmovdqu %xmm8, state+256(%rip)
vextractf128 $1, %ymm8, state+512(%rip)
vmovdqu %xmm9, state+272(%rip)
vextractf128 $1, %ymm9, state+528(%rip)
vmovdqu %xmm10, state+288(%rip)
vextractf128 $1, %ymm10, state+544(%rip)
vmovdqu %xmm11, state+304(%rip)
vextractf128 $1, %ymm11, state+560(%rip)
vmovdqu %xmm12, state+320(%rip)
vextractf128 $1, %ymm12, state+576(%rip)
vmovdqu %xmm13, state+336(%rip)
vextractf128 $1, %ymm13, state+592(%rip)
vmovdqu %xmm14, state+352(%rip)
vextractf128 $1, %ymm14, state+608(%rip)
vmovdqu %xmm15, state+368(%rip)
vextractf128 $1, %ymm15, state+624(%rip)
pushfq
pop %rax
mov %rax,state+640(%rip)
mov host_sp(%rip),%rsp
pop %r15
pop %r14
pop %r13
pop %r12
pop %rbp
pop %rbx
ret
.section .note.GNU-stack,"",@progbits
