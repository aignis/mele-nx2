
/home/icasula/e1-step3b-waitgraph/guest_image.bin:     file format binary


Disassembly of section .data:

00000000005eb960 <.data+0x5eb960>:
  5eb960:	39 57 7c             	cmp    %edx,0x7c(%rdi)
  5eb963:	73 0d                	jae    0x5eb972
  5eb965:	48 8d 05 0c 12 75 01 	lea    0x175120c(%rip),%rax        # 0x1d3cb78
  5eb96c:	48 89 07             	mov    %rax,(%rdi)
  5eb96f:	31 c0                	xor    %eax,%eax
  5eb971:	c3                   	ret
  5eb972:	8b 87 84 00 00 00    	mov    0x84(%rdi),%eax
  5eb978:	48 03 47 58          	add    0x58(%rdi),%rax
  5eb97c:	48 89 06             	mov    %rax,(%rsi)
  5eb97f:	b8 01 00 00 00       	mov    $0x1,%eax
  5eb984:	89 97 90 00 00 00    	mov    %edx,0x90(%rdi)
  5eb98a:	c3                   	ret
  5eb98b:	90                   	nop
  5eb98c:	90                   	nop
  5eb98d:	90                   	nop
  5eb98e:	90                   	nop
  5eb98f:	90                   	nop
  5eb990:	55                   	push   %rbp
  5eb991:	48 89 e5             	mov    %rsp,%rbp
  5eb994:	41 56                	push   %r14
  5eb996:	53                   	push   %rbx
  5eb997:	4c 8d b7 a0 00 00 00 	lea    0xa0(%rdi),%r14
  5eb99e:	48 89 fb             	mov    %rdi,%rbx
  5eb9a1:	4c 89 f7             	mov    %r14,%rdi
  5eb9a4:	e8 f7 90 70 01       	call   0x1cf4aa0
  5eb9a9:	8b 93 84 00 00 00    	mov    0x84(%rbx),%edx
  5eb9af:	8b 43 78             	mov    0x78(%rbx),%eax
  5eb9b2:	03 93 90 00 00 00    	add    0x90(%rbx),%edx
  5eb9b8:	89 93 84 00 00 00    	mov    %edx,0x84(%rbx)
  5eb9be:	0f af 43 74          	imul   0x74(%rbx),%eax
  5eb9c2:	29 c2                	sub    %eax,%edx
  5eb9c4:	72 14                	jb     0x5eb9da
  5eb9c6:	89 93 84 00 00 00    	mov    %edx,0x84(%rbx)
  5eb9cc:	89 c6                	mov    %eax,%esi
  5eb9ce:	48 8b 7b 58          	mov    0x58(%rbx),%rdi
  5eb9d2:	48 01 fe             	add    %rdi,%rsi
  5eb9d5:	e8 e6 ab 70 01       	call   0x1cf65c0
  5eb9da:	4c 89 f7             	mov    %r14,%rdi
  5eb9dd:	e8 ae 8f 70 01       	call   0x1cf4990
  5eb9e2:	b8 01 00 00 00       	mov    $0x1,%eax
  5eb9e7:	5b                   	pop    %rbx
  5eb9e8:	41 5e                	pop    %r14
  5eb9ea:	5d                   	pop    %rbp
  5eb9eb:	c3                   	ret
  5eb9ec:	90                   	nop
  5eb9ed:	90                   	nop
  5eb9ee:	90                   	nop
  5eb9ef:	90                   	nop
  5eb9f0:	81 fe 88 13 00 00    	cmp    $0x1388,%esi
  5eb9f6:	74 10                	je     0x5eba08
  5eb9f8:	81 fe 93 13 00 00    	cmp    $0x1393,%esi
  5eb9fe:	75 0e                	jne    0x5eba0e
  5eba00:	48 8b 87 a8 00 00 00 	mov    0xa8(%rdi),%rax
  5eba07:	c3                   	ret
  5eba08:	b8 0d 00 00 00       	mov    $0xd,%eax
  5eba0d:	c3                   	ret
  5eba0e:	31 c0                	xor    %eax,%eax
