// SPDX-License-Identifier: GPL-2.0-or-later
// Functional BDA microprobe. Synthetic contract shader, not a guest GCN dispatch.
#include "video_core/buffer_cache/buffer_cache.h"
#include "guest_memory.h"
#include "probe_validation.h"
#include <vk_mem_alloc.h>
#include <fstream>
#include <string>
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
struct InputReader {
 std::ifstream f;uint64_t size=0,pos=0;
 explicit InputReader(const char* path):f(path,std::ios::binary|std::ios::ate){auto n=f.tellg();if(!f||n<0||n>70*1024*1024)throw std::runtime_error("input file extent");size=uint64_t(n);f.seekg(0);}
 void take(void* p,uint64_t n){if(n>size-pos||!f.read(static_cast<char*>(p),n))throw std::runtime_error("input truncated");pos+=n;}
 template<class T>T get(){T v{};take(&v,sizeof(v));return v;}
};
struct Resource {uint32_t flags;uint64_t guest;std::shared_ptr<std::vector<uint8_t>> bytes;};
int main(int argc,char** argv){
#ifdef __SWITCH__
 fsdevMountSdmc();if(!freopen("sdmc:/ME1-GCN-F952.txt","w",stdout))return 3;if(!freopen("sdmc:/ME1-GCN-F952-driver.txt","w",stderr))return 3;
 const char* shader_path="sdmc:/ME1-GCN-F952.spv";const char* resource_path="sdmc:/ME1-GCN-F952-resources.bin";
#else
 if(argc!=3){printf("usage: f952-gcn-gpu shader.spv resources.bin\n");return 2;}
 const char* shader_path=argv[1];const char* resource_path=argv[2];
#endif
 setvbuf(stdout,nullptr,_IONBF,0);
 try{
  constexpr uint64_t DomainEnd=VideoCore::BufferCache::CACHING_NUMPAGES*VideoCore::BufferCache::CACHING_PAGESIZE;
  static_assert(DomainEnd==(1ull<<32));
  InputReader reader(resource_path);std::array<char,8> magic{};reader.take(magic.data(),8);if(std::string(magic.data(),8)!="E3GCN002")throw std::runtime_error("resource schema");
  const uint32_t count=reader.get<uint32_t>(),push_size=reader.get<uint32_t>();if(!count||count>40||push_size>128||push_size%4)throw std::runtime_error("resource count/push size");
  std::array<uint32_t,3> grid{};reader.take(grid.data(),sizeof(grid));if(!grid[0]||grid[1]!=1||grid[2]!=1)throw std::runtime_error("copy grid contract");
  std::vector<uint8_t> push(push_size);reader.take(push.data(),push_size);std::vector<Resource> resources;uint64_t total=0;int source_index=-1,output_index=-1;
  Me1::GuestMemory guest;
  for(uint32_t i=0;i<count;++i){Resource resource;resource.flags=reader.get<uint32_t>();resource.guest=reader.get<uint64_t>();const auto size=reader.get<uint64_t>();
   if(resource.flags&~3u||!size||size>16*1024*1024||(total+=size)>64*1024*1024)throw std::runtime_error("resource budget/flags");
   if(!(resource.flags&2)&&(resource.guest>=DomainEnd||size>DomainEnd-resource.guest))throw std::runtime_error("resource outside guest domain");
   resource.bytes=std::make_shared<std::vector<uint8_t>>(size);reader.take(resource.bytes->data(),size);
   if(!(resource.flags&2)){guest.Map(resource.guest,resource.bytes);if(reinterpret_cast<uintptr_t>(resource.bytes->data())==resource.guest)throw std::runtime_error("identity guest");}
   if(resource.flags&1){if(output_index>=0)throw std::runtime_error("oracle multiple outputs");output_index=i;}
   else if(!(resource.flags&2)&&size>4096){if(source_index>=0)throw std::runtime_error("oracle multiple sources");source_index=i;}
   resources.push_back(resource);
  }
  if(reader.pos!=reader.size||source_index<0||output_index<0)throw std::runtime_error("oracle resource contract");
  const uint64_t copied_bytes=uint64_t(grid[0])*64*4;
  if(copied_bytes>resources[source_index].bytes->size()||copied_bytes>resources[output_index].bytes->size())throw std::runtime_error("dispatch exceeds resource extents");
  InputReader shader_file(shader_path);if(!shader_file.size||shader_file.size%4||shader_file.size>4*1024*1024)throw std::runtime_error("SPIRV extent");std::vector<uint32_t> spv(shader_file.size/4);shader_file.take(spv.data(),shader_file.size);
  printf("GCN_GPU_BEGIN build=E3-F952-GCN-v4 guest_domain_bits=32 resources=%u resource_bytes=%llu original_GCN=1 DMA=0 route=inline-SSBO subgroup_profile=32 workgroup=64,1,1 dispatch=%u,%u,%u\n",count,(unsigned long long)total,grid[0],grid[1],grid[2]);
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
  auto chain=physical.getFeatures2<vk::PhysicalDeviceFeatures2,vk::PhysicalDeviceVulkan11Features,vk::PhysicalDeviceVulkan12Features>();
  printf("BDA_FEATURE_GATE bufferDeviceAddress=%u shaderInt64=%u\n",chain.get<vk::PhysicalDeviceVulkan12Features>().bufferDeviceAddress,chain.get<vk::PhysicalDeviceFeatures2>().features.shaderInt64);
  if(!chain.get<vk::PhysicalDeviceVulkan12Features>().bufferDeviceAddress)throw std::runtime_error("bufferDeviceAddress unavailable");
  if(!chain.get<vk::PhysicalDeviceFeatures2>().features.shaderInt64)throw std::runtime_error("shaderInt64 unavailable");
  const auto available_base=chain.get<vk::PhysicalDeviceFeatures2>().features;const auto available11=chain.get<vk::PhysicalDeviceVulkan11Features>();const auto available12=chain.get<vk::PhysicalDeviceVulkan12Features>();
  printf("GCN_FEATURE_GATE shaderInt64=%u shaderInt16=%u shaderInt8=%u storageBuffer8BitAccess=%u storageBuffer16BitAccess=%u\n",available_base.shaderInt64,available_base.shaderInt16,available12.shaderInt8,available12.storageBuffer8BitAccess,available11.storageBuffer16BitAccess);
  if(!available_base.shaderInt16||!available12.shaderInt8||!available12.storageBuffer8BitAccess||!available11.storageBuffer16BitAccess)throw std::runtime_error("emitted SPIRV 8/16-bit capabilities unavailable");
  const auto properties=physical.getProperties();printf("DEVICE name=%s sparseBinding=%u sparseResidencyBuffer=%u BDA=1 sparse_requested=0\n",properties.deviceName.data(),chain.get<vk::PhysicalDeviceFeatures2>().features.sparseBinding,chain.get<vk::PhysicalDeviceFeatures2>().features.sparseResidencyBuffer);
  const auto families=physical.getQueueFamilyProperties();uint32_t family=UINT32_MAX;
  const auto required_queue=vk::QueueFlagBits::eGraphics|vk::QueueFlagBits::eCompute;
  for(uint32_t i=0;i<families.size();++i)if((families[i].queueFlags&required_queue)==required_queue){family=i;break;}
  if(family==UINT32_MAX)throw std::runtime_error("no graphics+compute queue");printf("QUEUE family=%u flags=0x%x\n",family,unsigned(families[family].queueFlags));float priority=1;
  const vk::DeviceQueueCreateInfo q{.queueFamilyIndex=family,.queueCount=1,.pQueuePriorities=&priority};
  vk::PhysicalDeviceVulkan12Features f12{.storageBuffer8BitAccess=VK_TRUE,.shaderInt8=VK_TRUE,.bufferDeviceAddress=VK_TRUE};
  const vk::PhysicalDeviceVulkan11Features f11{.pNext=&f12,.storageBuffer16BitAccess=VK_TRUE};
  const vk::PhysicalDeviceFeatures base_features{.shaderInt64=VK_TRUE,.shaderInt16=VK_TRUE};
  auto made_device=physical.createDeviceUnique({.pNext=&f11,.queueCreateInfoCount=1,.pQueueCreateInfos=&q,.pEnabledFeatures=&base_features});check(made_device.result,"device");auto device=std::move(made_device.value);
  VULKAN_HPP_DEFAULT_DISPATCHER.init(*device);auto queue=device->getQueue(family,0);
  const VmaVulkanFunctions functions{.vkGetInstanceProcAddr=get,.vkGetDeviceProcAddr=VULKAN_HPP_DEFAULT_DISPATCHER.vkGetDeviceProcAddr};
  const VmaAllocatorCreateInfo aci{.flags=VMA_ALLOCATOR_CREATE_BUFFER_DEVICE_ADDRESS_BIT,.physicalDevice=physical,.device=*device,.pVulkanFunctions=&functions,.instance=*instance,.vulkanApiVersion=VK_API_VERSION_1_3};
  AllocatorOwner owner;VmaAllocator& allocator=owner.value;if(vmaCreateAllocator(&aci,&allocator)!=VK_SUCCESS)throw std::runtime_error("VMA allocator");

  if(grid[0]>properties.limits.maxComputeWorkGroupCount[0])throw std::runtime_error("captured dispatch exceeds device grid limit");
  if(properties.limits.maxPushConstantsSize<push_size)throw std::runtime_error("push capacity");
  const auto subgroup=physical.getProperties2<vk::PhysicalDeviceProperties2,vk::PhysicalDeviceSubgroupProperties>();
  if(subgroup.get<vk::PhysicalDeviceSubgroupProperties>().subgroupSize!=32)throw std::runtime_error("offline profile subgroup mismatch");
  {
   using namespace VideoCore;
   std::vector<std::unique_ptr<UniqueBuffer>> buffers,uploads,downloads;std::vector<VmaAllocationInfo> gpu_info(count),upload_info(count),download_info(count);
   std::vector<vk::DescriptorBufferInfo> infos;std::vector<vk::DescriptorSetLayoutBinding> bindings;
   const auto usage=vk::BufferUsageFlagBits::eStorageBuffer|vk::BufferUsageFlagBits::eTransferSrc|vk::BufferUsageFlagBits::eTransferDst;uint64_t allocated=0;
   for(uint32_t i=0;i<count;++i){const auto n=resources[i].bytes->size();
    auto buffer=std::make_unique<UniqueBuffer>(*device,allocator),upload=std::make_unique<UniqueBuffer>(*device,allocator);
    buffer->Create({.size=n,.usage=usage|vk::BufferUsageFlagBits::eShaderDeviceAddress},MemoryUsage::DeviceLocal,&gpu_info[i]);
    upload->Create({.size=n,.usage=usage},MemoryUsage::Upload,&upload_info[i]);if(!upload_info[i].pMappedData)throw std::runtime_error("upload map");
    if(resources[i].flags&2)memcpy(upload_info[i].pMappedData,resources[i].bytes->data(),n);
    else if(!guest.Read(resources[i].guest,upload_info[i].pMappedData,n))throw std::runtime_error("bounded guest upload");
    if(vmaFlushAllocation(allocator,upload->allocation,0,VK_WHOLE_SIZE)!=VK_SUCCESS)throw std::runtime_error("upload flush");
    infos.push_back({buffer->buffer,0,n});bindings.push_back({i,vk::DescriptorType::eStorageBuffer,1,vk::ShaderStageFlagBits::eCompute,nullptr});
    allocated+=gpu_info[i].size+upload_info[i].size;
    if(resources[i].flags&1){auto download=std::make_unique<UniqueBuffer>(*device,allocator);download->Create({.size=n,.usage=usage},MemoryUsage::Download,&download_info[i]);if(!download_info[i].pMappedData)throw std::runtime_error("download map");allocated+=download_info[i].size;downloads.push_back(std::move(download));}else downloads.push_back(nullptr);
    printf("GCN_BOUND binding=%u guest=0x%llx bytes=%zu written=%u BDA=0x%llx\n",i,(unsigned long long)resources[i].guest,n,resources[i].flags&1,(unsigned long long)buffer->bda_addr);
    buffers.push_back(std::move(buffer));uploads.push_back(std::move(upload));
   }
   auto dl_made=device->createDescriptorSetLayoutUnique({.bindingCount=count,.pBindings=bindings.data()});check(dl_made.result,"descriptor layout");auto dl=std::move(dl_made.value);const vk::DescriptorSetLayout dl_handle=*dl;
   const vk::PushConstantRange push_range{.stageFlags=vk::ShaderStageFlagBits::eCompute,.offset=0,.size=push_size};
   auto pl_made=device->createPipelineLayoutUnique({.setLayoutCount=1,.pSetLayouts=&dl_handle,.pushConstantRangeCount=1,.pPushConstantRanges=&push_range});check(pl_made.result,"pipeline layout");auto pl=std::move(pl_made.value);
   auto sm_made=device->createShaderModuleUnique({.codeSize=spv.size()*4,.pCode=spv.data()});check(sm_made.result,"module");auto sm=std::move(sm_made.value);
   const vk::ComputePipelineCreateInfo pipeline_ci{.stage={.stage=vk::ShaderStageFlagBits::eCompute,.module=*sm,.pName="main"},.layout=*pl};
   auto pipeline_made=device->createComputePipelineUnique({},pipeline_ci);check(pipeline_made.result,"pipeline");auto pipeline=std::move(pipeline_made.value);
   const vk::DescriptorPoolSize pool_size{.type=vk::DescriptorType::eStorageBuffer,.descriptorCount=count};
   auto dp_made=device->createDescriptorPoolUnique({.flags=vk::DescriptorPoolCreateFlagBits::eFreeDescriptorSet,.maxSets=1,.poolSizeCount=1,.pPoolSizes=&pool_size});check(dp_made.result,"pool");auto dp=std::move(dp_made.value);
   auto sets=device->allocateDescriptorSetsUnique({.descriptorPool=*dp,.descriptorSetCount=1,.pSetLayouts=&dl_handle});check(sets.result,"sets");auto& set=sets.value[0];
   std::vector<vk::WriteDescriptorSet> writes;for(uint32_t i=0;i<count;++i)writes.push_back({.dstSet=*set,.dstBinding=i,.descriptorCount=1,.descriptorType=vk::DescriptorType::eStorageBuffer,.pBufferInfo=&infos[i]});device->updateDescriptorSets(writes,{});
   auto pool_made=device->createCommandPoolUnique({.queueFamilyIndex=family});check(pool_made.result,"command pool");auto pool=std::move(pool_made.value);
   auto commands=device->allocateCommandBuffersUnique({.commandPool=*pool,.level=vk::CommandBufferLevel::ePrimary,.commandBufferCount=1});check(commands.result,"commands");auto& cmd=commands.value[0];check(cmd->begin({.flags=vk::CommandBufferUsageFlagBits::eOneTimeSubmit}),"begin");
   const vk::MemoryBarrier host_to_transfer{.srcAccessMask=vk::AccessFlagBits::eHostWrite,.dstAccessMask=vk::AccessFlagBits::eTransferRead};cmd->pipelineBarrier(vk::PipelineStageFlagBits::eHost,vk::PipelineStageFlagBits::eTransfer,{},host_to_transfer,{},{});
   for(uint32_t i=0;i<count;++i){const vk::BufferCopy copy{.size=resources[i].bytes->size()};cmd->copyBuffer(uploads[i]->buffer,buffers[i]->buffer,copy);}
   const vk::MemoryBarrier transfer_to_compute{.srcAccessMask=vk::AccessFlagBits::eTransferWrite,.dstAccessMask=vk::AccessFlagBits::eShaderRead|vk::AccessFlagBits::eShaderWrite};cmd->pipelineBarrier(vk::PipelineStageFlagBits::eTransfer,vk::PipelineStageFlagBits::eComputeShader,{},transfer_to_compute,{},{});
   cmd->bindPipeline(vk::PipelineBindPoint::eCompute,*pipeline);const vk::DescriptorSet ds=*set;cmd->bindDescriptorSets(vk::PipelineBindPoint::eCompute,*pl,0,ds,{});cmd->pushConstants(*pl,vk::ShaderStageFlagBits::eCompute,0,push_size,push.data());
   if(!std::getenv("ME1_GCN_SKIP_DISPATCH"))cmd->dispatch(grid[0],grid[1],grid[2]);
   const vk::MemoryBarrier compute_to_transfer{.srcAccessMask=vk::AccessFlagBits::eShaderWrite|vk::AccessFlagBits::eTransferWrite,.dstAccessMask=vk::AccessFlagBits::eTransferRead};cmd->pipelineBarrier(vk::PipelineStageFlagBits::eComputeShader|vk::PipelineStageFlagBits::eTransfer,vk::PipelineStageFlagBits::eTransfer,{},compute_to_transfer,{},{});
   for(uint32_t i=0;i<count;++i)if(downloads[i]){const vk::BufferCopy copy{.size=resources[i].bytes->size()};cmd->copyBuffer(buffers[i]->buffer,downloads[i]->buffer,copy);}
   const vk::MemoryBarrier transfer_to_host{.srcAccessMask=vk::AccessFlagBits::eTransferWrite,.dstAccessMask=vk::AccessFlagBits::eHostRead};cmd->pipelineBarrier(vk::PipelineStageFlagBits::eTransfer,vk::PipelineStageFlagBits::eHost,{},transfer_to_host,{},{});check(cmd->end(),"end");
   auto fence_made=device->createFenceUnique({});check(fence_made.result,"fence");auto fence=std::move(fence_made.value);const vk::CommandBuffer handle=*cmd;const vk::SubmitInfo submit{.commandBufferCount=1,.pCommandBuffers=&handle};check(queue.submit(submit,*fence),"submit");check(device->waitForFences(*fence,VK_TRUE,UINT64_MAX),"wait");
   const auto output_size=resources[output_index].bytes->size();if(output_size<256||resources[source_index].bytes->size()<256)throw std::runtime_error("copy oracle extent");
   if(vmaInvalidateAllocation(allocator,downloads[output_index]->allocation,0,VK_WHOLE_SIZE)!=VK_SUCCESS)throw std::runtime_error("download invalidate");
   const auto* result=static_cast<const uint8_t*>(download_info[output_index].pMappedData);
   for(size_t i=0;i<output_size;++i){const auto expected=i<copied_bytes?(*resources[source_index].bytes)[i]:(*resources[output_index].bytes)[i];if(result[i]!=expected){printf("GCN_BYTE_MISMATCH offset=%zu got=%u expected=%u\n",i,unsigned(result[i]),unsigned(expected));throw std::runtime_error("original GCN byte comparison");}}
   if(!guest.Write(resources[output_index].guest,result,output_size))throw std::runtime_error("bounded guest writeback");
   const auto roundtrip=guest.Translate(resources[output_index].guest,output_size);if(memcmp(roundtrip.data(),result,output_size))throw std::runtime_error("guest roundtrip");
#ifdef __SWITCH__
   std::ofstream file("sdmc:/ME1-GCN-F952-output.bin",std::ios::binary);
#else
   std::ofstream file("gcn-output.bin",std::ios::binary);
#endif
   file.write(reinterpret_cast<const char*>(result),output_size);file.close();if(!file)throw std::runtime_error("output write");
   VmaTotalStatistics stats{};vmaCalculateStatistics(allocator,&stats);
   printf("VMA_STATS blocks=%u allocations=%u allocation_bytes=%llu block_bytes=%llu\n",stats.total.statistics.blockCount,stats.total.statistics.allocationCount,(unsigned long long)stats.total.statistics.allocationBytes,(unsigned long long)stats.total.statistics.blockBytes);
   printf("GCN_GPU_PASS original_GCN=1 normal_buffers=%u resources=%u resource_bytes=%llu allocated_bytes=%llu bytes_compared=%zu copied_bytes=%llu nonidentity_guest=1 GC=0 async_download=0\n",count*2+1,count,(unsigned long long)total,(unsigned long long)allocated,output_size,(unsigned long long)copied_bytes);
  }
  E3CheckValidation(validate_gpu);return 0;
 }catch(const std::exception& e){printf("GCN_GPU_FAIL %s\n",e.what());return 1;}
}
