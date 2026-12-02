00000000031fdea0 <Vulkan::Rasterizer::Rasterizer(Vulkan::Instance const&, Vulkan::Scheduler&, AmdGpu::Liverpool*)>:
 31fdea0:	55                   	push   %rbp
 31fdea1:	41 57                	push   %r15
 31fdea3:	41 56                	push   %r14
 31fdea5:	41 55                	push   %r13
 31fdea7:	41 54                	push   %r12
 31fdea9:	53                   	push   %rbx
 31fdeaa:	48 83 ec 28          	sub    $0x28,%rsp
 31fdeae:	49 89 cd             	mov    %rcx,%r13
 31fdeb1:	48 89 fb             	mov    %rdi,%rbx
 31fdeb4:	48 89 37             	mov    %rsi,(%rdi)
 31fdeb7:	48 89 57 08          	mov    %rdx,0x8(%rdi)
 31fdebb:	4c 8d 77 10          	lea    0x10(%rdi),%r14
 31fdebf:	4c 89 f7             	mov    %r14,%rdi
 31fdec2:	48 89 de             	mov    %rbx,%rsi
 31fdec5:	e8 d6 a5 05 00       	call   32584a0 <VideoCore::PageManager::PageManager(Vulkan::Rasterizer*)>
 31fdeca:	4c 8d 7b 18          	lea    0x18(%rbx),%r15
 31fdece:	48 8b 33             	mov    (%rbx),%rsi
 31fded1:	48 8b 53 08          	mov    0x8(%rbx),%rdx
 31fded5:	4c 8d a3 10 08 00 00 	lea    0x810(%rbx),%r12
 31fdedc:	4c 89 ff             	mov    %r15,%rdi
 31fdedf:	4c 89 e9             	mov    %r13,%rcx
 31fdee2:	4d 89 e0             	mov    %r12,%r8
 31fdee5:	4d 89 f1             	mov    %r14,%r9
 31fdee8:	e8 e3 d9 f6 ff       	call   316b8d0 <VideoCore::BufferCache::BufferCache(Vulkan::Instance const&, Vulkan::Scheduler&, AmdGpu::Liverpool*, VideoCore::TextureCache&, VideoCore::PageManager&)>
 31fdeed:	48 8b 33             	mov    (%rbx),%rsi
 31fdef0:	48 8b 53 08          	mov    0x8(%rbx),%rdx
 31fdef4:	4c 89 e7             	mov    %r12,%rdi
 31fdef7:	4c 89 e9             	mov    %r13,%rcx
 31fdefa:	4d 89 f8             	mov    %r15,%r8
 31fdefd:	4d 89 f1             	mov    %r14,%r9
 31fdf00:	4c 89 7c 24 10       	mov    %r15,0x10(%rsp)
 31fdf05:	e8 76 15 04 00       	call   323f480 <VideoCore::TextureCache::TextureCache(Vulkan::Instance const&, Vulkan::Scheduler&, AmdGpu::Liverpool*, VideoCore::BufferCache&, VideoCore::PageManager&)>
 31fdf0a:	4c 89 ab 60 34 00 00 	mov    %r13,0x3460(%rbx)
 31fdf11:	4c 8b 2d 28 99 30 01 	mov    0x1309928(%rip),%r13        # 4507840 <Common::Singleton<Core::MemoryManager>::m_instance>
 31fdf18:	4d 85 ed             	test   %r13,%r13
 31fdf1b:	75 44                	jne    31fdf61 <Vulkan::Rasterizer::Rasterizer(Vulkan::Instance const&, Vulkan::Scheduler&, AmdGpu::Liverpool*)+0xc1>
 31fdf1d:	bf 88 01 00 00       	mov    $0x188,%edi
 31fdf22:	e8 19 cd 5b ff       	call   27bac40 <_Znwm$plt>
 31fdf27:	49 89 c5             	mov    %rax,%r13
 31fdf2a:	48 89 c7             	mov    %rax,%rdi
 31fdf2d:	e8 ce a3 e2 ff       	call   3028300 <Core::MemoryManager::MemoryManager()>
 31fdf32:	48 8b 2d 07 99 30 01 	mov    0x1309907(%rip),%rbp        # 4507840 <Common::Singleton<Core::MemoryManager>::m_instance>
 31fdf39:	4c 89 2d 00 99 30 01 	mov    %r13,0x1309900(%rip)        # 4507840 <Common::Singleton<Core::MemoryManager>::m_instance>
 31fdf40:	48 85 ed             	test   %rbp,%rbp
 31fdf43:	74 1c                	je     31fdf61 <Vulkan::Rasterizer::Rasterizer(Vulkan::Instance const&, Vulkan::Scheduler&, AmdGpu::Liverpool*)+0xc1>
 31fdf45:	48 89 ef             	mov    %rbp,%rdi
 31fdf48:	e8 23 ae e2 ff       	call   3028d70 <Core::MemoryManager::~MemoryManager()>
 31fdf4d:	be 88 01 00 00       	mov    $0x188,%esi
 31fdf52:	48 89 ef             	mov    %rbp,%rdi
 31fdf55:	e8 e6 cb 5b ff       	call   27bab40 <_ZdlPvm$plt>
 31fdf5a:	4c 8b 2d df 98 30 01 	mov    0x13098df(%rip),%r13        # 4507840 <Common::Singleton<Core::MemoryManager>::m_instance>
 31fdf61:	4c 89 ab 68 34 00 00 	mov    %r13,0x3468(%rbx)
 31fdf68:	48 8d 83 78 34 00 00 	lea    0x3478(%rbx),%rax
 31fdf6f:	c5 f8 57 c0          	vxorps %xmm0,%xmm0,%xmm0
 31fdf73:	c5 f8 11 83 78 34 00 	vmovups %xmm0,0x3478(%rbx)
 31fdf7a:	00
 31fdf7b:	48 89 83 70 34 00 00 	mov    %rax,0x3470(%rbx)
 31fdf82:	c5 f8 57 c0          	vxorps %xmm0,%xmm0,%xmm0
 31fdf86:	c5 fc 11 83 88 34 00 	vmovups %ymm0,0x3488(%rbx)
 31fdf8d:	00
 31fdf8e:	c5 fc 11 83 a8 34 00 	vmovups %ymm0,0x34a8(%rbx)
 31fdf95:	00
 31fdf96:	c5 fc 11 83 c5 34 00 	vmovups %ymm0,0x34c5(%rbx)
 31fdf9d:	00
 31fdf9e:	4c 8d ab e8 34 00 00 	lea    0x34e8(%rbx),%r13
 31fdfa5:	48 8b 33             	mov    (%rbx),%rsi
 31fdfa8:	48 8b 53 08          	mov    0x8(%rbx),%rdx
 31fdfac:	48 8b 8b 60 34 00 00 	mov    0x3460(%rbx),%rcx
 31fdfb3:	4c 89 ef             	mov    %r13,%rdi
 31fdfb6:	c5 f8 77             	vzeroupper
 31fdfb9:	e8 a2 17 fd ff       	call   31cf760 <Vulkan::PipelineCache::PipelineCache(Vulkan::Instance const&, Vulkan::Scheduler&, AmdGpu::Liverpool*)>
 31fdfbe:	48 8d bb 88 3f 00 00 	lea    0x3f88(%rbx),%rdi
 31fdfc5:	e8 16 78 00 00       	call   32057e0 <std::__1::array<std::__1::pair<Common::SlotId, VideoCore::TextureCache::ImageDesc>, 8ul>::array()>
 31fdfca:	c7 83 88 4d 00 00 ff 	movl   $0xffffffff,0x4d88(%rbx)
 31fdfd1:	ff ff ff
 31fdfd4:	c5 f8 57 c0          	vxorps %xmm0,%xmm0,%xmm0
 31fdfd8:	c5 fc 11 83 90 4d 00 	vmovups %ymm0,0x4d90(%rbx)
 31fdfdf:	00
 31fdfe0:	c5 fc 11 83 b0 4d 00 	vmovups %ymm0,0x4db0(%rbx)
 31fdfe7:	00
 31fdfe8:	c5 fc 11 83 d0 4d 00 	vmovups %ymm0,0x4dd0(%rbx)
 31fdfef:	00
 31fdff0:	c5 fc 11 83 f0 4d 00 	vmovups %ymm0,0x4df0(%rbx)
 31fdff7:	00
 31fdff8:	c5 fc 11 83 10 4e 00 	vmovups %ymm0,0x4e10(%rbx)
 31fdfff:	00
 31fe000:	c5 fc 11 83 30 4e 00 	vmovups %ymm0,0x4e30(%rbx)
 31fe007:	00
 31fe008:	c5 fc 11 83 50 4e 00 	vmovups %ymm0,0x4e50(%rbx)
 31fe00f:	00
 31fe010:	c5 fc 11 83 70 4e 00 	vmovups %ymm0,0x4e70(%rbx)
 31fe017:	00
 31fe018:	c5 fc 11 83 90 4e 00 	vmovups %ymm0,0x4e90(%rbx)
 31fe01f:	00
 31fe020:	c5 fc 11 83 b0 4e 00 	vmovups %ymm0,0x4eb0(%rbx)
 31fe027:	00
 31fe028:	c5 fc 11 83 d0 4e 00 	vmovups %ymm0,0x4ed0(%rbx)
 31fe02f:	00
 31fe030:	c5 fc 11 83 f0 4e 00 	vmovups %ymm0,0x4ef0(%rbx)
