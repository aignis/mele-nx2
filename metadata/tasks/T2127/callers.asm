 2d8e8b1:	c7 84 24 d0 01 00 00 	movl   $0x4,0x1d0(%rsp)
 2d8e8b8:	04 00 00 00
 2d8e8bc:	48 8b bb c0 23 00 00 	mov    0x23c0(%rbx),%rdi
 2d8e8c3:	4c 89 fe             	mov    %r15,%rsi
 2d8e8c6:	31 d2                	xor    %edx,%edx
 2d8e8c8:	e8 53 6a 4b 00       	call   3245320 <VideoCore::TextureCache::FindImage(VideoCore::TextureCache::ImageDesc&, bool)>
 2d8e8cd:	48 8b bb c0 23 00 00 	mov    0x23c0(%rbx),%rdi
 2d8e8d4:	4c 8b b7 20 29 00 00 	mov    0x2920(%rdi),%r14
 31f42ba:	c7 84 24 b0 03 00 00 	movl   $0x4,0x3b0(%rsp)
 31f42c1:	04 00 00 00
 31f42c5:	48 8b bb c0 23 00 00 	mov    0x23c0(%rbx),%rdi
 31f42cc:	4c 89 f6             	mov    %r14,%rsi
 31f42cf:	31 d2                	xor    %edx,%edx
 31f42d1:	e8 4a 10 05 00       	call   3245320 <VideoCore::TextureCache::FindImage(VideoCore::TextureCache::ImageDesc&, bool)>
 31f42d6:	89 c5                	mov    %eax,%ebp
 31f42d8:	4c 8b bb c0 23 00 00 	mov    0x23c0(%rbx),%r15
 31fe5db:	02 00 00 00
 31fe5df:	4c 8d bb 10 08 00 00 	lea    0x810(%rbx),%r15
 31fe5e6:	4c 89 ff             	mov    %r15,%rdi
 31fe5e9:	4c 89 e6             	mov    %r12,%rsi
 31fe5ec:	31 d2                	xor    %edx,%edx
 31fe5ee:	e8 2d 6d 04 00       	call   3245320 <VideoCore::TextureCache::FindImage(VideoCore::TextureCache::ImageDesc&, bool)>
 31fe5f3:	89 c5                	mov    %eax,%ebp
 31fe5f5:	4c 89 ff             	mov    %r15,%rdi
 31feb32:	02 00 00 00
 31feb36:	4c 8d a3 10 08 00 00 	lea    0x810(%rbx),%r12
 31feb3d:	4c 89 e7             	mov    %r12,%rdi
 31feb40:	4c 89 f6             	mov    %r14,%rsi
 31feb43:	ba 01 00 00 00       	mov    $0x1,%edx
 31feb48:	e8 d3 67 04 00       	call   3245320 <VideoCore::TextureCache::FindImage(VideoCore::TextureCache::ImageDesc&, bool)>
 31feb4d:	89 c0                	mov    %eax,%eax
 31feb4f:	4c 69 f0 c0 02 00 00 	imul   $0x2c0,%rax,%r14
 31feb60:	4c 89 f6             	mov    %r14,%rsi
 31feb63:	e8 e8 72 04 00       	call   3245e50 <VideoCore::TextureCache::TouchImage(VideoCore::Image const&)>
 31feb68:	4c 89 e7             	mov    %r12,%rdi
 31feb6b:	4c 89 fe             	mov    %r15,%rsi
 31feb6e:	ba 01 00 00 00       	mov    $0x1,%edx
 31feb73:	e8 a8 67 04 00       	call   3245320 <VideoCore::TextureCache::FindImage(VideoCore::TextureCache::ImageDesc&, bool)>
 31feb78:	89 c0                	mov    %eax,%eax
 31feb7a:	4c 69 f8 c0 02 00 00 	imul   $0x2c0,%rax,%r15
 31fee60:	00
 31fee61:	48 89 ef             	mov    %rbp,%rdi
 31fee64:	48 8d b4 24 c8 00 00 	lea    0xc8(%rsp),%rsi
 31fee6b:	00
 31fee6c:	31 d2                	xor    %edx,%edx
 31fee6e:	e8 ad 64 04 00       	call   3245320 <VideoCore::TextureCache::FindImage(VideoCore::TextureCache::ImageDesc&, bool)>
 31fee73:	89 c0                	mov    %eax,%eax
 31fee75:	4c 69 f8 c0 02 00 00 	imul   $0x2c0,%rax,%r15
 31fee87:	4c 89 fe             	mov    %r15,%rsi
 31fee8a:	e8 c1 6f 04 00       	call   3245e50 <VideoCore::TextureCache::TouchImage(VideoCore::Image const&)>
 31fee8f:	48 89 ef             	mov    %rbp,%rdi
 31fee92:	4c 89 ee             	mov    %r13,%rsi
 31fee95:	31 d2                	xor    %edx,%edx
 31fee97:	e8 84 64 04 00       	call   3245320 <VideoCore::TextureCache::FindImage(VideoCore::TextureCache::ImageDesc&, bool)>
 31fee9c:	89 c0                	mov    %eax,%eax
 31fee9e:	4c 69 e0 c0 02 00 00 	imul   $0x2c0,%rax,%r12
 31ff47e:	c7 83 40 41 00 00 02 	movl   $0x2,0x4140(%rbx)
 31ff485:	00 00 00
 31ff488:	48 89 ef             	mov    %rbp,%rdi
 31ff48b:	4c 89 fe             	mov    %r15,%rsi
 31ff48e:	31 d2                	xor    %edx,%edx
 31ff490:	e8 8b 5e 04 00       	call   3245320 <VideoCore::TextureCache::FindImage(VideoCore::TextureCache::ImageDesc&, bool)>
 31ff495:	48 8b 54 24 10       	mov    0x10(%rsp),%rdx
 31ff49a:	48 8b 8a 18 5a 00 00 	mov    0x5a18(%rdx),%rcx
 31ff5ec:	00 00 00
 31ff5ef:	4c 8d b3 10 08 00 00 	lea    0x810(%rbx),%r14
 31ff5f6:	4c 89 f7             	mov    %r14,%rdi
 31ff5f9:	4c 89 fe             	mov    %r15,%rsi
 31ff5fc:	31 d2                	xor    %edx,%edx
 31ff5fe:	e8 1d 5d 04 00       	call   3245320 <VideoCore::TextureCache::FindImage(VideoCore::TextureCache::ImageDesc&, bool)>
 31ff603:	48 8b 8b 18 5a 00 00 	mov    0x5a18(%rbx),%rcx
 31ff60a:	48 83 f9 40          	cmp    $0x40,%rcx
 32000b2:	74 53                	je     3200107 <Vulkan::Rasterizer::BeginRendering(Vulkan::GraphicsPipeline const*)+0x227>
 32000b4:	4c 89 ff             	mov    %r15,%rdi
 32000b7:	48 8b b4 24 a0 00 00 	mov    0xa0(%rsp),%rsi
 32000be:	00
 32000bf:	31 d2                	xor    %edx,%edx
 32000c1:	e8 5a 52 04 00       	call   3245320 <VideoCore::TextureCache::FindImage(VideoCore::TextureCache::ImageDesc&, bool)>
 32000c6:	49 8b 8d 18 5a 00 00 	mov    0x5a18(%r13),%rcx
 32000cd:	48 83 f9 40          	cmp    $0x40,%rcx
 3203612:	01 00 00 00
 3203616:	4c 89 ef             	mov    %r13,%rdi
 3203619:	48 8b b4 24 c0 00 00 	mov    0xc0(%rsp),%rsi
 3203620:	00
 3203621:	31 d2                	xor    %edx,%edx
 3203623:	e8 f8 1c 04 00       	call   3245320 <VideoCore::TextureCache::FindImage(VideoCore::TextureCache::ImageDesc&, bool)>
 3203628:	48 8b ac 24 90 01 00 	mov    0x190(%rsp),%rbp
 320362f:	00
 3203992:	88 44 24 14          	mov    %al,0x14(%rsp)
 3203996:	88 83 bc 02 00 00    	mov    %al,0x2bc(%rbx)
 320399c:	48 8b 7c 24 18       	mov    0x18(%rsp),%rdi
 32039a1:	4c 89 e6             	mov    %r12,%rsi
 32039a4:	31 d2                	xor    %edx,%edx
 32039a6:	e8 75 19 04 00       	call   3245320 <VideoCore::TextureCache::FindImage(VideoCore::TextureCache::ImageDesc&, bool)>
 32039ab:	41 89 87 d8 64 00 00 	mov    %eax,0x64d8(%r15)
 32039b2:	48 8b 44 24 08       	mov    0x8(%rsp),%rax
 32bf834:	c7 84 24 00 03 00 00 	movl   $0x4,0x300(%rsp)
 32bf83b:	04 00 00 00
 32bf83f:	4c 89 74 24 18       	mov    %r14,0x18(%rsp)
 32bf844:	49 8b 46 08          	mov    0x8(%r14),%rax
 32bf848:	48 8b a8 68 04 00 00 	mov    0x468(%rax),%rbp
 32bf84f:	4c 8d bd 18 da 01 00 	lea    0x1da18(%rbp),%r15
 32bf856:	4c 89 ff             	mov    %r15,%rdi
 32bf859:	48 89 de             	mov    %rbx,%rsi
 32bf848:	48 8b a8 68 04 00 00 	mov    0x468(%rax),%rbp
 32bf84f:	4c 8d bd 18 da 01 00 	lea    0x1da18(%rbp),%r15
 32bf856:	4c 89 ff             	mov    %r15,%rdi
 32bf859:	48 89 de             	mov    %rbx,%rsi
 32bf85c:	31 d2                	xor    %edx,%edx
 32bf85e:	e8 bd 5a f8 ff       	call   3245320 <VideoCore::TextureCache::FindImage(VideoCore::TextureCache::ImageDesc&, bool)>
 32bf863:	89 44 24 14          	mov    %eax,0x14(%rsp)
 32bf867:	4c 8d a5 b8 05 02 00 	lea    0x205b8(%rbp),%r12
