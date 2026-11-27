// Diagnostic only: blocking readbacks deliberately alter submission boundaries.
// No guest memory writes, cache invalidations, shader changes or acceptance tolerance.
static void T603Image(const Instance& instance, Scheduler& scheduler, VideoCore::Image& image,const char* phase) {
 if(!T235Trace::current)return;
 const auto& ci=image.backing->image.image_ci;
 if(ci.samples!=vk::SampleCountFlagBits::e1){std::fprintf(stderr,"T603_SKIP op=%u reason=multisample\n",T235Trace::current);return;}
 for(auto aspect:{vk::ImageAspectFlagBits::eColor,vk::ImageAspectFlagBits::eDepth,vk::ImageAspectFlagBits::eStencil}) {
 if(!(image.aspect_mask&aspect))continue;
 auto extent=ci.extent; // mip zero, every layer; remaining mips explicitly unobserved
 uint64_t capacity=uint64_t(extent.width)*extent.height*extent.depth*ci.arrayLayers*16;
 if(capacity>256*1024*1024){std::fprintf(stderr,"T603_SKIP op=%u reason=size\n",T235Trace::current);continue;}
 VideoCore::Buffer dst(instance,scheduler,VideoCore::MemoryUsage::Download,0,VideoCore::AllFlags,capacity);
 vk::BufferImageCopy copy{.imageSubresource={aspect,0,0,ci.arrayLayers},.imageExtent=extent};
 auto saved=image.backing->state;
 auto subs=image.backing->subresource_states;
 if(saved.layout==vk::ImageLayout::eUndefined || std::ranges::any_of(subs,[](auto& x){return x.layout==vk::ImageLayout::eUndefined;})){std::fprintf(stderr,"T603_SKIP op=%u reason=undefined_layout address=%llx\n",T235Trace::current,(unsigned long long)image.info.guest_address);continue;}
 image.Download(std::span<const vk::BufferImageCopy>(&copy,1),dst.Handle(),0,capacity);
 auto restore=[&](auto state, std::optional<VideoCore::SubresourceRange> range){
 auto barriers=image.GetBarriers(state.layout,state.access_mask,state.pl_stage,range);
 scheduler.CommandBuffer().pipelineBarrier2(vk::DependencyInfo{.imageMemoryBarrierCount=unsigned(barriers.size()),.pImageMemoryBarriers=barriers.data()});
 };
 if(subs.empty())restore(saved,{});else {
 for(unsigned mip=0;mip<image.info.resources.levels;++mip)for(unsigned layer=0;layer<image.info.resources.layers;++layer)
 restore(subs[mip*image.info.resources.layers+layer],VideoCore::SubresourceRange{{mip,layer},{1,1}});
 image.backing->state=saved;image.backing->subresource_states=subs;
 }
 scheduler.Finish();
 // Download memory on lavapipe is coherent; fail closed on another implementation.
 if(!dst.is_coherent)std::abort();
 unsigned bits=aspect==vk::ImageAspectFlagBits::eStencil?8:aspect==vk::ImageAspectFlagBits::eDepth?32:image.info.num_bits;
 uint64_t bytes=uint64_t(extent.width)*extent.height*extent.depth*ci.arrayLayers*bits/8;
 auto kind=std::string(phase)+"-image-"+std::to_string(image.info.guest_address)+"-aspect-"+std::to_string(unsigned(aspect));
 T235Trace::Blob(kind.c_str(),0,dst.mapped_data.data(),bytes);
 std::fprintf(stderr,"T603_IMAGE op=%u phase=%s address=%llx format=%u width=%u height=%u depth=%u layers=%u mips=%u aspect=%u bytes=%llu\n",T235Trace::current,phase,(unsigned long long)image.info.guest_address,unsigned(ci.format),extent.width,extent.height,extent.depth,ci.arrayLayers,ci.mipLevels,unsigned(aspect),(unsigned long long)bytes);
 }
}
static void T603Buffers(const Instance& instance,Scheduler& scheduler,const auto& infos){
 if(!T235Trace::current)return;
 scheduler.EndRendering();
 unsigned index=0;
 for(auto& info:infos){
 unsigned i=index++;
 if(!info.buffer||info.range==VK_WHOLE_SIZE||!info.range||info.range>64*1024*1024){std::fprintf(stderr,"T603_BUFFER_SKIP op=%u index=%u range=%llu\n",T235Trace::current,i,(unsigned long long)info.range);continue;}
 VideoCore::Buffer dst(instance,scheduler,VideoCore::MemoryUsage::Download,0,VideoCore::AllFlags,info.range);
 auto cb=scheduler.CommandBuffer();
 vk::MemoryBarrier b{.srcAccessMask=vk::AccessFlagBits::eMemoryWrite,.dstAccessMask=vk::AccessFlagBits::eTransferRead};
 cb.pipelineBarrier(vk::PipelineStageFlagBits::eAllCommands,vk::PipelineStageFlagBits::eTransfer,{},b,{},{});
 cb.copyBuffer(info.buffer,dst.Handle(),vk::BufferCopy{info.offset,0,info.range});
 scheduler.Finish();if(!dst.is_coherent)std::abort();
 auto kind="descriptor-"+std::to_string(i);T235Trace::Blob(kind.c_str(),0,dst.mapped_data.data(),info.range);
 }
}
