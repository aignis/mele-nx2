// SPDX-License-Identifier: GPL-3.0-or-later
// Same VMA image readback as T5's inspect_image, restricted to existing image.
#include <cstdio>
#include <fstream>
#include <stdexcept>
#include <nlohmann/json.hpp>
#include "video_core/renderer_vulkan/vk_instance.h"
#include "video_core/renderer_vulkan/vk_scheduler.h"
#include "video_core/texture_cache/image.h"
#include <vk_mem_alloc.h>
void native_readback(VideoCore::Image& image){
 if(image.info.num_bits!=32 || image.info.num_samples!=1)throw std::runtime_error("native readback requires32bit single sample");
 auto& scheduler=*image.scheduler;auto width=image.info.size.width,height=image.info.size.height;size_t bytes=size_t(width)*height*4;
 VkBufferCreateInfo bi{.sType=VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,.size=bytes,.usage=VK_BUFFER_USAGE_TRANSFER_DST_BIT,.sharingMode=VK_SHARING_MODE_EXCLUSIVE};
 VmaAllocationCreateInfo ai{.flags=VMA_ALLOCATION_CREATE_HOST_ACCESS_RANDOM_BIT|VMA_ALLOCATION_CREATE_MAPPED_BIT,.usage=VMA_MEMORY_USAGE_AUTO_PREFER_HOST};
 VkBuffer buffer{};VmaAllocation allocation{};VmaAllocationInfo mapped{};auto allocator=image.instance->GetAllocator();
 if(vmaCreateBuffer(allocator,&bi,&ai,&buffer,&allocation,&mapped)!=VK_SUCCESS)throw std::runtime_error("native readback allocation");
 scheduler.EndRendering();auto cmd=scheduler.CommandBuffer();image.Transit(vk::ImageLayout::eTransferSrcOptimal,vk::AccessFlagBits2::eTransferRead,{},cmd);
 vk::BufferImageCopy copy{.imageSubresource={vk::ImageAspectFlagBits::eColor,0,0,1},.imageExtent={width,height,1}};
 cmd.copyImageToBuffer(image.GetImage(),vk::ImageLayout::eTransferSrcOptimal,vk::Buffer(buffer),copy);
 vk::BufferMemoryBarrier2 barrier{.srcStageMask=vk::PipelineStageFlagBits2::eTransfer,.srcAccessMask=vk::AccessFlagBits2::eTransferWrite,.dstStageMask=vk::PipelineStageFlagBits2::eHost,.dstAccessMask=vk::AccessFlagBits2::eHostRead,.buffer=vk::Buffer(buffer),.offset=0,.size=bytes};
 cmd.pipelineBarrier2(vk::DependencyInfo{.bufferMemoryBarrierCount=1,.pBufferMemoryBarriers=&barrier});scheduler.Finish();
 if(vmaInvalidateAllocation(allocator,allocation,0,bytes)!=VK_SUCCESS)throw std::runtime_error("native readback invalidate");
 {std::ofstream out("target.rgba",std::ios::binary);out.write(static_cast<const char*>(mapped.pMappedData),bytes);if(!out)throw std::runtime_error("native readback write");}
 {std::ofstream out("target.json");out<<nlohmann::json{{"width",width},{"height",height},{"format",int(image.info.pixel_format)},{"guest_address",image.info.guest_address},{"bytes",bytes}}.dump(2);}
 vmaDestroyBuffer(allocator,buffer,allocation);std::fprintf(stderr,"T8B_NATIVE readback complete bytes=%zu\n",bytes);
}
