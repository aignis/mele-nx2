
/home/icasula/e1-step3b-waitgraph/guest_image.bin:     file format binary


Disassembly of section .data:

00000000005eb810 <.data+0x5eb810>:
  5eb810:	55                   	push   %rbp
  5eb811:	48 89 e5             	mov    %rsp,%rbp
  5eb814:	41 57                	push   %r15
  5eb816:	41 56                	push   %r14
  5eb818:	53                   	push   %rbx
  5eb819:	50                   	push   %rax
  5eb81a:	80 7f 67 00          	cmpb   $0x0,0x67(%rdi)
  5eb81e:	74 54                	je     0x5eb874
  5eb820:	4c 8d bf a0 00 00 00 	lea    0xa0(%rdi),%r15
  5eb827:	49 89 fe             	mov    %rdi,%r14
  5eb82a:	4c 89 ff             	mov    %r15,%rdi
  5eb82d:	e8 6e 92 70 01       	call   0x1cf4aa0
  5eb832:	41 8b 46 78          	mov    0x78(%r14),%eax
  5eb836:	41 8b 76 74          	mov    0x74(%r14),%esi
  5eb83a:	41 8b 8e 88 00 00 00 	mov    0x88(%r14),%ecx
  5eb841:	41 8b 96 84 00 00 00 	mov    0x84(%r14),%edx
  5eb848:	4c 89 ff             	mov    %r15,%rdi
  5eb84b:	0f af f0             	imul   %eax,%esi
  5eb84e:	0f af c8             	imul   %eax,%ecx
  5eb851:	89 f3                	mov    %esi,%ebx
  5eb853:	29 ca                	sub    %ecx,%edx
  5eb855:	31 c9                	xor    %ecx,%ecx
  5eb857:	29 c3                	sub    %eax,%ebx
  5eb859:	89 f0                	mov    %esi,%eax
  5eb85b:	f7 d8                	neg    %eax
  5eb85d:	39 f2                	cmp    %esi,%edx
  5eb85f:	0f 46 c1             	cmovbe %ecx,%eax
  5eb862:	29 d3                	sub    %edx,%ebx
  5eb864:	01 c3                	add    %eax,%ebx
  5eb866:	41 3b 5e 7c          	cmp    0x7c(%r14),%ebx
  5eb86a:	0f 42 d9             	cmovb  %ecx,%ebx
  5eb86d:	e8 1e 91 70 01       	call   0x1cf4990
  5eb872:	eb 02                	jmp    0x5eb876
  5eb874:	31 db                	xor    %ebx,%ebx
  5eb876:	89 d8                	mov    %ebx,%eax
  5eb878:	48 83 c4 08          	add    $0x8,%rsp
  5eb87c:	5b                   	pop    %rbx
  5eb87d:	41 5e                	pop    %r14
  5eb87f:	41                 	pop    %r15
