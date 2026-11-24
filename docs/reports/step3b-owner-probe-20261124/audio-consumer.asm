
/home/icasula/e1-step3b-waitgraph/guest_image.bin:     file format binary


Disassembly of section .data:

00000000005eba90 <.data+0x5eba90>:
  5eba90:	55                   	push   %rbp
  5eba91:	48 89 e5             	mov    %rsp,%rbp
  5eba94:	41 57                	push   %r15
  5eba96:	41 56                	push   %r14
  5eba98:	41 55                	push   %r13
  5eba9a:	41 54                	push   %r12
  5eba9c:	53                   	push   %rbx
  5eba9d:	50                   	push   %rax
  5eba9e:	83 bf 94 00 00 00 00 	cmpl   $0x0,0x94(%rdi)
  5ebaa5:	48 89 fb             	mov    %rdi,%rbx
  5ebaa8:	0f 85 b5 00 00 00    	jne    0x5ebb63
  5ebaae:	4c 8d b3 a0 00 00 00 	lea    0xa0(%rbx),%r14
  5ebab5:	66 66 2e 0f 1f 84 00 	data16 cs nopw 0x0(%rax,%rax,1)
  5ebabc:	00 00 00 00
  5ebac0:	4c 89 f7             	mov    %r14,%rdi
  5ebac3:	e8 d8 8f 70 01       	call   0x1cf4aa0
  5ebac8:	44 8b 6b 78          	mov    0x78(%rbx),%r13d
  5ebacc:	44 8b bb 88 00 00 00 	mov    0x88(%rbx),%r15d
  5ebad3:	44 8b a3 84 00 00 00 	mov    0x84(%rbx),%r12d
  5ebada:	4c 89 f7             	mov    %r14,%rdi
  5ebadd:	45 0f af fd          	imul   %r13d,%r15d
  5ebae1:	e8 aa 8e 70 01       	call   0x1cf4990
  5ebae6:	80 7b 66 00          	cmpb   $0x0,0x66(%rbx)
  5ebaea:	75 0f                	jne    0x5ebafb
  5ebaec:	8b 73 78             	mov    0x78(%rbx),%esi
  5ebaef:	45 29 fc             	sub    %r15d,%r12d
  5ebaf2:	45 0f 42 e5          	cmovb  %r13d,%r12d
  5ebaf6:	41 39 f4             	cmp    %esi,%r12d
  5ebaf9:	73 15                	jae    0x5ebb10
  5ebafb:	bf f4 01 00 00       	mov    $0x1f4,%edi
  5ebb00:	e8 fb 8e 70 01       	call   0x1cf4a00
  5ebb05:	83 bb 94 00 00 00 00 	cmpl   $0x0,0x94(%rbx)
  5ebb0c:	74 b2                	je     0x5ebac0
  5ebb0e:	eb 53                	jmp    0x5ebb63
  5ebb10:	0f af b3 88 00 00 00 	imul   0x88(%rbx),%esi
  5ebb17:	8b 7b 70             	mov    0x70(%rbx),%edi
  5ebb1a:	48 03 73 58          	add    0x58(%rbx),%rsi
  5ebb1e:	e8 ad 95 70 01       	call   0x1cf50d0
  5ebb23:	4c 89 f7             	mov    %r14,%rdi
  5ebb26:	e8 75 8f 70 01       	call   0x1cf4aa0
  5ebb2b:	c7 83 8c 00 00 00 01 	movl   $0x1,0x8c(%rbx)
  5ebb32:	00 00 00
  5ebb35:	b9 00 00 00 00       	mov    $0x0,%ecx
  5ebb3a:	4c 89 f7             	mov    %r14,%rdi
  5ebb3d:	8b 83 88 00 00 00    	mov    0x88(%rbx),%eax
  5ebb43:	ff c0                	inc    %eax
  5ebb45:	3b 43 74             	cmp    0x74(%rbx),%eax
  5ebb48:	0f 43 c1             	cmovae %ecx,%eax
  5ebb4b:	89 83 88 00 00 00    	mov    %eax,0x88(%rbx)
  5ebb51:	e8 3a 8e 70 01       	call   0x1cf4990
  5ebb56:	83 bb 94 00 00 00 00 	cmpl   $0x0,0x94(%rbx)
  5ebb5d:	0f 84 5d ff ff ff    	je     0x5ebac0
  5ebb63:	8b 7b 70             	mov    0x70(%rbx),%edi
  5ebb66:	31 f6                	xor    %esi,%esi
  5ebb68:	e8 63 95 70 01       	call   0x1cf50d0
  5ebb6d:	31 c0                	xor    %eax,%eax
  5ebb6f:	48 83 c4 08          	add    $0x8,%rsp
  5ebb73:	5b                   	pop    %rbx
  5ebb74:	41 5c                	pop    %r12
  5ebb76:	41 5d                	pop    %r13
  5ebb78:	41 5e                	pop    %r14
  5ebb7a:	41 5f                	pop    %r15
  5ebb7c:	5d                   	pop    %rbp
  5ebb7d:	c3                   	ret
  5ebb7e:	90                   	nop
  5ebb7f:	90                   	nop
  5ebb80:	55                   	push   %rbp
  5ebb81:	48 89 e5             	mov    %rsp,%rbp
  5ebb84:	41 57                	push   %r15
  5ebb86:	41 56                	push   %r14
  5ebb88:	41 55                	push   %r13
  5ebb8a:	41 54                	push   %r12
  5ebb8c:	53                   	push   %rbx
  5ebb8d:	50                   	push   %rax
  5ebb8e:	45 31 f6             	xor    %r14d,%r14d
  5ebb91:	48 85 ff             	test   %rdi,%rdi
  5ebb94:	0f 84 54 01 00 00    	je     0x5ebcee
  5ebb9a:	49 89 f7             	mov    %rsi,%r15
  5ebb9d:	49 89 fc             	mov    %rdi,%r12
  5ebba0:	48 8d 3d 61 a3 08 02 	lea    0x208a361(%rip),%rdi        # 0x2675f08
  5ebba7:	be 01 00 00 00       	mov    $0x1,%esi
  5ebbac:	e8 8f f7 01 00       	call   0x60b340
  5ebbb1:	85 c0                	test   %eax,%eax
  5ebbb3:	74 44                	je     0x5ebbf9
  5ebbb5:	4c 8d 2d 4c a3 08 02 	lea    0x208a34c(%rip),%r13        # 0x2675f08
  5ebbbc:	31 db                	xor    %ebx,%ebx
  5ebbbe:	66 90                	xchg   %ax,%ax
