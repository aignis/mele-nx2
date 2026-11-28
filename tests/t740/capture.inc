
// Diagnostic only: queued copies, retired by the existing scheduler tick. No Finish/Wait.
static u32 t740_pass=0;const u32 pass=t740_pass++;
auto snapshot=[&](const char* phase){
 if(pass>=10)return;

 for(u32 ix=0;ix<cs.buffers.size();++ix){
  const auto& resource=cs.buffers[ix];if(resource.IsSpecial())continue;
  const auto& [bid,sharp,size]=buffer_bindings[ix];if(!bid||!size||size>64*1024*1024)continue;
  const auto info=buffer_infos[ix];if(!info.buffer||info.range<size)continue;
  const auto offset=info.offset+info.range-size;
  const auto stem=fmt::format("t740-{:02}-{}-b{}-{:x}",pass,phase,ix,sharp.base_address);
  if(std::string_view(phase)=="pre"){FILE* f=std::fopen((stem+".guest").c_str(),"wb");std::fwrite(T8::GuestToHost(sharp.base_address,size),1,size,f);std::fclose(f);}
  FILE* m=std::fopen((stem+".txt").c_str(),"w");std::fprintf(m,"pass=%u phase=%s shader=%llx guest=%llx bytes=%llu written=%u\n",pass,phase,(unsigned long long)cs.pgm_hash,(unsigned long long)sharp.base_address,(unsigned long long)size,unsigned(resource.is_written));std::fclose(m);
  VkBufferCreateInfo bi{.sType=VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,.size=size,.usage=VK_BUFFER_USAGE_TRANSFER_DST_BIT,.sharingMode=VK_SHARING_MODE_EXCLUSIVE};VmaAllocationCreateInfo ai{.flags=VMA_ALLOCATION_CREATE_HOST_ACCESS_RANDOM_BIT|VMA_ALLOCATION_CREATE_MAPPED_BIT,.usage=VMA_MEMORY_USAGE_AUTO_PREFER_HOST};VkBuffer buffer{};VmaAllocation allocation{};VmaAllocationInfo mapped{};auto allocator=instance.GetAllocator();if(vmaCreateBuffer(allocator,&bi,&ai,&buffer,&allocation,&mapped)!=VK_SUCCESS)throw std::runtime_error("T740 buffer allocation");
  vk::MemoryBarrier2 prior{.srcStageMask=vk::PipelineStageFlagBits2::eAllCommands,.srcAccessMask=vk::AccessFlagBits2::eMemoryWrite,.dstStageMask=vk::PipelineStageFlagBits2::eTransfer,.dstAccessMask=vk::AccessFlagBits2::eTransferRead};scheduler.CommandBuffer().pipelineBarrier2(vk::DependencyInfo{.memoryBarrierCount=1,.pMemoryBarriers=&prior});scheduler.CommandBuffer().copyBuffer(info.buffer,vk::Buffer(buffer),vk::BufferCopy{offset,0,size});
  vk::MemoryBarrier2 after{.srcStageMask=vk::PipelineStageFlagBits2::eTransfer,.srcAccessMask=vk::AccessFlagBits2::eTransferRead|vk::AccessFlagBits2::eTransferWrite,.dstStageMask=vk::PipelineStageFlagBits2::eAllCommands|vk::PipelineStageFlagBits2::eHost,.dstAccessMask=vk::AccessFlagBits2::eMemoryRead|vk::AccessFlagBits2::eMemoryWrite|vk::AccessFlagBits2::eHostRead};scheduler.CommandBuffer().pipelineBarrier2(vk::DependencyInfo{.memoryBarrierCount=1,.pMemoryBarriers=&after});
  scheduler.DeferOperation([=]{vmaInvalidateAllocation(allocator,allocation,0,size);FILE* f=std::fopen((stem+".gpu").c_str(),"wb");std::fwrite(mapped.pMappedData,1,size,f);std::fclose(f);vmaDestroyBuffer(allocator,buffer,allocation);});
 }
 for(u32 ix=0;ix<cs.images.size();++ix){
  const auto& resource=cs.images[ix];auto sharp=resource.GetSharp(cs);if(!sharp.Address())continue;
  VideoCore::TextureCache::ImageDesc desc(sharp,resource);auto id=texture_cache.FindImage(desc);auto& image=texture_cache.GetImage(id);
  const auto w=image.info.size.width,h=image.info.size.height,bits=image.info.num_bits;
  if(image.info.num_samples!=1 || image.info.resources.levels!=1 || bits%8 || bits>64)continue;
  const size_t bytes=size_t(w)*h*bits/8;if(bytes>64*1024*1024)continue;
  const auto stem=fmt::format("t740-{:02}-{}-i{}-{:x}",pass,phase,ix,sharp.Address());
  const auto guestbytes=image.info.guest_size;
  if(std::string_view(phase)=="pre"){
   FILE* f=std::fopen((stem+".guest").c_str(),"wb");std::fwrite(T8::GuestToHost(sharp.Address(),guestbytes),1,guestbytes,f);std::fclose(f);
  }
  FILE* meta=std::fopen((stem+".txt").c_str(),"w");std::fprintf(meta,"pass=%u phase=%s shader=%llx guest=%llx uid=%llu flags=%u w=%u h=%u bits=%u pitch=%u tile=%u format=%u written=%u\n",pass,phase,(unsigned long long)cs.pgm_hash,(unsigned long long)sharp.Address(),(unsigned long long)image.image_uid,unsigned(image.flags),w,h,bits,image.info.pitch,unsigned(image.info.tile_mode),unsigned(image.info.pixel_format),unsigned(resource.is_written));std::fclose(meta);
  VkBufferCreateInfo bi{.sType=VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,.size=bytes,.usage=VK_BUFFER_USAGE_TRANSFER_DST_BIT,.sharingMode=VK_SHARING_MODE_EXCLUSIVE};VmaAllocationCreateInfo ai{.flags=VMA_ALLOCATION_CREATE_HOST_ACCESS_RANDOM_BIT|VMA_ALLOCATION_CREATE_MAPPED_BIT,.usage=VMA_MEMORY_USAGE_AUTO_PREFER_HOST};VkBuffer buffer{};VmaAllocation allocation{};VmaAllocationInfo mapped{};auto allocator=instance.GetAllocator();if(vmaCreateBuffer(allocator,&bi,&ai,&buffer,&allocation,&mapped)!=VK_SUCCESS)throw std::runtime_error("T740 allocation");
  const auto old=image.backing->state;image.Transit(vk::ImageLayout::eTransferSrcOptimal,vk::AccessFlagBits2::eTransferRead,{},scheduler.CommandBuffer());
  vk::BufferImageCopy cp{.imageSubresource={vk::ImageAspectFlagBits::eColor,0,0,1},.imageExtent={w,h,1}};scheduler.CommandBuffer().copyImageToBuffer(image.GetImage(),vk::ImageLayout::eTransferSrcOptimal,vk::Buffer(buffer),cp);
  vk::BufferMemoryBarrier2 mb{.srcStageMask=vk::PipelineStageFlagBits2::eTransfer,.srcAccessMask=vk::AccessFlagBits2::eTransferWrite,.dstStageMask=vk::PipelineStageFlagBits2::eHost,.dstAccessMask=vk::AccessFlagBits2::eHostRead,.buffer=vk::Buffer(buffer),.size=bytes};scheduler.CommandBuffer().pipelineBarrier2(vk::DependencyInfo{.bufferMemoryBarrierCount=1,.pBufferMemoryBarriers=&mb});
  image.Transit(old.layout,old.access_mask,{},scheduler.CommandBuffer());
  scheduler.DeferOperation([=]{vmaInvalidateAllocation(allocator,allocation,0,bytes);FILE* f=std::fopen((stem+".gpu").c_str(),"wb");std::fwrite(mapped.pMappedData,1,bytes,f);std::fclose(f);vmaDestroyBuffer(allocator,buffer,allocation);});
 }
};
