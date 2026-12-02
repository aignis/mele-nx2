
/tmp/me1-build/t2115/replay:     file format elf64-x86-64


Disassembly of section .text:

00000000032453ca <VideoCore::TextureCache::FindImage(VideoCore::TextureCache::ImageDesc&, bool)+0xaa>:
 32453ca:	4c 89 fd             	mov    %r15,%rbp
 32453cd:	48 c1 ed 14          	shr    $0x14,%rbp
 32453d1:	48 89 44 24 58       	mov    %rax,0x58(%rsp)
 32453d6:	48 39 c5             	cmp    %rax,%rbp
 32453d9:	0f 87 d8 01 00 00    	ja     32455b7 <VideoCore::TextureCache::FindImage(VideoCore::TextureCache::ImageDesc&, bool)+0x297>
 32453df:	4d 01 fd             	add    %r15,%r13
 32453e2:	48 8d 7c 24 40       	lea    0x40(%rsp),%rdi
 32453e7:	48 8b 54 24 08       	mov    0x8(%rsp),%rdx
 32453ec:	eb 14                	jmp    3245402 <VideoCore::TextureCache::FindImage(VideoCore::TextureCache::ImageDesc&, bool)+0xe2>
 32453ee:	66 90                	xchg   %ax,%ax
 32453f0:	48 8d 45 01          	lea    0x1(%rbp),%rax
 32453f4:	48 3b 6c 24 58       	cmp    0x58(%rsp),%rbp
 32453f9:	48 89 c5             	mov    %rax,%rbp
 32453fc:	0f 84 40 01 00 00    	je     3245542 <VideoCore::TextureCache::FindImage(VideoCore::TextureCache::ImageDesc&, bool)+0x222>
 3245402:	48 8b 82 48 2b 00 00 	mov    0x2b48(%rdx),%rax
 3245409:	48 89 e9             	mov    %rbp,%rcx
 324540c:	48 c1 e9 0a          	shr    $0xa,%rcx
 3245410:	48 8b 04 c8          	mov    (%rax,%rcx,8),%rax
 3245414:	48 85 c0             	test   %rax,%rax
 3245417:	74 d7                	je     32453f0 <VideoCore::TextureCache::FindImage(VideoCore::TextureCache::ImageDesc&, bool)+0xd0>
 3245419:	89 e9                	mov    %ebp,%ecx
 324541b:	81 e1 ff 03 00 00    	and    $0x3ff,%ecx
 3245421:	48 6b c9 58          	imul   $0x58,%rcx,%rcx
 3245425:	48 8b 5c 08 08       	mov    0x8(%rax,%rcx,1),%rbx
 324542a:	48 85 db             	test   %rbx,%rbx
 324542d:	74 c1                	je     32453f0 <VideoCore::TextureCache::FindImage(VideoCore::TextureCache::ImageDesc&, bool)+0xd0>
 324542f:	4c 8b 24 08          	mov    (%rax,%rcx,1),%r12
 3245433:	48 c1 e3 02          	shl    $0x2,%rbx
 3245437:	45 31 f6             	xor    %r14d,%r14d
 324543a:	eb 1f                	jmp    324545b <VideoCore::TextureCache::FindImage(VideoCore::TextureCache::ImageDesc&, bool)+0x13b>
 324543c:	0f 1f 40 00          	nopl   0x0(%rax)
 3245440:	89 0a                	mov    %ecx,(%rdx)
 3245442:	48 ff c0             	inc    %rax
 3245445:	48 89 84 24 f8 00 00 	mov    %rax,0xf8(%rsp)
 324544c:	00
 324544d:	49 83 c6 04          	add    $0x4,%r14
 3245451:	4c 39 f3             	cmp    %r14,%rbx
 3245454:	48                   	rex.W
 3245455:	8b                   	.byte 0x8b
