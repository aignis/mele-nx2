
/home/icasula/e1-step3b-waitgraph/guest_image.bin:     file format binary


Disassembly of section .data:

00000000005ebbb0 <.data+0x5ebbb0>:
  5ebbb0:	00 85 c0 74 44 4c    	add    %al,0x4c4474c0(%rbp)
  5ebbb6:	8d 2d 4c a3 08 02    	lea    0x208a34c(%rip),%ebp        # 0x2675f08
  5ebbbc:	31 db                	xor    %ebx,%ebx
  5ebbbe:	66 90                	xchg   %ax,%ax
  5ebbc0:	be ff ff ff ff       	mov    $0xffffffff,%esi
  5ebbc5:	4c 89 ef             	mov    %r13,%rdi
  5ebbc8:	e8 73 f7 01 00       	call   0x60b340
  5ebbcd:	e8 7e 01 02 00       	call   0x60bd50
  5ebbd2:	ff c3                	inc    %ebx
  5ebbd4:	81 fb 00 02 00 00    	cmp    $0x200,%ebx
  5ebbda:	72 0c                	jb     0x5ebbe8
  5ebbdc:	bf 01 00 00 00       	mov    $0x1,%edi
  5ebbe1:	e8 5a 01 02 00       	call   0x60bd40
  5ebbe6:	31 db                	xor    %ebx,%ebx
  5ebbe8:	be 01 00 00 00       	mov    $0x1,%esi
  5ebbed:	4c 89 ef             	mov    %r13,%rdi
  5ebbf0:	e8 4b f7 01 00       	call   0x60b340
  5ebbf5:	85 c0                	test   %eax,%eax
  5ebbf7:	75 c7                	jne    0x5ebbc0
  5ebbf9:	83 3d 7c a1 08 02 00 	cmpl   $0x0,0x208a17c(%rip)        # 0x2675d7c
  5ebc00:	75 4f                	jne    0x5ebc51
  5ebc02:	48 8d 3d 77 a1 08 02 	lea    0x208a177(%rip),%rdi        # 0x2675d80
  5ebc09:	be 02 00 00 00       	mov    $0x2,%esi
  5ebc0e:	e8 7d fb 01 00       	call   0x60b790
  5ebc13:	85 c0                	test   %eax,%eax
  5ebc15:	75 02                	jne    0x5ebc19
  5ebc17:	cd 41                	int    $0x41
  5ebc19:	48 8d 3d e8 a1 08 02 	lea    0x208a1e8(%rip),%rdi        # 0x2675e08
  5ebc20:	be 01 00 00 00       	mov    $0x1,%esi
  5ebc25:	e8 66 fb 01 00       	call   0x60b790
  5ebc2a:	85 c0                	test   %eax,%eax
  5ebc2c:	75 02                	jne    0x5ebc30
  5ebc2e:	cd 41                	int    $0x41
  5ebc30:	48 8d 3d 51 a2 08 02 	lea    0x208a251(%rip),%rdi        # 0x2675e88
  5ebc37:	be 01 00 00 00       	mov    $0x1,%esi
  5ebc3c:	e8 4f fb 01 00       	call   0x60b790
  5ebc41:	85 c0                	test   %eax,%eax
  5ebc43:	75 02                	jne    0x5ebc47
  5ebc45:	cd 41                	int    $0x41
  5ebc47:	c7 05 2b a1 08 02 01 	movl   $0x1,0x208a12b(%rip)        # 0x2675d7c
  5ebc4e:	00 00 00
  5ebc51:	48 8d 3d b0 a2 08 02 	lea    0x208a2b0(%rip),%rdi        # 0x2675f08
  5ebc58:	be ff ff ff ff       	mov    $0xffffffff,%esi
  5ebc5d:	e8 de f6 01 00       	call   0x60b340
  5ebc62:	83 3d 13 a1 08 02 00 	cmpl   $0x0,0x208a113(%rip)        # 0x2675d7c
  5ebc69:	74 0c                	je     0x5ebc77
  5ebc6b:	48 8d 3d 96 a1 08 02 	lea    0x208a196(%rip),%rdi        # 0x2675e08
  5ebc72:	e8 79 fe 01 00       	call   0x60baf0
  5ebc77:	48 8b 05 32 9f 08 02 	mov    0x2089f32(%rip),%rax        # 0x2675bb0
  5ebc7e:	48 83 3d 22 9f 08 02 	cmpq   $0x0,0x2089f22(%rip)        # 0x2675ba8
  5ebc85:	00
  5ebc86:	75 0e                	jne    0x5ebc96
  5ebc88:	48 85 c0             	test   %rax,%rax
  5ebc8b:	75 09                	jne    0x5ebc96
  5ebc8d:	4c 89 25 1c 9f 08 02 	mov    %r12,0x2089f1c(%rip)        # 0x2675bb0
  5ebc94:	eb 25                	jmp    0x5ebcbb
  5ebc96:	4c 39 e0             	cmp    %r12,%rax
  5ebc99:	74 20                	je     0x5ebcbb
  5ebc9b:	83 3d 16 9f 08 02 00 	cmpl   $0x0,0x2089f16(%rip)        # 0x2675bb8
  5ebca2:	74 e9                	je     0x5ebc8d
  5ebca4:	83 3d d1 a0 08 02 00 	cmpl   $0x0,0x208a0d1(%rip)        # 0x2675d7c
  5ebcab:	74 41                	je     0x5ebcee
  5ebcad:	48 8d 3d 54 a1 08 02 	lea    0x208a154(%rip),%rdi        # 0x2675e08
  5ebcb4:	e8 77 fb 01 00       	call   0x60b830
  5ebcb9:	eb 33                	jmp    0x5ebcee
  5ebcbb:	4c 89 ff             	mov    %r15,%rdi
  5ebcbe:	41 ff d4             	call   *%r12
  5ebcc1:	48 89 05 f8 9e 08 02 	mov    %rax,0x2089ef8(%rip)        # 0x2675bc0
  5ebcc8:	83 3d ad a0 08 02 00 	cmpl   $0x0,0x208a0ad(%rip)        # 0x2675d7c
  5ebccf:	74 13                	je     0x5ebce4
  5ebcd1:	48 8d 3d 30 a1 08 02 	lea    0x208a130(%rip),%rdi        # 0x2675e08
  5ebcd8:	e8 53 fb 01 00       	call   0x60b830
  5ebcdd:	48 8b 05 dc 9e 08 02 	mov    0x2089edc(%rip),%rax        # 0x2675bc0
  5ebce4:	45 31 f6             	xor    %r14d,%r14d
  5ebce7:	48 85 c0             	test   %rax,%rax
  5ebcea:	41 0f 95 c6          	setne  %r14b
  5ebcee:	44 89 f0             	mov    %r14d,%eax
  5ebcf1:	48 83 c4 08          	add    $0x8,%rsp
  5ebcf5:	5b                   	pop    %rbx
  5ebcf6:	41 5c                	pop    %r12
  5ebcf8:	41 5d                	pop    %r13
  5ebcfa:	41 5e                	pop    %r14
  5ebcfc:	41 5f                	pop    %r15
  5ebcfe:	5d                   	pop    %rbp
  5ebcff:	c3                   	ret
