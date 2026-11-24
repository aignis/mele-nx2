
/home/icasula/e1-step3b-waitgraph/guest_image.bin:     file format binary


Disassembly of section .data:

000000000060bc10 <.data+0x60bc10>:
  60bc10:	55                   	push   %rbp
  60bc11:	48 89 e5             	mov    %rsp,%rbp
  60bc14:	41 57                	push   %r15
  60bc16:	41 56                	push   %r14
  60bc18:	53                   	push   %rbx
  60bc19:	50                   	push   %rax
  60bc1a:	48 8b 5f 78          	mov    0x78(%rdi),%rbx
  60bc1e:	85 f6                	test   %esi,%esi
  60bc20:	74 32                	je     0x60bc54
  60bc22:	83 fe ff             	cmp    $0xffffffff,%esi
  60bc25:	75 49                	jne    0x60bc70
  60bc27:	48 89 df             	mov    %rbx,%rdi
  60bc2a:	e8 71 8e 6e 01       	call   0x1cf4aa0
  60bc2f:	8b 43 10             	mov    0x10(%rbx),%eax
  60bc32:	85 c0                	test   %eax,%eax
  60bc34:	0f 85 86 00 00 00    	jne    0x60bcc0
  60bc3a:	4c 8d 73 08          	lea    0x8(%rbx),%r14
  60bc3e:	66 90                	xchg   %ax,%ax
  60bc40:	4c 89 f7             	mov    %r14,%rdi
  60bc43:	48 89 de             	mov    %rbx,%rsi
  60bc46:	e8 d5 a1 6e 01       	call   0x1cf5e20
  60bc4b:	8b 43 10             	mov    0x10(%rbx),%eax
  60bc4e:	85 c0                	test   %eax,%eax
  60bc50:	74 ee                	je     0x60bc40
  60bc52:	eb 6c                	jmp    0x60bcc0
  60bc54:	48 89 df             	mov    %rbx,%rdi
  60bc57:	e8 44 8e 6e 01       	call   0x1cf4aa0
  60bc5c:	8b 43 10             	mov    0x10(%rbx),%eax
  60bc5f:	85 c0                	test   %eax,%eax
  60bc61:	74 50                	je     0x60bcb3
  60bc63:	ff c8                	dec    %eax
  60bc65:	41 be 01 00 00 00    	mov    $0x1,%r14d
  60bc6b:	89 43 10             	mov    %eax,0x10(%rbx)
  60bc6e:	eb 46                	jmp    0x60bcb6
  60bc70:	48 89 df             	mov    %rbx,%rdi
  60bc73:	44 69 f6 e8 03 00 00 	imul   $0x3e8,%esi,%r14d
  60bc7a:	e8 21 8e 6e 01       	call   0x1cf4aa0
  60bc7f:	4c 8d 7b 08          	lea    0x8(%rbx),%r15
  60bc83:	66 66 66 66 2e 0f 1f 	data16 data16 data16 cs nopw 0x0(%rax,%rax,1)
  60bc8a:	84 00 00 00 00 00
  60bc90:	8b 43 10             	mov    0x10(%rbx),%eax
  60bc93:	85 c0                	test   %eax,%eax
  60bc95:	75 29                	jne    0x60bcc0
  60bc97:	4c 89 ff             	mov    %r15,%rdi
  60bc9a:	48 89 de             	mov    %rbx,%rsi
  60bc9d:	44 89 f2             	mov    %r14d,%edx
  60bca0:	e8 4b a4 6e 01       	call   0x1cf60f0
  60bca5:	3d 3c 00 02 80       	cmp    $0x8002003c,%eax
  60bcaa:	75 e4                	jne    0x60bc90
  60bcac:	8b 43 10             	mov    0x10(%rbx),%eax
  60bcaf:	85 c0                	test   %eax,%eax
  60bcb1:	75 b0                	jne    0x60bc63
  60bcb3:	45 31 f6             	xor    %r14d,%r14d
  60bcb6:	48 89 df             	mov    %rbx,%rdi
  60bcb9:	e8 d2 8c 6e 01       	call   0x1cf4990
  60bcbe:	eb 13                	jmp    0x60bcd3
  60bcc0:	ff c8                	dec    %eax
  60bcc2:	48 89 df             	mov    %rbx,%rdi
  60bcc5:	89 43 10             	mov    %eax,0x10(%rbx)
  60bcc8:	e8 c3 8c 6e 01       	call   0x1cf4990
  60bccd:	41 be 01 00 00 00    	mov    $0x1,%r14d
  60bcd3:	44 89 f0             	mov    %r14d,%eax
  60bcd6:	48 83 c4 08          	add    $0x8,%rsp
  60bcda:	5b                   	pop    %rbx
  60bcdb:	41 5e                	pop    %r14
  60bcdd:	41 5f                	pop    %r15
  60bcdf:	5d                   	pop    %rbp
  60bce0:	c3                   	ret
  60bce1:	90                   	nop
  60bce2:	90                   	nop
  60bce3:	90                   	nop
  60bce4:	90                   	nop
  60bce5:	90                   	nop
  60bce6:	90                   	nop
  60bce7:	90                   	nop
  60bce8:	90                   	nop
  60bce9:	90                   	nop
  60bcea:	90                   	nop
  60bceb:	90                   	nop
  60bcec:	90                   	nop
  60bced:	90                   	nop
  60bcee:	90                   	nop
  60bcef:	90                   	nop
  60bcf0:	55                   	push   %rbp
  60bcf1:	48 89 e5             	mov    %rsp,%rbp
  60bcf4:	41 56                	push   %r14
  60bcf6:	53                   	push   %rbx
  60bcf7:	85 f6                	test   %esi,%esi
  60bcf9:	7e 22                	jle    0x60bd1d
  60bcfb:	4c 8b 77 78          	mov    0x78(%rdi),%r14
  60bcff:	89 f3                	mov    %esi,%ebx
  60bd01:	4c 89 f7             	mov    %r14,%rdi
  60bd04:	e8 97 8d 6e 01       	call   0x1cf4aa0
  60bd09:	41 01 5e 10          	add    %ebx,0x10(%r14)
  60bd0d:	49 8d 7e 08          	lea    0x8(%r14),%rdi
  60bd11:	83 fb 01             	cmp    $0x1,%ebx
  60bd14:	75 0c                	jne    0x60bd22
  60bd16:	e8 b5 a3 6e 01       	call   0x1cf60d0
  60bd1b:	eb 0a                	jmp    0x60bd27
  60bd1d:	5b                   	pop    %rbx
  60bd1e:	41 5e                	pop    %r14
  60bd20:	5d                   	pop    %rbp
  60bd21:	c3                   	ret
  60bd22:	e8 19 a5 6e 01       	call   0x1cf6240
  60bd27:	4c 89 f7             	mov    %r14,%rdi
  60bd2a:	5b                   	pop    %rbx
  60bd2b:	41 5e                	pop    %r14
  60bd2d:	5d                   	pop    %rbp
  60bd2e:	e9 5d 8c 6e 01       	jmp    0x1cf4990
  60bd33:	90                   	nop
  60bd34:	90                   	nop
  60bd35:	90                   	nop
  60bd36:	90                   	nop
  60bd37:	90                   	nop
  60bd38:	90                   	nop
  60bd39:	90                   	nop
  60bd3a:	90                   	nop
  60bd3b:	90                   	nop
  60bd3c:	90                   	nop
  60bd3d:	90                   	nop
  60bd3e:	90                   	nop
  60bd3f:	90                   	nop
