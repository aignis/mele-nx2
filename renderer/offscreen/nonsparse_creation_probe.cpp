// SPDX-License-Identifier: GPL-2.0-or-later
// Allocation/BDA/table initialization microprobe. Not BufferCache or guest shader execution.
#include "video_core/buffer_cache/buffer_cache.h"
#include "guest_memory.h"
#include <vk_mem_alloc.h>
#include <array>
#include <cstdio>
#include <cstring>
#include <stdexcept>
#include <vector>
static void check(vk::Result r,const char* label){if(r!=vk::Result::eSuccess)throw std::runtime_error(label);}
struct AllocatorOwner {VmaAllocator value{};~AllocatorOwner(){if(value)vmaDestroyAllocator(value);}};
int main(){
 setvbuf(stdout,nullptr,_IONBF,0);
 try{
  constexpr uint64_t PageBits=VideoCore::BufferCache::CACHING_PAGEBITS,Pages=VideoCore::BufferCache::CACHING_NUMPAGES,DomainEnd=Pages<<PageBits;
  static_assert(DomainEnd==(1ull<<32));
  constexpr uint64_t TableBytes=VideoCore::BufferCache::BDA_PAGETABLE_SIZE,FaultBytes=Pages/8,DownloadSlotsBytes=8*1024*8,DataBytes=16384;
  auto valid=[=](uint64_t a,uint64_t n){return n&&a<DomainEnd&&n<=DomainEnd-a;};
  if(!valid(DomainEnd-4,4)||valid(DomainEnd,4)||valid(UINT64_MAX-1,4)||valid(0,0))throw std::runtime_error("domain bounds");
  printf("NONSPARSE_CREATION_BEGIN build=E3-F952-CREATE-v2 domain_bits=32 page_bits=14 table=%llu faults=%llu fault_download=%llu data=%llu gpu_guest_dispatch=0\n",TableBytes,FaultBytes,DownloadSlotsBytes,DataBytes);
  vk::detail::DynamicLoader loader;auto get=loader.getProcAddress<PFN_vkGetInstanceProcAddr>("vkGetInstanceProcAddr");
  VULKAN_HPP_DEFAULT_DISPATCHER.init(get);
  const vk::ApplicationInfo app{.pApplicationName="E3 f952 normal buffers",.apiVersion=VK_API_VERSION_1_3};
  auto made_instance=vk::createInstanceUnique({.pApplicationInfo=&app});check(made_instance.result,"instance");auto instance=std::move(made_instance.value);
  VULKAN_HPP_DEFAULT_DISPATCHER.init(*instance);
  auto physicals=instance->enumeratePhysicalDevices();check(physicals.result,"devices");if(physicals.value.empty())throw std::runtime_error("no device");auto physical=physicals.value[0];
  auto chain=physical.getFeatures2<vk::PhysicalDeviceFeatures2,vk::PhysicalDeviceVulkan12Features>();
  if(!chain.get<vk::PhysicalDeviceVulkan12Features>().bufferDeviceAddress)throw std::runtime_error("BDA missing");
  const auto properties=physical.getProperties();printf("DEVICE name=%s sparseBinding=%u sparseResidencyBuffer=%u BDA=1 sparse_requested=0\n",properties.deviceName.data(),chain.get<vk::PhysicalDeviceFeatures2>().features.sparseBinding,chain.get<vk::PhysicalDeviceFeatures2>().features.sparseResidencyBuffer);
  const auto families=physical.getQueueFamilyProperties();uint32_t family=UINT32_MAX;
  for(uint32_t i=0;i<families.size();++i)if(families[i].queueFlags&vk::QueueFlagBits::eGraphics){family=i;break;}
  if(family==UINT32_MAX)throw std::runtime_error("no graphics queue");float priority=1;
  const vk::DeviceQueueCreateInfo q{.queueFamilyIndex=family,.queueCount=1,.pQueuePriorities=&priority};
  const vk::PhysicalDeviceVulkan12Features f12{.bufferDeviceAddress=VK_TRUE};
  auto made_device=physical.createDeviceUnique({.pNext=&f12,.queueCreateInfoCount=1,.pQueueCreateInfos=&q});check(made_device.result,"device");auto device=std::move(made_device.value);
  VULKAN_HPP_DEFAULT_DISPATCHER.init(*device);auto queue=device->getQueue(family,0);
  const VmaVulkanFunctions functions{.vkGetInstanceProcAddr=get,.vkGetDeviceProcAddr=VULKAN_HPP_DEFAULT_DISPATCHER.vkGetDeviceProcAddr};
  const VmaAllocatorCreateInfo aci{.flags=VMA_ALLOCATOR_CREATE_BUFFER_DEVICE_ADDRESS_BIT,.physicalDevice=physical,.device=*device,.pVulkanFunctions=&functions,.instance=*instance,.vulkanApiVersion=VK_API_VERSION_1_3};
  AllocatorOwner owner;VmaAllocator& allocator=owner.value;if(vmaCreateAllocator(&aci,&allocator)!=VK_SUCCESS)throw std::runtime_error("VMA allocator");
  {
   using namespace VideoCore;
   Me1::GuestMemory guest;auto backing=std::make_shared<std::vector<uint8_t>>(DataBytes);
   for(size_t i=0;i<backing->size();++i)(*backing)[i]=uint8_t((i*37+11)^(i>>8));
   guest.Map(0x10000,backing);if(reinterpret_cast<uintptr_t>(backing->data())==0x10000)throw std::runtime_error("identity source");
   UniqueBuffer table(*device,allocator),faults(*device,allocator),fault_download(*device,allocator),data(*device,allocator),readback(*device,allocator),upload(*device,allocator);
   VmaAllocationInfo ti{},fi{},di{},bi{},ri{},ui{};
   const auto usage=vk::BufferUsageFlagBits::eStorageBuffer|vk::BufferUsageFlagBits::eTransferSrc|vk::BufferUsageFlagBits::eTransferDst;
   table.Create({.size=TableBytes,.usage=usage},MemoryUsage::DeviceLocal,&ti);
   faults.Create({.size=FaultBytes,.usage=usage},MemoryUsage::DeviceLocal,&fi);
   fault_download.Create({.size=DownloadSlotsBytes,.usage=usage},MemoryUsage::Download,&di);
   data.Create({.size=DataBytes,.usage=usage|vk::BufferUsageFlagBits::eShaderDeviceAddress},MemoryUsage::DeviceLocal,&bi);
   upload.Create({.size=DataBytes,.usage=usage},MemoryUsage::Upload,&ui);
   if(!ui.pMappedData||!guest.Read(0x10000,ui.pMappedData,DataBytes))throw std::runtime_error("guest upload");
   if(vmaFlushAllocation(allocator,upload.allocation,0,VK_WHOLE_SIZE)!=VK_SUCCESS)throw std::runtime_error("flush upload");
   const uint64_t TotalRead=TableBytes+FaultBytes+DownloadSlotsBytes+DataBytes;
   readback.Create({.size=TotalRead,.usage=usage},MemoryUsage::Download,&ri);
   if(!data.bda_addr||!ri.pMappedData)throw std::runtime_error("BDA or readback absent");
   printf("ALLOCATIONS bytes=%llu bda=0x%llx table_entry_guest=0x10000 page=4 retained_until_fence=1\n",ti.size+fi.size+di.size+bi.size+ri.size+ui.size,(unsigned long long)data.bda_addr);
   auto pool_made=device->createCommandPoolUnique({.queueFamilyIndex=family});check(pool_made.result,"pool");auto pool=std::move(pool_made.value);
   auto cmds=device->allocateCommandBuffersUnique({.commandPool=*pool,.level=vk::CommandBufferLevel::ePrimary,.commandBufferCount=1});check(cmds.result,"command buffer");auto& cmd=cmds.value[0];
   check(cmd->begin({.flags=vk::CommandBufferUsageFlagBits::eOneTimeSubmit}),"begin");
   const vk::MemoryBarrier upload_barrier{.srcAccessMask=vk::AccessFlagBits::eHostWrite,.dstAccessMask=vk::AccessFlagBits::eTransferRead};
   cmd->pipelineBarrier(vk::PipelineStageFlagBits::eHost,vk::PipelineStageFlagBits::eTransfer,{},upload_barrier,{},{});
   cmd->fillBuffer(table.buffer,0,TableBytes,0);cmd->fillBuffer(faults.buffer,0,FaultBytes,0);cmd->fillBuffer(fault_download.buffer,0,DownloadSlotsBytes,0);cmd->fillBuffer(data.buffer,0,DataBytes,0xcdcdcdcd);
   const vk::MemoryBarrier fill_to_update{.srcAccessMask=vk::AccessFlagBits::eTransferWrite,.dstAccessMask=vk::AccessFlagBits::eTransferWrite};
   cmd->pipelineBarrier(vk::PipelineStageFlagBits::eTransfer,vk::PipelineStageFlagBits::eTransfer,{},fill_to_update,{},{});
   cmd->updateBuffer(table.buffer,4*8,sizeof(data.bda_addr),&data.bda_addr);
   const vk::BufferCopy upload_copy{.srcOffset=0,.dstOffset=0,.size=DataBytes};
   if(!std::getenv("ME1_SKIP_NORMAL_UPLOAD"))cmd->copyBuffer(upload.buffer,data.buffer,upload_copy);
   const vk::MemoryBarrier pre{.srcAccessMask=vk::AccessFlagBits::eTransferWrite,.dstAccessMask=vk::AccessFlagBits::eTransferRead};
   cmd->pipelineBarrier(vk::PipelineStageFlagBits::eTransfer,vk::PipelineStageFlagBits::eTransfer,{},pre,{},{});
   const vk::BufferCopy tc{.srcOffset=0,.dstOffset=0,.size=TableBytes},fc{.srcOffset=0,.dstOffset=TableBytes,.size=FaultBytes},dc{.srcOffset=0,.dstOffset=TableBytes+FaultBytes,.size=DownloadSlotsBytes},bc{.srcOffset=0,.dstOffset=TableBytes+FaultBytes+DownloadSlotsBytes,.size=DataBytes};
   cmd->copyBuffer(table.buffer,readback.buffer,tc);cmd->copyBuffer(faults.buffer,readback.buffer,fc);cmd->copyBuffer(fault_download.buffer,readback.buffer,dc);cmd->copyBuffer(data.buffer,readback.buffer,bc);
   const vk::MemoryBarrier post{.srcAccessMask=vk::AccessFlagBits::eTransferWrite,.dstAccessMask=vk::AccessFlagBits::eHostRead};
   cmd->pipelineBarrier(vk::PipelineStageFlagBits::eTransfer,vk::PipelineStageFlagBits::eHost,{},post,{},{});check(cmd->end(),"end");
   auto fence_made=device->createFenceUnique({});check(fence_made.result,"fence");auto fence=std::move(fence_made.value);const vk::CommandBuffer handle=*cmd;
   const vk::SubmitInfo submit{.commandBufferCount=1,.pCommandBuffers=&handle};check(queue.submit(submit,*fence),"submit");check(device->waitForFences(*fence,VK_TRUE,UINT64_MAX),"wait");
   if(vmaInvalidateAllocation(allocator,readback.allocation,0,VK_WHOLE_SIZE)!=VK_SUCCESS)throw std::runtime_error("invalidate");
   auto* bytes=static_cast<uint8_t*>(ri.pMappedData);
   for(uint64_t i=0;i<TableBytes/8;++i){uint64_t got{};memcpy(&got,bytes+i*8,8);if(got!=(i==4?data.bda_addr:0))throw std::runtime_error("table initial state");}
   for(uint64_t i=0;i<FaultBytes;++i)if(bytes[TableBytes+i])throw std::runtime_error("fault init");
   for(uint64_t i=0;i<DownloadSlotsBytes;++i)if(bytes[TableBytes+FaultBytes+i])throw std::runtime_error("fault ring init");
   if(memcmp(bytes+TableBytes+FaultBytes+DownloadSlotsBytes,backing->data(),DataBytes))throw std::runtime_error("buffer transfer");
   puts("NONSPARSE_CREATION_PASS normal_buffers=6 table_zero_and_entry=1 faults_zero=1 transfer_bytes=2211840 nonidentity_upload=1 fault_ring_zero=1 BDA_obtained=1 BDA_shader_dereference=0 domain_cpu_negatives=3 GC=0 async_download=0");
  }
  return 0;
 }catch(const std::exception& e){printf("NONSPARSE_CREATION_FAIL %s\n",e.what());return 1;}
}
