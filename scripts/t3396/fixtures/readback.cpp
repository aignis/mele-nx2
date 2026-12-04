// SPDX-License-Identifier: GPL-3.0-or-later
// Direct PNG of the actual GPU-formatted presentation image, not storage reinterpretation.
#include <cstdio>
#include <fstream>
#include <stdexcept>
#include <png.h>
#include <nlohmann/json.hpp>
#include "video_core/renderer_vulkan/vk_instance.h"
#include "video_core/renderer_vulkan/vk_scheduler.h"
#include <vk_mem_alloc.h>
void native_readback(const Vulkan::Instance& instance,Vulkan::Scheduler& scheduler,vk::Image image,vk::Format format,u32 width,u32 height,u64 guest,u64 guest_size,const char* phase){
 static unsigned serial=0;const auto prefix=std::string(phase)+"-"+std::to_string(serial++);size_t bytes=size_t(width)*height*4;
 if(format!=vk::Format::eB8G8R8A8Srgb && format!=vk::Format::eR8G8B8A8Srgb)throw std::runtime_error("PNG probe supports32-bit RGBA/BGRA");
 VkBufferCreateInfo bi{.sType=VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,.size=bytes,.usage=VK_BUFFER_USAGE_TRANSFER_DST_BIT,.sharingMode=VK_SHARING_MODE_EXCLUSIVE};VmaAllocationCreateInfo ai{.flags=VMA_ALLOCATION_CREATE_HOST_ACCESS_RANDOM_BIT|VMA_ALLOCATION_CREATE_MAPPED_BIT,.usage=VMA_MEMORY_USAGE_AUTO_PREFER_HOST};
 VkBuffer buffer{};VmaAllocation allocation{};VmaAllocationInfo mapped{};auto allocator=instance.GetAllocator();if(vmaCreateBuffer(allocator,&bi,&ai,&buffer,&allocation,&mapped)!=VK_SUCCESS)throw std::runtime_error("readback allocation");
 scheduler.EndRendering();auto cmd=scheduler.CommandBuffer();vk::BufferImageCopy copy{.imageSubresource={vk::ImageAspectFlagBits::eColor,0,0,1},.imageExtent={width,height,1}};cmd.copyImageToBuffer(image,vk::ImageLayout::eTransferSrcOptimal,vk::Buffer(buffer),copy);
 vk::BufferMemoryBarrier2 barrier{.srcStageMask=vk::PipelineStageFlagBits2::eTransfer,.srcAccessMask=vk::AccessFlagBits2::eTransferWrite,.dstStageMask=vk::PipelineStageFlagBits2::eHost,.dstAccessMask=vk::AccessFlagBits2::eHostRead,.buffer=vk::Buffer(buffer),.offset=0,.size=bytes};cmd.pipelineBarrier2(vk::DependencyInfo{.bufferMemoryBarrierCount=1,.pBufferMemoryBarriers=&barrier});scheduler.Finish();
 if(vmaInvalidateAllocation(allocator,allocation,0,bytes)!=VK_SUCCESS)throw std::runtime_error("readback invalidate");
 png_image png{};png.version=PNG_IMAGE_VERSION;png.width=width;png.height=height;png.format=format==vk::Format::eB8G8R8A8Srgb?PNG_FORMAT_BGRA:PNG_FORMAT_RGBA;
 if(!png_image_write_to_file(&png,(prefix+".png").c_str(),0,mapped.pMappedData,0,nullptr))throw std::runtime_error(png.message);png_image_free(&png);
 {std::ofstream f(prefix+".rgba",std::ios::binary);f.write(static_cast<const char*>(mapped.pMappedData),bytes);}
 {std::ofstream f(prefix+".json");f<<nlohmann::json{{"width",width},{"height",height},{"format",int(format)},{"guest",guest},{"guest_size",guest_size},{"bytes",bytes}}.dump(2);}
 vmaDestroyBuffer(allocator,buffer,allocation);std::fprintf(stderr,"T8B_NATIVE PNG=%s format=%d GPU_FORMATTED=1\n",(prefix+".png").c_str(),int(format));
}
