
/home/icasula/e1-step3b-waitgraph/guest_image.bin:     file format binary


Disassembly of section .data:

00000000005eb2c0 <.data+0x5eb2c0>:
  5eb2c0:	48 89 d7             	mov    %rdx,%rdi
  5eb2c3:	49 89 c9             	mov    %rcx,%r9
  5eb2c6:	48 29 cf             	sub    %rcx,%rdi
  5eb2c9:	72 07                	jb     0x5eb2d2
  5eb2cb:	49 03 7f 10          	add    0x10(%r15),%rdi
  5eb2cf:	48 89 fa             	mov    %rdi,%rdx
  5eb2d2:	0f bf 3a             	movswl (%rdx),%edi
  5eb2d5:	8b 45 bc             	mov    -0x44(%rbp),%eax
  5eb2d8:	c5 f9 6e 55 d4       	vmovd  -0x2c(%rbp),%xmm2
  5eb2dd:	45 89 f4             	mov    %r14d,%r12d
  5eb2e0:	c4 a1 7e 6f 9c 05 b0 	vmovdqu -0x3050(%rbp,%r8,1),%ymm3
  5eb2e7:	cf ff ff
  5eb2ea:	01 de                	add    %ebx,%esi
  5eb2ec:	4c 89 c9             	mov    %r9,%rcx
  5eb2ef:	c5 f9 6e cf          	vmovd  %edi,%xmm1
  5eb2f3:	0f af c7             	imul   %edi,%eax
  5eb2f6:	0f bf 7a 02          	movswl 0x2(%rdx),%edi
  5eb2fa:	c4 c3 69 22 d3 01    	vpinsrd $0x1,%r11d,%xmm2,%xmm2
  5eb300:	44 0f af e7          	imul   %edi,%r12d
  5eb304:	c4 e3 71 22 cf 01    	vpinsrd $0x1,%edi,%xmm1,%xmm1
  5eb30a:	41 01 c4             	add    %eax,%r12d
  5eb30d:	89 f0                	mov    %esi,%eax
  5eb30f:	0f b7 f6             	movzwl %si,%esi
  5eb312:	41 c1 fc 0b          	sar    $0xb,%r12d
  5eb316:	c1 e8 0e             	shr    $0xe,%eax
  5eb319:	c4 c3 69 22 d4 02    	vpinsrd $0x2,%r12d,%xmm2,%xmm2
  5eb31f:	83 e0 fc             	and    $0xfffffffc,%eax
  5eb322:	48 01 c2             	add    %rax,%rdx
  5eb325:	c4 c3 71 22 ca 02    	vpinsrd $0x2,%r10d,%xmm1,%xmm1
  5eb32b:	c4 c3 69 22 d4 03    	vpinsrd $0x3,%r12d,%xmm2,%xmm2
  5eb331:	c4 c3 71 22 cd 03    	vpinsrd $0x3,%r13d,%xmm1,%xmm1
  5eb337:	c4 e2 69 40 d1       	vpmulld %xmm1,%xmm2,%xmm2
  5eb33c:	c5 f9 70 c9 44       	vpshufd $0x44,%xmm1,%xmm1
  5eb341:	c4 e2 79 40 c9       	vpmulld %xmm1,%xmm0,%xmm1
  5eb346:	c5 e1 fe d2          	vpaddd %xmm2,%xmm3,%xmm2
  5eb34a:	c4 e3 7d 19 db 01    	vextractf128 $0x1,%ymm3,%xmm3
  5eb350:	c5 e1 fe c9          	vpaddd %xmm1,%xmm3,%xmm1
  5eb354:	c4 e3 6d 18 c9 01    	vinsertf128 $0x1,%xmm1,%ymm2,%ymm1
  5eb35a:	c4 a1 7c 11 8c 05 b0 	vmovups %ymm1,-0x3050(%rbp,%r8,1)
  5eb361:	cf ff ff
  5eb364:	49 83 c0 20          	add    $0x20,%r8
  5eb368:	41 81 f8 00 30 00 00 	cmp    $0x3000,%r8d
  5eb36f:	0f 85 4b ff ff ff    	jne    0x5eb2c0
  5eb375:	48 8b 45 b0          	mov    -0x50(%rbp),%rax
  5eb379:	45 31 f6             	xor    %r14d,%r14d
  5eb37c:	89 b0 98 00 00 00    	mov    %esi,0x98(%rax)
  5eb382:	49 89 57 28          	mov    %rdx,0x28(%r15)
  5eb386:	49 8b 97 b4 00 00 00 	mov    0xb4(%r15),%rdx
  5eb38d:	48 89 d0             	mov    %rdx,%rax
  5eb390:	48 85 c0             	test   %rax,%rax
  5eb393:	49 89 c4             	mov    %rax,%r12
  5eb396:	0f 85 e4 fc ff ff    	jne    0x5eb080
  5eb39c:	0f 1f 40 00          	nopl   0x0(%rax)
  5eb3a0:	8b 55 c4             	mov    -0x3c(%rbp),%edx
  5eb3a3:	4c 8d 3d fe a6 08 02 	lea    0x208a6fe(%rip),%r15        # 0x2675aa8
  5eb3aa:	48 8d 75 c8          	lea    -0x38(%rbp),%rsi
  5eb3ae:	4c 89 ff             	mov    %r15,%rdi
  5eb3b1:	89 d0                	mov    %edx,%eax
  5eb3b3:	c1 e8 1f             	shr    $0x1f,%eax
  5eb3b6:	01 d0                	add    %edx,%eax
  5eb3b8:	d1 f8                	sar    $1,%eax
  5eb3ba:	48 63 d8             	movslq %eax,%rbx
  5eb3bd:	48 c1 e3 02          	shl    $0x2,%rbx
  5eb3c1:	ff 15 11 a7 08 02    	call   *0x208a711(%rip)        # 0x2675ad8
  5eb3c7:	48 85 db             	test   %rbx,%rbx
  5eb3ca:	be 01 80 ff ff       	mov    $0xffff8001,%esi
  5eb3cf:	74 42                	je     0x5eb413
  5eb3d1:	48 8d 85 b0 cf ff ff 	lea    -0x3050(%rbp),%rax
  5eb3d8:	0f 1f 84 00 00 00 00 	nopl   0x0(%rax,%rax,1)
  5eb3df:	00
  5eb3e0:	8b 10                	mov    (%rax),%edx
  5eb3e2:	b9 ff 7f 00 00       	mov    $0x7fff,%ecx
  5eb3e7:	81 fa ff ff ff 01    	cmp    $0x1ffffff,%edx
  5eb3ed:	7f 0e                	jg     0x5eb3fd
  5eb3ef:	89 d1                	mov    %edx,%ecx
  5eb3f1:	c1 f9 0a             	sar    $0xa,%ecx
  5eb3f4:	81 fa 00 04 00 fe    	cmp    $0xfe000400,%edx
  5eb3fa:	0f 4c ce             	cmovl  %esi,%ecx
  5eb3fd:	48 8b 55 c8          	mov    -0x38(%rbp),%rdx
  5eb401:	48 83 c0 04          	add    $0x4,%rax
  5eb405:	66 89 0a             	mov    %cx,(%rdx)
  5eb408:	48 83 45 c8 02       	addq   $0x2,-0x38(%rbp)
  5eb40d:	48 83 c3 fc          	add    $0xfffffffffffffffc,%rbx
  5eb411:	75 cd                	jne    0x5eb3e0
  5eb413:	4c 89 ff             	mov    %r15,%rdi
  5eb416:	ff 15 c4 a6 08 02    	call   *0x208a6c4(%rip)        # 0x2675ae0
  5eb41c:	4c 89 ff             	mov    %r15,%rdi
  5eb41f:	ff 15 93 a6 08 02    	call   *0x208a693(%rip)        # 0x2675ab8
  5eb425:	3b 45 c0             	cmp    -0x40(%rbp),%eax
  5eb428:	0f 8d 72 f9 ff ff    	jge    0x5eada0
  5eb42e:	b9 01 00 00 00       	mov    $0x1,%ecx
  5eb433:	eb 02                	jmp    0x5eb437
  5eb435:	31 c9                	xor    %ecx,%ecx
  5eb437:	89 c8                	mov    %ecx,%eax
  5eb439:	48 81 c4 28 30 00 00 	add    $0x3028,%rsp
  5eb440:	5b                   	pop    %rbx
  5eb441:	41 5c                	pop    %r12
  5eb443:	41 5d                	pop    %r13
  5eb445:	41 5e                	pop    %r14
  5eb447:	41 5f                	pop    %r15
  5eb449:	5d                   	pop    %rbp
  5eb44a:	c3                   	ret
  5eb44b:	90                   	nop
  5eb44c:	90                   	nop
  5eb44d:	90                   	nop
  5eb44e:	90                   	nop
  5eb44f:	90                   	nop
