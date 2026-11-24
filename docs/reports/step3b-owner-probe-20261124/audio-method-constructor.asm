
/home/icasula/e1-step3b-waitgraph/guest_image.bin:     file format binary


Disassembly of section .data:

00000000005eb4f0 <.data+0x5eb4f0>:
  5eb4f0:	55                   	push   %rbp
  5eb4f1:	48 89 e5             	mov    %rsp,%rbp
  5eb4f4:	41 56                	push   %r14
  5eb4f6:	53                   	push   %rbx
  5eb4f7:	48 83 e4 e0          	and    $0xffffffffffffffe0,%rsp
  5eb4fb:	48 83 ec 20          	sub    $0x20,%rsp
  5eb4ff:	c5 f8 57 c0          	vxorps %xmm0,%xmm0,%xmm0
  5eb503:	48 8d 05 a6 02 00 00 	lea    0x2a6(%rip),%rax        # 0x5eb7b0
  5eb50a:	4c 8d 0d ff 02 00 00 	lea    0x2ff(%rip),%r9        # 0x5eb810
  5eb511:	48 89 fb             	mov    %rdi,%rbx
  5eb514:	4c 8d 15 75 04 00 00 	lea    0x475(%rip),%r10        # 0x5eb990
  5eb51b:	c5 fc 11 87 d0 00 00 	vmovups %ymm0,0xd0(%rdi)
  5eb522:	00
  5eb523:	c5 fc 11 47 20       	vmovups %ymm0,0x20(%rdi)
  5eb528:	c5 fc 11 07          	vmovups %ymm0,(%rdi)
  5eb52c:	c5 fc 11 47 40       	vmovups %ymm0,0x40(%rdi)
  5eb531:	c5 fc 11 47 60       	vmovups %ymm0,0x60(%rdi)
  5eb536:	c5 fc 11 87 c0 00 00 	vmovups %ymm0,0xc0(%rdi)
  5eb53d:	00
  5eb53e:	c5 fc 11 87 a0 00 00 	vmovups %ymm0,0xa0(%rdi)
  5eb545:	00
  5eb546:	c5 fc 11 87 80 00 00 	vmovups %ymm0,0x80(%rdi)
  5eb54d:	00
  5eb54e:	48 89 47 28          	mov    %rax,0x28(%rdi)
  5eb552:	4c 89 4f 10          	mov    %r9,0x10(%rdi)
  5eb556:	48 8d 05 43 03 00 00 	lea    0x343(%rip),%rax        # 0x5eb8a0
  5eb55d:	48 8d 3d dc 03 00 00 	lea    0x3dc(%rip),%rdi        # 0x5eb940
  5eb564:	4c 8d 0d 85 04 00 00 	lea    0x485(%rip),%r9        # 0x5eb9f0
  5eb56b:	c4 e1 f9 6e c0       	vmovq  %rax,%xmm0
  5eb570:	c4 e1 f9 6e cf       	vmovq  %rdi,%xmm1
  5eb575:	48 8d 05 14 03 00 00 	lea    0x314(%rip),%rax        # 0x5eb890
  5eb57c:	bf 03 00 00 00       	mov    $0x3,%edi
  5eb581:	48 89 43 08          	mov    %rax,0x8(%rbx)
  5eb585:	48 8d 05 d4 03 00 00 	lea    0x3d4(%rip),%rax        # 0x5eb960
  5eb58c:	c5 f1 6c c0          	vpunpcklqdq %xmm0,%xmm1,%xmm0
  5eb590:	c5 fa 7f 43 18       	vmovdqu %xmm0,0x18(%rbx)
  5eb595:	48 89 43 30          	mov    %rax,0x30(%rbx)
  5eb599:	48 8d 05 80 04 00 00 	lea    0x480(%rip),%rax        # 0x5eba20
  5eb5a0:	4c 89 53 38          	mov    %r10,0x38(%rbx)
  5eb5a4:	4c 89 4b 40          	mov    %r9,0x40(%rbx)
  5eb5a8:	48 89 43 48          	mov    %rax,0x48(%rbx)
  5eb5ac:	88 4b 65             	mov    %cl,0x65(%rbx)
  5eb5af:	c6             	movb   $0x1,0x67(%rbx)
