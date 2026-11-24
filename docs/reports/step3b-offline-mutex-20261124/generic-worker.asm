
/home/icasula/e1-step3b-waitgraph/guest_image.bin:     file format binary


Disassembly of section .data:

000000000060b6d0 <.data+0x60b6d0>:
  60b6d0:	55                   	push   %rbp
  60b6d1:	48 89 e5             	mov    %rsp,%rbp
  60b6d4:	41 56                	push   %r14
  60b6d6:	53                   	push   %rbx
  60b6d7:	48 83 ec 10          	sub    $0x10,%rsp
  60b6db:	48 8b 9f f8 00 00 00 	mov    0xf8(%rdi),%rbx
  60b6e2:	8b 43 20             	mov    0x20(%rbx),%eax
  60b6e5:	8d 88 00 ff ff ff    	lea    -0x100(%rax),%ecx
  60b6eb:	81 f9 ff 01 00 00    	cmp    $0x1ff,%ecx
  60b6f1:	77 19                	ja     0x60b70c
  60b6f3:	89 45 e8             	mov    %eax,-0x18(%rbp)
  60b6f6:	e8 b5 ba 6e 01       	call   0x1cf71b0
  60b6fb:	48 8d 55 e8          	lea    -0x18(%rbp),%rdx
  60b6ff:	be 03 00 00 00       	mov    $0x3,%esi
  60b704:	48 89 c7             	mov    %rax,%rdi
  60b707:	e8 b4 ba 6e 01       	call   0x1cf71c0
  60b70c:	44 8b 73 28          	mov    0x28(%rbx),%r14d
  60b710:	e8 fb 96 6e 01       	call   0x1cf4e10
  60b715:	41 83 fe ff          	cmp    $0xffffffff,%r14d
  60b719:	74 0f                	je     0x60b72a
  60b71b:	8a 4b 28             	mov    0x28(%rbx),%cl
  60b71e:	ba 01 00 00 00       	mov    $0x1,%edx
  60b723:	d3 e2                	shl    %cl,%edx
  60b725:	48 63 f2             	movslq %edx,%rsi
  60b728:	eb 05                	jmp    0x60b72f
  60b72a:	be 3f 00 00 00       	mov    $0x3f,%esi
  60b72f:	48 89 c7             	mov    %rax,%rdi
  60b732:	e8 e9 96 6e 01       	call   0x1cf4e20
  60b737:	48 8b 7b 08          	mov    0x8(%rbx),%rdi
  60b73b:	ff 13                	call   *(%rbx)
  60b73d:	89 43 24             	mov    %eax,0x24(%rbx)
  60b740:	31 c0                	xor    %eax,%eax
  60b742:	48 83 c4 10          	add    $0x10,%rsp
  60b746:	5b                   	pop    %rbx
  60b747:	41 5e                	pop    %r14
  60b749:	5d                   	pop    %rbp
  60b74a:	c3                   	ret
  60b74b:	90                   	nop
  60b74c:	90                   	nop
  60b74d:	90                   	nop
  60b74e:	90                   	nop
  60b74f:	90                   	nop
