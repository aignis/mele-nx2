
/home/icasula/e1-step3b-waitgraph/guest_image.bin:     file format binary


Disassembly of section .data:

000000000060b790 <.data+0x60b790>:
  60b790:	55                   	push   %rbp
  60b791:	48 89 e5             	mov    %rsp,%rbp
  60b794:	41 56                	push   %r14
  60b796:	53                   	push   %rbx
  60b797:	48 8d 5f 0f          	lea    0xf(%rdi),%rbx
  60b79b:	31 f6                	xor    %esi,%esi
  60b79d:	31 d2                	xor    %edx,%edx
  60b79f:	c5 f8 57 c0          	vxorps %xmm0,%xmm0,%xmm0
  60b7a3:	45 31 f6             	xor    %r14d,%r14d
  60b7a6:	48 83 e3 f0          	and    $0xfffffffffffffff0,%rbx
  60b7aa:	48 89 5f 78          	mov    %rbx,0x78(%rdi)
  60b7ae:	48 89 df             	mov    %rbx,%rdi
  60b7b1:	c5 f8 11 43 10       	vmovups %xmm0,0x10(%rbx)
  60b7b6:	e8 95 92 6e 01       	call   0x1cf4a50
  60b7bb:	85 c0                	test   %eax,%eax
  60b7bd:	75 2b                	jne    0x60b7ea
  60b7bf:	48 8d 7b 08          	lea    0x8(%rbx),%rdi
  60b7c3:	31 f6                	xor    %esi,%esi
  60b7c5:	31 d2                	xor    %edx,%edx
  60b7c7:	45 31 f6             	xor    %r14d,%r14d
  60b7ca:	e8 41 a6 6e 01       	call   0x1cf5e10
  60b7cf:	85 c0                	test   %eax,%eax
  60b7d1:	74 0a                	je     0x60b7dd
  60b7d3:	48 89 df             	mov    %rbx,%rdi
  60b7d6:	e8 a5 91 6e 01       	call   0x1cf4980
  60b7db:	eb 0d                	jmp    0x60b7ea
  60b7dd:	41 be 01 00 00 00    	mov    $0x1,%r14d
  60b7e3:	c7 43 1c 00 00 03 00 	movl   $0x30000,0x1c(%rbx)
  60b7ea:	44 89 f0             	mov    %r14d,%eax
  60b7ed:	5b                   	pop    %rbx
  60b7ee:	41 5e                	pop    %r14
  60b7f0:	5d                   	pop    %rbp
  60b7f1:	c3                   	ret
  60b7f2:	90                   	nop
  60b7f3:	90                   	nop
  60b7f4:	90                   	nop
  60b7f5:	90                   	nop
  60b7f6:	90                   	nop
  60b7f7:	90                   	nop
  60b7f8:	90                   	nop
  60b7f9:	90                   	nop
  60b7fa:	90                   	nop
  60b7fb:	90                   	nop
  60b7fc:	90                   	nop
  60b7fd:	90                   	nop
  60b7fe:	90                   	nop
  60b7ff:	90                   	nop
  60b800:	55                   	push   %rbp
  60b801:	48 89 e5             	mov    %rsp,%rbp
  60b804:	53                   	push   %rbx
  60b805:	50                   	push   %rax
  60b806:	48 8b 5f 78          	mov    0x78(%rdi),%rbx
  60b80a:	48 89 df             	mov    %rbx,%rdi
  60b80d:	e8 6e 91 6e 01       	call   0x1cf4980
  60b812:	48 8d 7b 08          	lea    0x8(%rbx),%rdi
  60b816:	e8 95 a9 6e 01       	call   0x1cf61b0
  60b81b:	c7 43 1c 00 00 00 00 	movl   $0x0,0x1c(%rbx)
  60b822:	48 83 c4 08          	add    $0x8,%rsp
  60b826:	5b                   	pop    %rbx
  60b827:	5d                   	pop    %rbp
  60b828:	c3                   	ret
  60b829:	90                   	nop
  60b82a:	90                   	nop
  60b82b:	90                   	nop
  60b82c:	90                   	nop
  60b82d:	90                   	nop
  60b82e:	90                   	nop
  60b82f:	90                   	nop
  60b830:	55                   	push   %rbp
  60b831:	48 89 e5             	mov    %rsp,%rbp
  60b834:	53                   	push   %rbx
  60b835:	50                   	push   %rax
  60b836:	48 8b 5f 78          	mov    0x78(%rdi),%rbx
  60b83a:	ff 4b 18             	decl   0x18(%rbx)
  60b83d:	75 10                	jne    0x60b84f
  60b83f:	48 8d 7b 10          	lea    0x10(%rbx),%rdi
  60b843:	31 f6                	xor    %esi,%esi
  60b845:	e8 e6 fa ff ff       	call   0x60b330
  60b84a:	48 85 c0             	test   %rax,%rax
  60b84d:	78 07                	js     0x60b856
  60b84f:	48 83 c4 08          	add    $0x8,%rsp
  60b853:	5b                   	pop    %rbx
  60b854:	5d                   	pop    %rbp
  60b855:	c3                   	ret
  60b856:	48 89 df             	mov    %rbx,%rdi
  60b859:	e8 42 92 6e 01       	call   0x1cf4aa0
  60b85e:	48 8d 7b 08          	lea    0x8(%rbx),%rdi
  60b862:	e8 d9 a9 6e 01       	call   0x1cf6240
  60b867:	48 89 df             	mov    %rbx,%rdi
  60b86a:	48 83 c4 08          	add    $0x8,%rsp
  60b86e:	5b                   	pop    %rbx
  60b86f:	5d                   	pop    %rbp
  60b870:	e9 1b 91 6e 01       	jmp    0x1cf4990
  60b875:	90                   	nop
  60b876:	90                   	nop
  60b877:	90                   	nop
  60b878:	90                   	nop
  60b879:	90                   	nop
  60b87a:	90                   	nop
  60b87b:	90                   	nop
  60b87c:	90                   	nop
  60b87d:	90                   	nop
  60b87e:	90                   	nop
  60b87f:	90                   	nop
  60b880:	55                   	push   %rbp
  60b881:	48 89 e5             	mov    %rsp,%rbp
  60b884:	41 57                	push   %r15
  60b886:	41 56                	push   %r14
  60b888:	53                   	push   %rbx
  60b889:	50                   	push   %rax
  60b88a:	48 8b 5f 78          	mov    0x78(%rdi),%rbx
  60b88e:	41 89 f6             	mov    %esi,%r14d
  60b891:	e8 7a 95 6e 01       	call   0x1cf4e10
  60b896:	48 8d 7b 10          	lea    0x10(%rbx),%rdi
  60b89a:	48 8d 75 e0          	lea    -0x20(%rbp),%rsi
  60b89e:	48 89 c2             	mov    %rax,%rdx
  60b8a1:	49 89 c7             	mov    %rax,%r15
  60b8a4:	48 c7 45 e0 00 00 00 	movq   $0x0,-0x20(%rbp)
  60b8ab:	00
  60b8ac:	e8 5f fa ff ff       	call   0x60b310
  60b8b1:	85 c0                	test   %eax,%eax
  60b8b3:	74 17                	je     0x60b8cc
  60b8b5:	c7 43 18 01 00 00 00 	movl   $0x1,0x18(%rbx)
  60b8bc:	b8 01 00 00 00       	mov    $0x1,%eax
  60b8c1:	48 83 c4 08          	add    $0x8,%rsp
  60b8c5:	5b                   	pop    %rbx
  60b8c6:	41 5e                	pop    %r14
  60b8c8:	41 5f                	pop    %r15
  60b8ca:	5d                   	pop    %rbp
  60b8cb:	c3                   	ret
  60b8cc:	48 8b 75 e0          	mov    -0x20(%rbp),%rsi
  60b8d0:	b8 00 3f 00 00       	mov    $0x3f00,%eax
  60b8d5:	c4 e2 f8 f7 c6       	bextr  %rax,%rsi,%rax
  60b8da:	4c 39 f8             	cmp    %r15,%rax
  60b8dd:	75 05                	jne    0x60b8e4
  60b8df:	ff 43 18             	incl   0x18(%rbx)
  60b8e2:	eb d8                	jmp    0x60b8bc
  60b8e4:	45 85 f6             	test   %r14d,%r14d
  60b8e7:	74 10                	je     0x60b8f9
  60b8e9:	48 89 df             	mov    %rbx,%rdi
  60b8ec:	4c 89 fa             	mov    %r15,%rdx
  60b8ef:	44 89 f1             	mov    %r14d,%ecx
  60b8f2:	e8 09 00 00 00       	call   0x60b900
  60b8f7:	eb c8                	jmp    0x60b8c1
  60b8f9:	31 c0                	xor    %eax,%eax
  60b8fb:	eb c4                	jmp    0x60b8c1
  60b8fd:	90                   	nop
  60b8fe:	90                   	nop
  60b8ff:	90                   	nop
  60b900:	55                   	push   %rbp
  60b901:	48 89 e5             	mov    %rsp,%rbp
  60b904:	41 57                	push   %r15
  60b906:	41 56                	push   %r14
  60b908:	41 55                	push   %r13
  60b90a:	41 54                	push   %r12
  60b90c:	53                   	push   %rbx
  60b90d:	48 83 ec 28          	sub    $0x28,%rsp
  60b911:	89 cb                	mov    %ecx,%ebx
  60b913:	49 89 d7             	mov    %rdx,%r15
  60b916:	4c 8d 77 10          	lea    0x10(%rdi),%r14
  60b91a:	4c 8d 65 d0          	lea    -0x30(%rbp),%r12
  60b91e:	45 31 ed             	xor    %r13d,%r13d
  60b921:	48 89 75 d0          	mov    %rsi,-0x30(%rbp)
  60b925:	48 89 7d c8          	mov    %rdi,-0x38(%rbp)
  60b929:	0f 1f 80 00 00 00 00 	nopl   0x0(%rax)
  60b930:	41 83 fd 64          	cmp    $0x64,%r13d
  60b934:	f3 90                	pause
  60b936:	72 02                	jb     0x60b93a
  60b938:	f3 90                	pause
  60b93a:	48 83 7d d0 00       	cmpq   $0x0,-0x30(%rbp)
  60b93f:	74 1f                	je     0x60b960
  60b941:	4c 89 f7             	mov    %r14,%rdi
  60b944:	e8 b7 f9 ff ff       	call   0x60b300
  60b949:	48 89 45 d0          	mov    %rax,-0x30(%rbp)
  60b94d:	41 ff c5             	inc    %r13d
  60b950:	41 83 fd 66          	cmp    $0x66,%r13d
  60b954:	72 da                	jb     0x60b930
  60b956:	eb 27                	jmp    0x60b97f
  60b958:	0f 1f 84 00 00 00 00 	nopl   0x0(%rax,%rax,1)
  60b95f:	00
  60b960:	4c 89 f7             	mov    %r14,%rdi
  60b963:	4c 89 e6             	mov    %r12,%rsi
  60b966:	4c 89 fa             	mov    %r15,%rdx
  60b969:	e8 a2 f9 ff ff       	call   0x60b310
  60b96e:	85 c0                	test   %eax,%eax
  60b970:	0f 85 be 00 00 00    	jne    0x60ba34
  60b976:	41 ff c5             	inc    %r13d
  60b979:	41 83 fd 66          	cmp    $0x66,%r13d
  60b97d:	72 b1                	jb     0x60b930
  60b97f:	41 89 dc             	mov    %ebx,%r12d
  60b982:	48 8b 5d c8          	mov    -0x38(%rbp),%rbx
  60b986:	48 89 df             	mov    %rbx,%rdi
  60b989:	e8 12 91 6e 01       	call   0x1cf4aa0
  60b98e:	48 8d 43 08          	lea    0x8(%rbx),%rax
  60b992:	41 83 fc ff          	cmp    $0xffffffff,%r12d
  60b996:	48 89 45 b8          	mov    %rax,-0x48(%rbp)
  60b99a:	0f 84 a4 00 00 00    	je     0x60ba44
  60b9a0:	41 69 c4 e8 03 00 00 	imul   $0x3e8,%r12d,%eax
  60b9a7:	44 89 e1             	mov    %r12d,%ecx
  60b9aa:	49 bc 00 00 00 00 00 	movabs $0x8000000000000000,%r12
  60b9b1:	00 00 80
  60b9b4:	4c 8d 6d d0          	lea    -0x30(%rbp),%r13
  60b9b8:	31 db                	xor    %ebx,%ebx
  60b9ba:	89 45 c4             	mov    %eax,-0x3c(%rbp)
  60b9bd:	eb 21                	jmp    0x60b9e0
  60b9bf:	4c 89 f7             	mov    %r14,%rdi
  60b9c2:	85 db                	test   %ebx,%ebx
  60b9c4:	b8 01 00 00 00       	mov    $0x1,%eax
  60b9c9:	0f 44 d8             	cmove  %eax,%ebx
  60b9cc:	e8 2f f9 ff ff       	call   0x60b300
  60b9d1:	48 89 45 d0          	mov    %rax,-0x30(%rbp)
  60b9d5:	66 66 2e 0f 1f 84 00 	data16 cs nopw 0x0(%rax,%rax,1)
  60b9dc:	00 00 00 00
  60b9e0:	48 8b 55 d0          	mov    -0x30(%rbp),%rdx
  60b9e4:	48 85 d2             	test   %rdx,%rdx
  60b9e7:	74 37                	je     0x60ba20
  60b9e9:	4c 09 e2             	or     %r12,%rdx
  60b9ec:	4c 89 f7             	mov    %r14,%rdi
  60b9ef:	4c 89 ee             	mov    %r13,%rsi
  60b9f2:	e8 19 f9 ff ff       	call   0x60b310
  60b9f7:	85 c0                	test   %eax,%eax
  60b9f9:	74 e5                	je     0x60b9e0
  60b9fb:	8b 55 c0             	mov    -0x40(%rbp),%edx
  60b9fe:	85 db                	test   %ebx,%ebx
  60ba00:	48 8b 7d b8          	mov    -0x48(%rbp),%rdi
  60ba04:	48 8b 75 c8          	mov    -0x38(%rbp),%rsi
  60ba08:	0f 44 55 c4          	cmove  -0x3c(%rbp),%edx
  60ba0c:	89 55 c0             	mov    %edx,-0x40(%rbp)
  60ba0f:	e8 dc a6 6e 01       	call   0x1cf60f0
  60ba14:	3d 3c 00 02 80       	cmp    $0x8002003c,%eax
  60ba19:	75 a4                	jne    0x60b9bf
  60ba1b:	e9 b6 00 00 00       	jmp    0x60bad6
  60ba20:	4c 89 f7             	mov    %r14,%rdi
  60ba23:	4c 89 ee             	mov    %r13,%rsi
  60ba26:	4c 89 fa             	mov    %r15,%rdx
  60ba29:	e8 e2 f8 ff ff       	call   0x60b310
  60ba2e:	85 c0                	test   %eax,%eax
  60ba30:	74 ae                	je     0x60b9e0
  60ba32:	eb 7e                	jmp    0x60bab2
  60ba34:	48 8b 45 c8          	mov    -0x38(%rbp),%rax
  60ba38:	c7 40 18 01 00 00 00 	movl   $0x1,0x18(%rax)
  60ba3f:	e9 7e 00 00 00       	jmp    0x60bac2
  60ba44:	49 bc 00 00 00 00 00 	movabs $0x8000000000000000,%r12
  60ba4b:	00 00 80
  60ba4e:	4c 8d 6d d0          	lea    -0x30(%rbp),%r13
  60ba52:	eb 25                	jmp    0x60ba79
  60ba54:	66 66 66 2e 0f 1f 84 	data16 data16 cs nopw 0x0(%rax,%rax,1)
  60ba5b:	00 00 00 00 00
  60ba60:	48 8b 7d b8          	mov    -0x48(%rbp),%rdi
  60ba64:	48 8b 75 c8          	mov    -0x38(%rbp),%rsi
  60ba68:	e8 b3 a3 6e 01       	call   0x1cf5e20
  60ba6d:	4c 89 f7             	mov    %r14,%rdi
  60ba70:	e8 8b f8 ff ff       	call   0x60b300
  60ba75:	48 89 45 d0          	mov    %rax,-0x30(%rbp)
  60ba79:	48 8b 55 d0          	mov    -0x30(%rbp),%rdx
  60ba7d:	48 85 d2             	test   %rdx,%rdx
  60ba80:	74 1e                	je     0x60baa0
  60ba82:	4c 09 e2             	or     %r12,%rdx
  60ba85:	4c 89 f7             	mov    %r14,%rdi
  60ba88:	4c 89 ee             	mov    %r13,%rsi
  60ba8b:	e8 80 f8 ff ff       	call   0x60b310
  60ba90:	85 c0                	test   %eax,%eax
  60ba92:	74 e5                	je     0x60ba79
  60ba94:	eb ca                	jmp    0x60ba60
  60ba96:	66 2e 0f 1f 84 00 00 	cs nopw 0x0(%rax,%rax,1)
  60ba9d:	00 00 00
  60baa0:	4c 89 f7             	mov    %r14,%rdi
  60baa3:	4c 89 ee             	mov    %r13,%rsi
  60baa6:	4c 89 fa             	mov    %r15,%rdx
  60baa9:	e8 62 f8 ff ff       	call   0x60b310
  60baae:	85 c0                	test   %eax,%eax
  60bab0:	74 c7                	je     0x60ba79
  60bab2:	48 8b 7d c8          	mov    -0x38(%rbp),%rdi
  60bab6:	c7 47 18 01 00 00 00 	movl   $0x1,0x18(%rdi)
  60babd:	e8 ce 8e 6e 01       	call   0x1cf4990
  60bac2:	b8 01 00 00 00       	mov    $0x1,%eax
  60bac7:	48 83 c4 28          	add    $0x28,%rsp
  60bacb:	5b                   	pop    %rbx
  60bacc:	41 5c                	pop    %r12
  60bace:	41 5d                	pop    %r13
  60bad0:	41 5e                	pop    %r14
  60bad2:	41 5f                	pop    %r15
  60bad4:	5d                   	pop    %rbp
  60bad5:	c3                   	ret
  60bad6:	48 8b 7d c8          	mov    -0x38(%rbp),%rdi
  60bada:	e8 b1 8e 6e 01       	call   0x1cf4990
  60badf:	31 c0                	xor    %eax,%eax
  60bae1:	eb e4                	jmp    0x60bac7
  60bae3:	90                   	nop
  60bae4:	90                   	nop
  60bae5:	90                   	nop
  60bae6:	90                   	nop
  60bae7:	90                   	nop
  60bae8:	90                   	nop
  60bae9:	90                   	nop
  60baea:	90                   	nop
  60baeb:	90                   	nop
  60baec:	90                   	nop
  60baed:	90                   	nop
  60baee:	90                   	nop
  60baef:	90                   	nop
  60baf0:	55                   	push   %rbp
  60baf1:	48 89 e5             	mov    %rsp,%rbp
  60baf4:	41 56                	push   %r14
  60baf6:	53                   	push   %rbx
  60baf7:	48 83 ec 10          	sub    $0x10,%rsp
  60bafb:	48 8b 5f 78          	mov    0x78(%rdi),%rbx
  60baff:	e8 0c 93 6e 01       	call   0x1cf4e10
  60bb04:	48 8d 7b 10          	lea    0x10(%rbx),%rdi
  60bb08:	48 8d 75 e8          	lea    -0x18(%rbp),%rsi
  60bb0c:	48 89 c2             	mov    %rax,%rdx
  60bb0f:	49 89 c6             	mov    %rax,%r14
  60bb12:	48 c7 45 e8 00 00 00 	movq   $0x0,-0x18(%rbp)
  60bb19:	00
  60bb1a:	e8 f1 f7 ff ff       	call   0x60b310
  60bb1f:	85 c0                	test   %eax,%eax
  60bb21:	74 10                	je     0x60bb33
  60bb23:	c7 43 18 01 00 00 00 	movl   $0x1,0x18(%rbx)
  60bb2a:	48 83 c4 10          	add    $0x10,%rsp
  60bb2e:	5b                   	pop    %rbx
  60bb2f:	41 5e                	pop    %r14
  60bb31:	5d                   	pop    %rbp
  60bb32:	c3                   	ret
  60bb33:	48 8b 75 e8          	mov    -0x18(%rbp),%rsi
  60bb37:	b8 00 3f 00 00       	mov    $0x3f00,%eax
  60bb3c:	c4 e2 f8 f7 c6       	bextr  %rax,%rsi,%rax
  60bb41:	4c 39 f0             	cmp    %r14,%rax
  60bb44:	75 05                	jne    0x60bb4b
  60bb46:	ff 43 18             	incl   0x18(%rbx)
  60bb49:	eb df                	jmp    0x60bb2a
  60bb4b:	b9 ff ff ff ff       	mov    $0xffffffff,%ecx
  60bb50:	48 89 df             	mov    %rbx,%rdi
  60bb53:	4c 89 f2             	mov    %r14,%rdx
  60bb56:	e8 a5 fd ff ff       	call   0x60b900
  60bb5b:	eb cd                	jmp    0x60bb2a
  60bb5d:	90                   	nop
  60bb5e:	90                   	nop
  60bb5f:	90                   	nop
