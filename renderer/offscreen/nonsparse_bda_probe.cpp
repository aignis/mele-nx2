// SPDX-License-Identifier: GPL-2.0-or-later
// Functional BDA microprobe. Synthetic contract shader, not a guest GCN dispatch.
#include "video_core/buffer_cache/buffer_cache.h"
#include "guest_memory.h"
#include "probe_validation.h"
#include <vk_mem_alloc.h>
#include "bda_probe_spv.h"
#ifdef __SWITCH__
#define u128 libnx_u128
#include <switch.h>
#undef u128
extern "C" VKAPI_ATTR PFN_vkVoidFunction VKAPI_CALL vkGetInstanceProcAddr(VkInstance,const char*);
#endif
#include <array>
#include <cstdio>
#include <cstring>
#include <stdexcept>
#include <vector>
static void check(vk::Result r,const char* label){if(r!=vk::Result::eSuccess)throw std::runtime_error(label);}
struct AllocatorOwner {VmaAllocator value{};~AllocatorOwner(){if(value)vmaDestroyAllocator(value);}};
int main(){
#ifdef __SWITCH__
 fsdevMountSdmc();
 if(!freopen("sdmc:/ME1-BDA-F952.txt","w",stdout))return 3;
 if(!freopen("sdmc:/ME1-BDA-F952-driver.txt","w",stderr))return 3;
#endif
 setvbuf(stdout,nullptr,_IONBF,0);
 try{
  constexpr uint64_t PageBits=VideoCore::BufferCache::CACHING_PAGEBITS,Pages=VideoCore::BufferCache::CACHING_NUMPAGES,DomainEnd=Pages<<PageBits;
  static_assert(DomainEnd==(1ull<<32));
  constexpr uint64_t TableBytes=VideoCore::BufferCache::BDA_PAGETABLE_SIZE,FaultBytes=Pages/8,DownloadSlotsBytes=8*1024*8,DataBytes=32768;
  constexpr size_t Cases=9,ResultBytes=Cases*16;
  const std::array<uint64_t,Cases> addresses{0,16380,DomainEnd-16384,DomainEnd-4,DomainEnd,UINT64_MAX-3,16384,DomainEnd-2,1};
  auto valid=[=](uint64_t a,uint64_t n){return n&&a<DomainEnd&&n<=DomainEnd-a;};
  if(!valid(DomainEnd-4,4)||valid(DomainEnd,4)||valid(UINT64_MAX-1,4)||valid(0,0))throw std::runtime_error("domain bounds");
  printf("BDA_FUNCTION_BEGIN build=E3-F952-BDA-v4 domain_bits=32 page_bits=14 table=%llu faults=%llu fault_download=%llu data=%llu gpu_guest_dispatch=0\n",TableBytes,FaultBytes,DownloadSlotsBytes,DataBytes);
  #ifdef __SWITCH__
  PFN_vkGetInstanceProcAddr get=&vkGetInstanceProcAddr;
#else
  vk::detail::DynamicLoader loader;auto get=loader.getProcAddress<PFN_vkGetInstanceProcAddr>("vkGetInstanceProcAddr");
#endif
  VULKAN_HPP_DEFAULT_DISPATCHER.init(get);
  const bool validate_gpu=std::getenv("ME1_VALIDATE_GPU")!=nullptr;
  const char* validation_layer="VK_LAYER_KHRONOS_validation";const char* debug_extension=VK_EXT_DEBUG_UTILS_EXTENSION_NAME;
  const vk::ApplicationInfo app{.pApplicationName="E3 f952 normal buffers",.apiVersion=VK_API_VERSION_1_3};
  auto made_instance=vk::createInstanceUnique({.pApplicationInfo=&app,.enabledLayerCount=validate_gpu?1u:0u,.ppEnabledLayerNames=&validation_layer,.enabledExtensionCount=validate_gpu?1u:0u,.ppEnabledExtensionNames=&debug_extension});check(made_instance.result,"instance");auto instance=std::move(made_instance.value);
  VULKAN_HPP_DEFAULT_DISPATCHER.init(*instance);auto validation_messenger=E3CreateValidation(*instance,validate_gpu);
  auto physicals=instance->enumeratePhysicalDevices();check(physicals.result,"devices");if(physicals.value.empty())throw std::runtime_error("no device");auto physical=physicals.value[0];
  auto chain=physical.getFeatures2<vk::PhysicalDeviceFeatures2,vk::PhysicalDeviceVulkan12Features>();
  printf("BDA_FEATURE_GATE bufferDeviceAddress=%u shaderInt64=%u\n",chain.get<vk::PhysicalDeviceVulkan12Features>().bufferDeviceAddress,chain.get<vk::PhysicalDeviceFeatures2>().features.shaderInt64);
  if(!chain.get<vk::PhysicalDeviceVulkan12Features>().bufferDeviceAddress)throw std::runtime_error("bufferDeviceAddress unavailable");
  if(!chain.get<vk::PhysicalDeviceFeatures2>().features.shaderInt64)throw std::runtime_error("shaderInt64 unavailable");
  const auto properties=physical.getProperties();printf("DEVICE name=%s sparseBinding=%u sparseResidencyBuffer=%u BDA=1 sparse_requested=0\n",properties.deviceName.data(),chain.get<vk::PhysicalDeviceFeatures2>().features.sparseBinding,chain.get<vk::PhysicalDeviceFeatures2>().features.sparseResidencyBuffer);
  const auto families=physical.getQueueFamilyProperties();uint32_t family=UINT32_MAX;
  const auto required_queue=vk::QueueFlagBits::eGraphics|vk::QueueFlagBits::eCompute;
  for(uint32_t i=0;i<families.size();++i)if((families[i].queueFlags&required_queue)==required_queue){family=i;break;}
  if(family==UINT32_MAX)throw std::runtime_error("no graphics+compute queue");printf("QUEUE family=%u flags=0x%x\n",family,unsigned(families[family].queueFlags));float priority=1;
  const vk::DeviceQueueCreateInfo q{.queueFamilyIndex=family,.queueCount=1,.pQueuePriorities=&priority};
  const vk::PhysicalDeviceVulkan12Features f12{.bufferDeviceAddress=VK_TRUE};
  const vk::PhysicalDeviceFeatures base_features{.shaderInt64=VK_TRUE};
  auto made_device=physical.createDeviceUnique({.pNext=&f12,.queueCreateInfoCount=1,.pQueueCreateInfos=&q,.pEnabledFeatures=&base_features});check(made_device.result,"device");auto device=std::move(made_device.value);
  VULKAN_HPP_DEFAULT_DISPATCHER.init(*device);auto queue=device->getQueue(family,0);
  const VmaVulkanFunctions functions{.vkGetInstanceProcAddr=get,.vkGetDeviceProcAddr=VULKAN_HPP_DEFAULT_DISPATCHER.vkGetDeviceProcAddr};
  const VmaAllocatorCreateInfo aci{.flags=VMA_ALLOCATOR_CREATE_BUFFER_DEVICE_ADDRESS_BIT,.physicalDevice=physical,.device=*device,.pVulkanFunctions=&functions,.instance=*instance,.vulkanApiVersion=VK_API_VERSION_1_3};
  AllocatorOwner owner;VmaAllocator& allocator=owner.value;if(vmaCreateAllocator(&aci,&allocator)!=VK_SUCCESS)throw std::runtime_error("VMA allocator");
  {
   using namespace VideoCore;
   Me1::GuestMemory guest;auto backing=std::make_shared<std::vector<uint8_t>>(DataBytes);
   for(size_t i=0;i<backing->size();++i)(*backing)[i]=uint8_t((i*37+11)^(i>>8));
   auto first=std::make_shared<std::vector<uint8_t>>(backing->begin(),backing->begin()+16384);
   auto last=std::make_shared<std::vector<uint8_t>>(backing->begin()+16384,backing->end());
   guest.Map(0,first);guest.Map(DomainEnd-16384,last);
   if(reinterpret_cast<uintptr_t>(last->data())==DomainEnd-16384)throw std::runtime_error("identity source");
   UniqueBuffer table(*device,allocator),faults(*device,allocator),fault_download(*device,allocator),data(*device,allocator),readback(*device,allocator),upload(*device,allocator),results(*device,allocator),requests(*device,allocator);
   VmaAllocationInfo ti{},fi{},di{},bi{},ri{},ui{},oi{},qi{};
   const auto usage=vk::BufferUsageFlagBits::eStorageBuffer|vk::BufferUsageFlagBits::eTransferSrc|vk::BufferUsageFlagBits::eTransferDst;
   table.Create({.size=TableBytes,.usage=usage},MemoryUsage::DeviceLocal,&ti);
   faults.Create({.size=FaultBytes,.usage=usage},MemoryUsage::DeviceLocal,&fi);
   fault_download.Create({.size=DownloadSlotsBytes,.usage=usage},MemoryUsage::Download,&di);
   data.Create({.size=DataBytes,.usage=usage|vk::BufferUsageFlagBits::eShaderDeviceAddress},MemoryUsage::DeviceLocal,&bi);
   upload.Create({.size=DataBytes,.usage=usage},MemoryUsage::Upload,&ui);
   if(!ui.pMappedData||!guest.Read(0,ui.pMappedData,16384)||!guest.Read(DomainEnd-16384,static_cast<uint8_t*>(ui.pMappedData)+16384,16384))throw std::runtime_error("guest upload");
   if(vmaFlushAllocation(allocator,upload.allocation,0,VK_WHOLE_SIZE)!=VK_SUCCESS)throw std::runtime_error("flush upload");
   results.Create({.size=ResultBytes,.usage=usage},MemoryUsage::DeviceLocal,&oi);
   requests.Create({.size=sizeof(addresses),.usage=usage},MemoryUsage::Upload,&qi);
   if(!qi.pMappedData)throw std::runtime_error("requests not mapped");
   memcpy(qi.pMappedData,addresses.data(),sizeof(addresses));
   if(vmaFlushAllocation(allocator,requests.allocation,0,VK_WHOLE_SIZE)!=VK_SUCCESS)throw std::runtime_error("requests flush");
   const uint64_t TotalRead=TableBytes+FaultBytes+DownloadSlotsBytes+DataBytes+ResultBytes;
   readback.Create({.size=TotalRead,.usage=usage},MemoryUsage::Download,&ri);
   if(!data.bda_addr||!ri.pMappedData)throw std::runtime_error("BDA or readback absent");
   printf("ALLOCATIONS bytes=%llu bda=0x%llx table_entries=first,last pages=0,262143 retained_until_fence=1\n",ti.size+fi.size+di.size+bi.size+ri.size+ui.size+oi.size+qi.size,(unsigned long long)data.bda_addr);
   const std::array<vk::DescriptorSetLayoutBinding,4> bindings{{
      {0,vk::DescriptorType::eStorageBuffer,1,vk::ShaderStageFlagBits::eCompute,nullptr},
      {1,vk::DescriptorType::eStorageBuffer,1,vk::ShaderStageFlagBits::eCompute,nullptr},
      {2,vk::DescriptorType::eStorageBuffer,1,vk::ShaderStageFlagBits::eCompute,nullptr},
      {3,vk::DescriptorType::eStorageBuffer,1,vk::ShaderStageFlagBits::eCompute,nullptr}}};
   auto dl_made=device->createDescriptorSetLayoutUnique({.bindingCount=4,.pBindings=bindings.data()});check(dl_made.result,"descriptor layout");auto dl=std::move(dl_made.value);
   const vk::DescriptorSetLayout dl_handle=*dl;
   auto pl_made=device->createPipelineLayoutUnique({.setLayoutCount=1,.pSetLayouts=&dl_handle});check(pl_made.result,"pipeline layout");auto pl=std::move(pl_made.value);
   auto sm_made=device->createShaderModuleUnique({.codeSize=sizeof(kBdaProbeSpv),.pCode=kBdaProbeSpv});check(sm_made.result,"module");auto sm=std::move(sm_made.value);
   const vk::ComputePipelineCreateInfo pipeline_ci{.stage={.stage=vk::ShaderStageFlagBits::eCompute,.module=*sm,.pName="main"},.layout=*pl};
   auto pipeline_made=device->createComputePipelineUnique({},pipeline_ci);check(pipeline_made.result,"pipeline");auto pipeline=std::move(pipeline_made.value);
   const vk::DescriptorPoolSize pool_size{.type=vk::DescriptorType::eStorageBuffer,.descriptorCount=4};
   auto dp_made=device->createDescriptorPoolUnique({.flags=vk::DescriptorPoolCreateFlagBits::eFreeDescriptorSet,.maxSets=1,.poolSizeCount=1,.pPoolSizes=&pool_size});check(dp_made.result,"descriptor pool");auto dp=std::move(dp_made.value);
   auto sets=device->allocateDescriptorSetsUnique({.descriptorPool=*dp,.descriptorSetCount=1,.pSetLayouts=&dl_handle});check(sets.result,"descriptor set");auto& set=sets.value[0];
   const std::array<vk::DescriptorBufferInfo,4> infos{{{table.buffer,0,TableBytes},{results.buffer,0,ResultBytes},{faults.buffer,0,FaultBytes},{requests.buffer,0,sizeof(addresses)}}};
   std::array<vk::WriteDescriptorSet,4> writes{};for(uint32_t i=0;i<4;++i)writes[i]={.dstSet=*set,.dstBinding=i,.descriptorCount=1,.descriptorType=vk::DescriptorType::eStorageBuffer,.pBufferInfo=&infos[i]};device->updateDescriptorSets(writes,{});
   VmaTotalStatistics stats{};vmaCalculateStatistics(allocator,&stats);
   printf("VMA_STATS blocks=%u allocations=%u allocation_bytes=%llu block_bytes=%llu\n",stats.total.statistics.blockCount,stats.total.statistics.allocationCount,(unsigned long long)stats.total.statistics.allocationBytes,(unsigned long long)stats.total.statistics.blockBytes);
   auto pool_made=device->createCommandPoolUnique({.queueFamilyIndex=family});check(pool_made.result,"pool");auto pool=std::move(pool_made.value);
   auto cmds=device->allocateCommandBuffersUnique({.commandPool=*pool,.level=vk::CommandBufferLevel::ePrimary,.commandBufferCount=1});check(cmds.result,"command buffer");auto& cmd=cmds.value[0];
   check(cmd->begin({.flags=vk::CommandBufferUsageFlagBits::eOneTimeSubmit}),"begin");
   const vk::MemoryBarrier upload_barrier{.srcAccessMask=vk::AccessFlagBits::eHostWrite,.dstAccessMask=vk::AccessFlagBits::eTransferRead};
   cmd->pipelineBarrier(vk::PipelineStageFlagBits::eHost,vk::PipelineStageFlagBits::eTransfer,{},upload_barrier,{},{});
   cmd->fillBuffer(table.buffer,0,TableBytes,0);cmd->fillBuffer(faults.buffer,0,FaultBytes,0);cmd->fillBuffer(fault_download.buffer,0,DownloadSlotsBytes,0);cmd->fillBuffer(data.buffer,0,DataBytes,0xcdcdcdcd);cmd->fillBuffer(results.buffer,0,ResultBytes,0xcdcdcdcd);
   const vk::MemoryBarrier fill_to_update{.srcAccessMask=vk::AccessFlagBits::eTransferWrite,.dstAccessMask=vk::AccessFlagBits::eTransferWrite};
   cmd->pipelineBarrier(vk::PipelineStageFlagBits::eTransfer,vk::PipelineStageFlagBits::eTransfer,{},fill_to_update,{},{});
   cmd->updateBuffer(table.buffer,0,sizeof(data.bda_addr),&data.bda_addr);
   const uint64_t last_bda=data.bda_addr+16384;
   if(!std::getenv("ME1_BDA_SKIP_LAST_ENTRY"))cmd->updateBuffer(table.buffer,(Pages-1)*8,8,&last_bda);
   const vk::BufferCopy upload_copy{.srcOffset=0,.dstOffset=0,.size=DataBytes};
   if(!std::getenv("ME1_SKIP_NORMAL_UPLOAD"))cmd->copyBuffer(upload.buffer,data.buffer,upload_copy);
   const vk::MemoryBarrier to_compute{.srcAccessMask=vk::AccessFlagBits::eTransferWrite|vk::AccessFlagBits::eHostWrite,.dstAccessMask=vk::AccessFlagBits::eShaderRead|vk::AccessFlagBits::eShaderWrite};
   cmd->pipelineBarrier(vk::PipelineStageFlagBits::eTransfer|vk::PipelineStageFlagBits::eHost,vk::PipelineStageFlagBits::eComputeShader,{},to_compute,{},{});
   cmd->bindPipeline(vk::PipelineBindPoint::eCompute,*pipeline);const vk::DescriptorSet ds=*set;
   cmd->bindDescriptorSets(vk::PipelineBindPoint::eCompute,*pl,0,ds,{});
   if(!std::getenv("ME1_BDA_SKIP_DISPATCH"))cmd->dispatch(Cases,1,1);
   const vk::MemoryBarrier pre{.srcAccessMask=vk::AccessFlagBits::eTransferWrite|vk::AccessFlagBits::eShaderWrite,.dstAccessMask=vk::AccessFlagBits::eTransferRead};
   cmd->pipelineBarrier(vk::PipelineStageFlagBits::eTransfer|vk::PipelineStageFlagBits::eComputeShader,vk::PipelineStageFlagBits::eTransfer,{},pre,{},{});
   const vk::BufferCopy tc{.srcOffset=0,.dstOffset=0,.size=TableBytes},fc{.srcOffset=0,.dstOffset=TableBytes,.size=FaultBytes},dc{.srcOffset=0,.dstOffset=TableBytes+FaultBytes,.size=DownloadSlotsBytes},bc{.srcOffset=0,.dstOffset=TableBytes+FaultBytes+DownloadSlotsBytes,.size=DataBytes};
   cmd->copyBuffer(table.buffer,readback.buffer,tc);cmd->copyBuffer(faults.buffer,readback.buffer,fc);cmd->copyBuffer(fault_download.buffer,readback.buffer,dc);cmd->copyBuffer(data.buffer,readback.buffer,bc);
   const vk::BufferCopy rc{.srcOffset=0,.dstOffset=TableBytes+FaultBytes+DownloadSlotsBytes+DataBytes,.size=ResultBytes};cmd->copyBuffer(results.buffer,readback.buffer,rc);
   const vk::MemoryBarrier post{.srcAccessMask=vk::AccessFlagBits::eTransferWrite,.dstAccessMask=vk::AccessFlagBits::eHostRead};
   cmd->pipelineBarrier(vk::PipelineStageFlagBits::eTransfer,vk::PipelineStageFlagBits::eHost,{},post,{},{});check(cmd->end(),"end");
   auto fence_made=device->createFenceUnique({});check(fence_made.result,"fence");auto fence=std::move(fence_made.value);const vk::CommandBuffer handle=*cmd;
   const vk::SubmitInfo submit{.commandBufferCount=1,.pCommandBuffers=&handle};check(queue.submit(submit,*fence),"submit");check(device->waitForFences(*fence,VK_TRUE,UINT64_MAX),"wait");
   if(vmaInvalidateAllocation(allocator,readback.allocation,0,VK_WHOLE_SIZE)!=VK_SUCCESS)throw std::runtime_error("invalidate");
   auto* bytes=static_cast<uint8_t*>(ri.pMappedData);
   for(uint64_t i=0;i<TableBytes/8;++i){uint64_t got{};memcpy(&got,bytes+i*8,8);if(got!=(i==0?data.bda_addr:(i==Pages-1?data.bda_addr+16384:0)))throw std::runtime_error("table initial state");}
   for(uint64_t i=0;i<FaultBytes;++i)if(bytes[TableBytes+i]!=(i==0?2:0))throw std::runtime_error("fault contract");
   for(uint64_t i=0;i<DownloadSlotsBytes;++i)if(bytes[TableBytes+FaultBytes+i])throw std::runtime_error("fault ring init");
   if(memcmp(bytes+TableBytes+FaultBytes+DownloadSlotsBytes,backing->data(),DataBytes))throw std::runtime_error("buffer transfer");
   struct ResultSlot{uint32_t status,value,table_loads,fault_touches;};
   std::array<ResultSlot,Cases> slots{};memcpy(slots.data(),bytes+TableBytes+FaultBytes+DownloadSlotsBytes+DataBytes,ResultBytes);
   for(size_t i=0;i<Cases;++i){
    uint32_t status=i<4?0:(i==6?2:(i==8?3:1));uint32_t value{};
    if(i<4){size_t offset=i<2?size_t(addresses[i]):16384+size_t(addresses[i]-(DomainEnd-16384));memcpy(&value,backing->data()+offset,4);}
    printf("BDA_CASE i=%zu guest=0x%llx status=%u value=0x%x table_loads=%u faults=%u\n",i,(unsigned long long)addresses[i],slots[i].status,slots[i].value,slots[i].table_loads,slots[i].fault_touches);
    if(slots[i].status!=status||slots[i].value!=value||slots[i].table_loads!=(i<4||i==6?1u:0u)||slots[i].fault_touches!=(i==6?1u:0u))throw std::runtime_error("BDA shader contract");
   }
   puts("BDA_FUNCTION_PASS synthetic_shader=1 guest_GCN=0 cases=9 first_last_page=1 domain_reject_before_table=1 absent_entry_fault=1 GC=0 async_download=0");
  }
  E3CheckValidation(validate_gpu);return 0;
 }catch(const std::exception& e){printf("BDA_FUNCTION_FAIL %s\n",e.what());return 1;}
}
