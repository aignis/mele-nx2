
/home/icasula/e1-step3b-waitgraph/guest_image.bin:     file format binary


Disassembly of section .data:

00000000005f0b20 <.data+0x5f0b20>:
  5f0b20:	55                   	push   %rbp
  5f0b21:	48 89 e5             	mov    %rsp,%rbp
  5f0b24:	41 57                	push   %r15
  5f0b26:	41 56                	push   %r14
  5f0b28:	41 55                	push   %r13
  5f0b2a:	41 54                	push   %r12
  5f0b2c:	53                   	push   %rbx
  5f0b2d:	50                   	push   %rax
  5f0b2e:	4c 8d 35 6b 54 08 02 	lea    0x208546b(%rip),%r14        # 0x2675fa0
  5f0b35:	4c 8d 25 44 52 08 02 	lea    0x2085244(%rip),%r12        # 0x2675d80
  5f0b3c:	0f 1f 40 00          	nopl   0x0(%rax)
  5f0b40:	8b 35 42 2d 01 02    	mov    0x2012d42(%rip),%esi        # 0x2603888
  5f0b46:	4c 89 f7             	mov    %r14,%rdi
  5f0b49:	e8 c2 b0 01 00       	call   0x60bc10
  5f0b4e:	e9 0d 01 00 00       	jmp    0x5f0c60
  5f0b53:	66 66 66 66 2e 0f 1f 	data16 data16 data16 cs nopw 0x0(%rax,%rax,1)
  5f0b5a:	84 00 00 00 00 00
  5f0b60:	31 c0                	xor    %eax,%eax
  5f0b62:	48 89 45 d0          	mov    %rax,-0x30(%rbp)
  5f0b66:	66 2e 0f 1f 84 00 00 	cs nopw 0x0(%rax,%rax,1)
  5f0b6d:	00 00 00
  5f0b70:	83 7b 4c 00          	cmpl   $0x0,0x4c(%rbx)
  5f0b74:	74 1a                	je     0x5f0b90
  5f0b76:	48 8b 9b b8 00 00 00 	mov    0xb8(%rbx),%rbx
  5f0b7d:	48 85 db             	test   %rbx,%rbx
  5f0b80:	75 ee                	jne    0x5f0b70
  5f0b82:	e9 29 01 00 00       	jmp    0x5f0cb0
  5f0b87:	66 0f 1f 84 00 00 00 	nopw   0x0(%rax,%rax,1)
  5f0b8e:	00 00
  5f0b90:	83 bb 2c 01 00 00 00 	cmpl   $0x0,0x12c(%rbx)
  5f0b97:	74 dd                	je     0x5f0b76
  5f0b99:	4c 8d ab 20 05 00 00 	lea    0x520(%rbx),%r13
  5f0ba0:	31 f6                	xor    %esi,%esi
  5f0ba2:	4c 89 ef             	mov    %r13,%rdi
  5f0ba5:	e8 d6 ac 01 00       	call   0x60b880
  5f0baa:	85 c0                	test   %eax,%eax
  5f0bac:	74 3e                	je     0x5f0bec
  5f0bae:	4c 89 e7             	mov    %r12,%rdi
  5f0bb1:	e8 7a ac 01 00       	call   0x60b830
  5f0bb6:	c7 05 c8 2c 01 02 0d 	movl   $0xd,0x2012cc8(%rip)        # 0x2603888
  5f0bbd:	00 00 00
  5f0bc0:	83 7b 4c 00          	cmpl   $0x0,0x4c(%rbx)
  5f0bc4:	75 73                	jne    0x5f0c39
  5f0bc6:	83 bb 2c 01 00 00 00 	cmpl   $0x0,0x12c(%rbx)
  5f0bcd:	74 6a                	je     0x5f0c39
  5f0bcf:	48 8b 8b b8 01 00 00 	mov    0x1b8(%rbx),%rcx
  5f0bd6:	8b 41 5c             	mov    0x5c(%rcx),%eax
  5f0bd9:	83 f8 02             	cmp    $0x2,%eax
  5f0bdc:	74 04                	je     0x5f0be2
  5f0bde:	85 c0                	test   %eax,%eax
  5f0be0:	75 38                	jne    0x5f0c1a
  5f0be2:	48 89 df             	mov    %rbx,%rdi
  5f0be5:	e8 76 df ff ff       	call   0x5eeb60
  5f0bea:	eb 4d                	jmp    0x5f0c39
  5f0bec:	8b 05 96 2c 01 02    	mov    0x2012c96(%rip),%eax        # 0x2603888
  5f0bf2:	83 f8 03             	cmp    $0x3,%eax
  5f0bf5:	0f 82 7b ff ff ff    	jb     0x5f0b76
  5f0bfb:	c7 05 83 2c 01 02 02 	movl   $0x2,0x2012c83(%rip)        # 0x2603888
  5f0c02:	00 00 00
  5f0c05:	48 8b 9b b8 00 00 00 	mov    0xb8(%rbx),%rbx
  5f0c0c:	48 85 db             	test   %rbx,%rbx
  5f0c0f:	0f 85 5b ff ff ff    	jne    0x5f0b70
  5f0c15:	e9 96 00 00 00       	jmp    0x5f0cb0
  5f0c1a:	79 1d                	jns    0x5f0c39
  5f0c1c:	48 8b 89 80 01 00 00 	mov    0x180(%rcx),%rcx
  5f0c23:	f7 d8                	neg    %eax
  5f0c25:	48 89 4d d0          	mov    %rcx,-0x30(%rbp)
  5f0c29:	8b 0d 59 2c 01 02    	mov    0x2012c59(%rip),%ecx        # 0x2603888
  5f0c2f:	39 c1                	cmp    %eax,%ecx
  5f0c31:	76 06                	jbe    0x5f0c39
  5f0c33:	89 05 4f 2c 01 02    	mov    %eax,0x2012c4f(%rip)        # 0x2603888
  5f0c39:	be 02 00 00 00       	mov    $0x2,%esi
  5f0c3e:	4c 89 e7             	mov    %r12,%rdi
  5f0c41:	e8 3a ac 01 00       	call   0x60b880
  5f0c46:	4c 89 ef             	mov    %r13,%rdi
  5f0c49:	41 89 c7             	mov    %eax,%r15d
  5f0c4c:	e8 df ab 01 00       	call   0x60b830
  5f0c51:	45 85 ff             	test   %r15d,%r15d
  5f0c54:	0f 85 1c ff ff ff    	jne    0x5f0b76
  5f0c5a:	66 0f 1f 44 00 00    	nopw   0x0(%rax,%rax,1)
  5f0c60:	83 3d 11 51 08 02 00 	cmpl   $0x0,0x2085111(%rip)        # 0x2675d78
  5f0c67:	0f 85 b3 00 00 00    	jne    0x5f0d20
  5f0c6d:	83 3d 08 51 08 02 00 	cmpl   $0x0,0x2085108(%rip)        # 0x2675d7c
  5f0c74:	0f 84 a6 00 00 00    	je     0x5f0d20
  5f0c7a:	4c 89 e7             	mov    %r12,%rdi
  5f0c7d:	e8 6e ae 01 00       	call   0x60baf0
  5f0c82:	48 8b 1d 77 51 08 02 	mov    0x2085177(%rip),%rbx        # 0x2675e00
  5f0c89:	48 85 db             	test   %rbx,%rbx
  5f0c8c:	0f 85 ce fe ff ff    	jne    0x5f0b60
  5f0c92:	4c 89 e7             	mov    %r12,%rdi
  5f0c95:	e8 96 ab 01 00       	call   0x60b830
  5f0c9a:	83 3d d7 50 08 02 00 	cmpl   $0x0,0x20850d7(%rip)        # 0x2675d78
  5f0ca1:	0f 84 99 fe ff ff    	je     0x5f0b40
  5f0ca7:	e9 81 00 00 00       	jmp    0x5f0d2d
  5f0cac:	0f 1f 40 00          	nopl   0x0(%rax)
  5f0cb0:	4c 89 e7             	mov    %r12,%rdi
  5f0cb3:	e8 78 ab 01 00       	call   0x60b830
  5f0cb8:	48 83 7d d0 00       	cmpq   $0x0,-0x30(%rbp)
  5f0cbd:	74 61                	je     0x5f0d20
  5f0cbf:	48 8d 3d 42 51 08 02 	lea    0x2085142(%rip),%rdi        # 0x2675e08
  5f0cc6:	31 f6                	xor    %esi,%esi
  5f0cc8:	e8 b3 ab 01 00       	call   0x60b880
  5f0ccd:	85 c0                	test   %eax,%eax
  5f0ccf:	74 2b                	je     0x5f0cfc
  5f0cd1:	31 ff                	xor    %edi,%edi
  5f0cd3:	31 f6                	xor    %esi,%esi
  5f0cd5:	ff 55 d0             	call   *-0x30(%rbp)
  5f0cd8:	83 3d 9d 50 08 02 00 	cmpl   $0x0,0x208509d(%rip)        # 0x2675d7c
  5f0cdf:	74 3f                	je     0x5f0d20
  5f0ce1:	48 8d 3d 20 51 08 02 	lea    0x2085120(%rip),%rdi        # 0x2675e08
  5f0ce8:	e8 43 ab 01 00       	call   0x60b830
  5f0ced:	83 3d 84 50 08 02 00 	cmpl   $0x0,0x2085084(%rip)        # 0x2675d78
  5f0cf4:	0f 84 46 fe ff ff    	je     0x5f0b40
  5f0cfa:	eb 31                	jmp    0x5f0d2d
  5f0cfc:	8b 05 86 2b 01 02    	mov    0x2012b86(%rip),%eax        # 0x2603888
  5f0d02:	83 f8 03             	cmp    $0x3,%eax
  5f0d05:	72 19                	jb     0x5f0d20
  5f0d07:	c7 05 77 2b 01 02 02 	movl   $0x2,0x2012b77(%rip)        # 0x2603888
  5f0d0e:	00 00 00
  5f0d11:	66 66 66 66 66 66 2e 	data16 data16 data16 data16 data16 cs nopw 0x0(%rax,%rax,1)
  5f0d18:	0f 1f 84 00 00 00 00
  5f0d1f:	00
  5f0d20:	83 3d 51 50 08 02 00 	cmpl   $0x0,0x2085051(%rip)        # 0x2675d78
  5f0d27:	0f 84 13 fe ff ff    	je     0x5f0b40
  5f0d2d:	b8 01 00 00 00       	mov    $0x1,%eax
  5f0d32:	48 83 c4 08          	add    $0x8,%rsp
  5f0d36:	5b                   	pop    %rbx
  5f0d37:	41 5c                	pop    %r12
  5f0d39:	41 5d                	pop    %r13
  5f0d3b:	41 5e                	pop    %r14
  5f0d3d:	41 5f                	pop    %r15
  5f0d3f:	5d                   	pop    %rbp
  5f0d40:	c3                   	ret
  5f0d41:	90                   	nop
  5f0d42:	90                   	nop
  5f0d43:	90                   	nop
  5f0d44:	90                   	nop
  5f0d45:	90                   	nop
  5f0d46:	90                   	nop
  5f0d47:	90                   	nop
  5f0d48:	90                   	nop
  5f0d49:	90                   	nop
  5f0d4a:	90                   	nop
  5f0d4b:	90                   	nop
  5f0d4c:	90                   	nop
  5f0d4d:	90                   	nop
  5f0d4e:	90                   	nop
  5f0d4f:	90                   	nop
  5f0d50:	f6 87 13 fe ff ff 08 	testb  $0x8,-0x1ed(%rdi)
  5f0d57:	75 0c                	jne    0x5f0d65
  5f0d59:	48 81 c7 50 02 00 00 	add    $0x250,%rdi
  5f0d60:	e9 8b ad 01 00       	jmp    0x60baf0
  5f0d65:	c3                   	ret
  5f0d66:	90                   	nop
  5f0d67:	90                   	nop
  5f0d68:	90                   	nop
  5f0d69:	90                   	nop
  5f0d6a:	90                   	nop
  5f0d6b:	90                   	nop
  5f0d6c:	90                   	nop
  5f0d6d:	90                   	nop
  5f0d6e:	90                   	nop
  5f0d6f:	90                   	nop
  5f0d70:	f6 87 13 fe ff ff 08 	testb  $0x8,-0x1ed(%rdi)
  5f0d77:	75 0c                	jne    0x5f0d85
  5f0d79:	48 81 c7 50 02 00 00 	add    $0x250,%rdi
  5f0d80:	e9 ab aa 01 00       	jmp    0x60b830
  5f0d85:	c3                   	ret
  5f0d86:	90                   	nop
  5f0d87:	90                   	nop
  5f0d88:	90                   	nop
  5f0d89:	90                   	nop
  5f0d8a:	90                   	nop
  5f0d8b:	90                   	nop
  5f0d8c:	90                   	nop
  5f0d8d:	90                   	nop
  5f0d8e:	90                   	nop
  5f0d8f:	90                   	nop
  5f0d90:	55                   	push   %rbp
  5f0d91:	48 89 e5             	mov    %rsp,%rbp
  5f0d94:	53                   	push   %rbx
  5f0d95:	50                   	push   %rax
  5f0d96:	f6 87 13 fe ff ff 08 	testb  $0x8,-0x1ed(%rdi)
  5f0d9d:	75 29                	jne    0x5f0dc8
  5f0d9f:	48 89 fb             	mov    %rdi,%rbx
  5f0da2:	be 01 00 00 00       	mov    $0x1,%esi
  5f0da7:	48 81 c3 50 02 00 00 	add    $0x250,%rbx
  5f0dae:	48 89              	mov    %rbx,%rdi
