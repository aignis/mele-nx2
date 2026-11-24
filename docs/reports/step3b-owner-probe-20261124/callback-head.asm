
/home/icasula/e1-step3b-waitgraph/guest_image.bin:     file format binary


Disassembly of section .data:

00000000005ead10 <.data+0x5ead10>:
  5ead10:	55                   	push   %rbp
  5ead11:	48 89 e5             	mov    %rsp,%rbp
  5ead14:	41 57                	push   %r15
  5ead16:	41 56                	push   %r14
  5ead18:	41 55                	push   %r13
  5ead1a:	41 54                	push   %r12
  5ead1c:	53                   	push   %rbx
  5ead1d:	48 81 ec 28 30 00 00 	sub    $0x3028,%rsp
  5ead24:	48 8b 05 75 ad 08 02 	mov    0x208ad75(%rip),%rax        # 0x2675aa0
  5ead2b:	48 85 c0             	test   %rax,%rax
  5ead2e:	0f 84 01 07 00 00    	je     0x5eb435
  5ead34:	66 83 3d d8 ad 08 02 	cmpw   $0x0,0x208add8(%rip)        # 0x2675b14
  5ead3b:	00
  5ead3c:	74 2d                	je     0x5ead6b
  5ead3e:	66 90                	xchg   %ax,%ax
  5ead40:	83 b8 a0 00 00 00 00 	cmpl   $0x0,0xa0(%rax)
  5ead47:	75 0d                	jne    0x5ead56
  5ead49:	83 78 44 00          	cmpl   $0x0,0x44(%rax)
  5ead4d:	74 07                	je     0x5ead56
  5ead4f:	c7 40 60 01 00 00 00 	movl   $0x1,0x60(%rax)
  5ead56:	48 8b 80 b4 00 00 00 	mov    0xb4(%rax),%rax
  5ead5d:	48 85 c0             	test   %rax,%rax
  5ead60:	75 de                	jne    0x5ead40
  5ead62:	66 c7 05 a9 ad 08 02 	movw   $0x0,0x208ada9(%rip)        # 0x2675b14
  5ead69:	00 00
  5ead6b:	69 1d 23 ad 08 02 00 	imul   $0xd500,0x208ad23(%rip),%ebx        # 0x2675a98
  5ead72:	d5 00 00
  5ead75:	48 8d 3d 2c ad 08 02 	lea    0x208ad2c(%rip),%rdi        # 0x2675aa8
  5ead7c:	ff 15 36 ad 08 02    	call   *0x208ad36(%rip)        # 0x2675ab8
  5ead82:	b9 01 00 00 00       	mov    $0x1,%ecx
  5ead87:	39 d8                	cmp    %ebx,%eax
  5ead89:	89 5d c0             	mov    %ebx,-0x40(%rbp)
  5ead8c:	0f 8c a5 06 00 00    	jl     0x5eb437
  5ead92:	45 31 f6             	xor    %r14d,%r14d
  5ead95:	66 66 2e 0f 1f 84 00 	data16 cs nopw 0x0(%rax,%rax,1)
  5ead9c:	00 00 00 00
  5eada0:	8b 1d f2 ac 08 02    	mov    0x208acf2(%rip),%ebx        # 0x2675a98
  5eada6:	48 8d bd b0 cf ff ff 	lea    -0x3050(%rbp),%rdi
  5eadad:	31 f6                	xor    %esi,%esi
  5eadaf:	89 d8                	mov    %ebx,%eax
  5eadb1:	41 89 df             	mov    %ebx,%r15d
  5eadb4:	c1 e0 09             	shl    $0x9,%eax
  5eadb7:	41 c1 e7 08          	shl    $0x8,%r15d
  5eadbb:	8d 04 40             	lea    (%rax,%rax,2),%eax
  5eadbe:	48 63 d0             	movslq %eax,%rdx
  5eadc1:	e8 4a b9 70 01       	call   0x1cf6710
  5eadc6:	4c 8b 25 d3 ac 08 02 	mov    0x208acd3(%rip),%r12        # 0x2675aa0
  5eadcd:	47 8d 2c 7f          	lea    (%r15,%r15,2),%r13d
  5eadd1:	83 fb 02             	cmp    $0x2,%ebx
  5eadd4:	0f 85 76 02 00 00    	jne    0x5eb050
  5eadda:	c5 f9 6e 1d 4a 1c 75 	vmovd  0x1751c4a(%rip),%xmm3        # 0x1d3ca2c
  5eade1:	01
  5eade2:	c5 fa 10 25 4a 1c 75 	vmovss 0x1751c4a(%rip),%xmm4        # 0x1d3ca34
  5eade9:	01
  5eadea:	4d 85 e4             	test   %r12,%r12
  5eaded:	0f 84 da 01 00 00    	je     0x5eafcd
  5eadf3:	4c 89 e2             	mov    %r12,%rdx
  5eadf6:	4c 89 e0             	mov    %r12,%rax
  5eadf9:	0f 1f 80 00 00 00 00 	nopl   0x0(%rax)
  5eae00:	49 8b b4 24 a4 00 00 	mov    0xa4(%r12),%rsi
  5eae07:	00
  5eae08:	b9 01 00 00 00       	mov    $0x1,%ecx
  5eae0d:	0f 1f 00             	nopl   (%rax)
  5eae10:	8b 12                	mov    (%rdx),%edx
  5eae12:	2b 50 28             	sub    0x28(%rax),%edx
  5eae15:	79 03                	jns    0x5eae1a
  5eae17:	03 50 0c             	add    0xc(%rax),%edx
  5eae1a:	3b 50 3c             	cmp    0x3c(%rax),%edx
  5eae1d:	48 8b 80 b4 00 00 00 	mov    0xb4(%rax),%rax
  5eae24:	41 0f 4c ce          	cmovl  %r14d,%ecx
  5eae28:	48 85 c0             	test   %rax,%rax
  5eae2b:	0f 84 7f 00 00 00    	je     0x5eaeb0
  5eae31:	48 39 b0 a4 00 00 00 	cmp    %rsi,0xa4(%rax)
  5eae38:	48 89 c2             	mov    %rax,%rdx
  5eae3b:	74 d3                	je     0x5eae10
  5eae3d:	48 89 c2             	mov    %rax,%rdx
  5eae40:	85 c9                	test   %ecx,%ecx
  5eae42:	4d 89 e2             	mov    %r12,%r10
  5eae45:	4c 0f 44 d0          	cmove  %rax,%r10
  5eae49:	74 75                	je     0x5eaec0
  5eae4b:	41 83 bc 24 a0 00 00 	cmpl   $0x0,0xa0(%r12)
  5eae52:	00 00
  5eae54:	0f 85 5d 01 00 00    	jne    0x5eafb7
  5eae5a:	41 83 7a 44 00       	cmpl   $0x0,0x44(%r10)
  5eae5f:	0f 84 52 01 00 00    	je     0x5eafb7
  5eae65:	c4 c1 7a 10 44 24 6c 	vmovss 0x6c(%r12),%xmm0
  5eae6c:	c4 c1 7a 10 54 24 70 	vmovss 0x70(%r12),%xmm2
  5eae73:	4d 8b 42 18          	mov    0x18(%r10),%r8
  5eae77:	49 8b 7a 28          	mov    0x28(%r10),%rdi
  5eae7b:	41 8b b4 24 98 00 00 	mov    0x98(%r12),%esi
  5eae82:	00
  5eae83:	45 8b 8c 24 94 00 00 	mov    0x94(%r12),%r9d
  5eae8a:	00
  5eae8b:	c4 c1 7a 59 4c 24 74 	vmulss 0x74(%r12),%xmm0,%xmm1
  5eae92:	c4 c1 7a 59 44 24 78 	vmulss 0x78(%r12),%xmm0,%xmm0
  5eae99:	c5 f8 2e da          	vucomiss %xmm2,%xmm3
  5eae9d:	76 32                	jbe    0x5eaed1
  5eae9f:	c5 fa 58 c0          	vaddss %xmm0,%xmm0,%xmm0
  5eaea3:	c5 ea 59 c0          	vmulss %xmm0,%xmm2,%xmm0
  5eaea7:	eb 42                	jmp    0x5eaeeb
  5eaea9:	0f 1f 80 00 00 00 00 	nopl   0x0(%rax)
  5eaeb0:	31 d2                	xor    %edx,%edx
  5eaeb2:	85 c9                	test   %ecx,%ecx
  5eaeb4:	4d 89 e2             	mov    %r12,%r10
  5eaeb7:	4c 0f 44 d0          	cmove  %rax,%r10
  5eaebb:	75 8e                	jne    0x5eae4b
  5eaebd:	0f 1f 00             	nopl   (%rax)
  5eaec0:	48 85 c0             	test   %rax,%rax
  5eaec3:	49 89 c4             	mov    %rax,%r12
  5eaec6:	0f 85 34 ff ff ff    	jne    0x5eae00
  5eaecc:	e9 fc 00 00 00       	jmp    0x5eafcd
  5eaed1:	c5 f8 2e d3          	vucomiss %xmm3,%xmm2
  5eaed5:	76 14                	jbe    0x5eaeeb
  5eaed7:	c5 fa 10 2d 51 1b 75 	vmovss 0x1751b51(%rip),%xmm5        # 0x1d3ca30
  5eaede:	01
  5eaedf:	c5 ea 58 d2          	vaddss %xmm2,%xmm2,%xmm2
  5eaee3:	c5 d2 5c d2          	vsubss %xmm2,%xmm5,%xmm2
  5eaee7:	c5 ea 59 c9          	vmulss %xmm1,%xmm2,%xmm1
  5eaeeb:	c5 f2 59 cc          	vmulss %xmm4,%xmm1,%xmm1
  5eaeef:	c5 fa 59 c4          	vmulss %xmm4,%xmm0,%xmm0
  5eaef3:	4d 89 e7             	mov    %r12,%r15
  5eaef6:	c5 7a 2c d9          	vcvttss2si %xmm1,%r11d
  5eaefa:	c5 7a 2c e0          	vcvttss2si %xmm0,%r12d
  5eaefe:	41 c1            	sar    $0x5,%r11d
