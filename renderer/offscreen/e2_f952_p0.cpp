// SPDX-License-Identifier: GPL-2.0-or-later
#include "f952_compute_memory.h"
#include "f952_compute_validation.h"
#include "video_core/amdgpu/resource.h"
#include "video_core/renderer_vulkan/vk_instance.h"
#include "video_core/renderer_vulkan/vk_scheduler.h"
#include "video_core/texture_cache/blit_helper.h"
#include "video_core/texture_cache/image.h"
#include "f952_linear_readback.h"
#include <vk_mem_alloc.h>
#include <png.h>
#include <cstdio>
#include <cstring>
#include <cstdlib>
#include <stdexcept>
#include <vector>
int main(int argc, char** argv) {
 try {
  if (argc != 2) return 2;
  Vulkan::Instance instance(false, false);
  Vulkan::Scheduler scheduler(instance);
  auto props=instance.GetPhysicalDevice().getProperties();
  printf("DEVICE %s api=%u driver=%u subgroup=%u subgroup64=%u\n",props.deviceName.data(),props.apiVersion,props.driverVersion,instance.SubgroupSize(),unsigned(instance.IsSubgroupSize64Supported()));
  VideoCore::BlitHelper blit(instance,scheduler);
  Common::SlotVector<VideoCore::ImageView> views;
  VideoCore::ImageInfo info{};
  info.pixel_format=vk::Format::eR8G8B8A8Unorm; info.type=AmdGpu::ImageType::Color2D;
  info.resources={1,1}; info.size={64,64,1}; info.num_bits=32; info.num_samples=1;
  info.pitch=64; info.guest_address=0x100000; info.guest_size=64*64*4;
  VideoCore::Image image(instance,scheduler,blit,views,info);
  printf("IMAGE 64x64 rgba8 unorm pitch=64 guest=0x100000 bytes=16384 mip=1 layer=1 sample=1 tiled=0 backing_tiling=%u usage=%x\n",unsigned(image.backing->image.image_ci.tiling),unsigned(VkImageUsageFlags(image.usage_flags)));
  VkBufferCreateInfo bci{VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO}; bci.size=16384; bci.usage=VK_BUFFER_USAGE_TRANSFER_DST_BIT;
  VmaAllocationCreateInfo aci{}; aci.usage=VMA_MEMORY_USAGE_AUTO; aci.flags=VMA_ALLOCATION_CREATE_HOST_ACCESS_RANDOM_BIT|VMA_ALLOCATION_CREATE_MAPPED_BIT; aci.requiredFlags=VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_COHERENT_BIT;
  VkBuffer b{}; VmaAllocation allocation{}; VmaAllocationInfo ai{};
  if (vmaCreateBuffer(instance.GetAllocator(),&bci,&aci,&b,&allocation,&ai)!=VK_SUCCESS) throw std::runtime_error("staging allocation");
  struct Release { VmaAllocator a; VkBuffer b; VmaAllocation m; ~Release(){vmaDestroyBuffer(a,b,m);} } release{instance.GetAllocator(),b,allocation};
  VkMemoryPropertyFlags mem{}; vmaGetAllocationMemoryProperties(instance.GetAllocator(),allocation,&mem);
  printf("STAGING memory_flags=0x%x mapped=%u\n",mem,unsigned(ai.pMappedData!=nullptr));
  std::memset(ai.pMappedData, 0xA5, 16384);
  vk::ClearValue clear{}; clear.color=vk::ClearColorValue(std::array<float,4>{1.0f,0.0f,0.0f,1.0f});
  if (std::getenv("E2_P0_GPU_NEGATIVE")) clear.color=vk::ClearColorValue(std::array<float,4>{0.0f,1.0f,0.0f,1.0f});
  image.Clear(clear,{});
  auto result=E3::ReadLinearRgba8(scheduler,image,{vk::Buffer(b),std::span<u8>((u8*)ai.pMappedData,16384),vk::MemoryPropertyFlags(mem)});
  if (std::getenv("E2_P0_NEGATIVE")) result[0]^=1;
  size_t differences=0; const u8 expected[4]={255,0,0,255}; for(size_t i=0;i<result.size();i++) differences+=result[i]!=expected[i%4];
  printf("COMPARE bytes=%zu differences=%zu\n",result.size(),differences);
  if(differences) return 4;
  png_image png{}; png.version=PNG_IMAGE_VERSION; png.width=64; png.height=64; png.format=PNG_FORMAT_RGBA;
  if(!png_image_write_to_file(&png,argv[1],0,result.data(),0,nullptr)) throw std::runtime_error(png.message);
  puts("P0_PASS"); return 0;
 } catch(const std::exception& e){fprintf(stderr,"P0_FAIL %s\n",e.what());return 1;}
}
