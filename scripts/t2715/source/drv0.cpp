// SPDX-License-Identifier: GPL-2.0-or-later
#define VULKAN_HPP_DISPATCH_LOADER_DYNAMIC 1
#include <vulkan/vulkan.hpp>
#include <switch.h>
#include <cstdlib>
#include <cstring>
#include "workflow.h"
#include "submit_lifetime.h"
// Observations of allocated ranges do not prove the allocator reserves the hole globally.
#include "va_range.h"
static bool pending_ticket=false;
extern "C" bool drv0_pending_ticket(){return pending_ticket;}
extern "C" int drv0_probe(VkPhysicalDevice pd,VkDevice dev,uint32_t family,const char* path){
 using Selfcheck132::Journal;Journal log(path);if(!log.good)return 2;
 auto& d=VULKAN_HPP_DEFAULT_DISPATCHER;
 auto record=[&](const char* stage,VkResult rc){char line[256];snprintf(line,sizeof line,"DRV0 stage=%s VkResult=%d",stage,int(rc));return log.Put(line)&&rc==VK_SUCCESS;};
 auto error=[&](const char* why){log.Put(why);return 1;};
 VkPhysicalDeviceProperties prop{};d.vkGetPhysicalDeviceProperties(pd,&prop);
 char identity[512];snprintf(identity,sizeof identity,"DRV0 START device=%s vendor=%x device=%x driver=%u api=%u; bounded small allocation test, NOT full 3758096384-byte arena validation",prop.deviceName,prop.vendorID,prop.deviceID,prop.driverVersion,prop.apiVersion);log.Put(identity);
 VkPhysicalDeviceExternalMemoryHostPropertiesEXT hp{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_EXTERNAL_MEMORY_HOST_PROPERTIES_EXT};
 VkPhysicalDeviceProperties2 pp{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2,&hp};d.vkGetPhysicalDeviceProperties2(pd,&pp);
 auto query=(PFN_vkGetMemoryHostPointerPropertiesEXT)d.vkGetDeviceProcAddr(dev,"vkGetMemoryHostPointerPropertiesEXT");
 auto address=(PFN_vkGetBufferDeviceAddressKHR)d.vkGetDeviceProcAddr(dev,"vkGetBufferDeviceAddressKHR");
 if(!query||!address)return error("ERROR required HOST_ALLOCATION/BDA entrypoint absent");
 const size_t align=hp.minImportedHostPointerAlignment;
 if(align<sizeof(void*)||(align&(align-1))||align>16*1024*1024)return error("ERROR unsupported host alignment");
 const size_t bytes=((1024*1024+align-1)/align)*align;
 VkPhysicalDeviceMemoryProperties mp{};d.vkGetPhysicalDeviceMemoryProperties(pd,&mp);
 VkBuffer buffers[2]{};VkDeviceMemory mem[2]{};void* mapped[2]{};void* host=nullptr;
 VkCommandPool pool{};VkFence fence{};bool submitted=false,complete=false;
 auto cleanup=[&](){
  // Never free resources referenced by an uncompleted submission. Main watchdog bounds device destruction.
  if(ProbeLifetime::Retain(submitted,complete))return;
  if(fence)d.vkDestroyFence(dev,fence,nullptr);
  if(pool)d.vkDestroyCommandPool(dev,pool,nullptr);
  for(int i=1;i>=0;--i){if(mapped[i])d.vkUnmapMemory(dev,mem[i]);if(buffers[i])d.vkDestroyBuffer(dev,buffers[i],nullptr);if(mem[i])d.vkFreeMemory(dev,mem[i],nullptr);}free(host);
 };
 int status=[&]()->int{
  if(posix_memalign(&host,align,bytes))return error("ERROR posix_memalign");
  if(!outside((uintptr_t)host,bytes))return error("ERROR host pointer intersects excluded VA");
  VkMemoryHostPointerPropertiesEXT ptr{VK_STRUCTURE_TYPE_MEMORY_HOST_POINTER_PROPERTIES_EXT};
  if(!record("HOST_ALLOCATION_query",query(dev,VK_EXTERNAL_MEMORY_HANDLE_TYPE_HOST_ALLOCATION_BIT_EXT,host,&ptr)))return 1;
  for(int i=0;i<2;++i){
   VkExternalMemoryBufferCreateInfo external{VK_STRUCTURE_TYPE_EXTERNAL_MEMORY_BUFFER_CREATE_INFO,nullptr,VK_EXTERNAL_MEMORY_HANDLE_TYPE_HOST_ALLOCATION_BIT_EXT};
   VkBufferCreateInfo bc{VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,i==0?&external:nullptr};bc.size=bytes;bc.usage=VK_BUFFER_USAGE_TRANSFER_SRC_BIT|VK_BUFFER_USAGE_TRANSFER_DST_BIT|VK_BUFFER_USAGE_SHADER_DEVICE_ADDRESS_BIT;bc.sharingMode=VK_SHARING_MODE_EXCLUSIVE;
   if(!record(i?"create_readback":"create_import",d.vkCreateBuffer(dev,&bc,nullptr,&buffers[i])))return 1;
   VkMemoryDedicatedRequirements dedicated{VK_STRUCTURE_TYPE_MEMORY_DEDICATED_REQUIREMENTS};VkMemoryRequirements2 req{VK_STRUCTURE_TYPE_MEMORY_REQUIREMENTS_2,&dedicated};
   VkBufferMemoryRequirementsInfo2 info{VK_STRUCTURE_TYPE_BUFFER_MEMORY_REQUIREMENTS_INFO_2,nullptr,buffers[i]};d.vkGetBufferMemoryRequirements2(dev,&info,&req);
   if(dedicated.requiresDedicatedAllocation)return error("ERROR dedicated allocation required (T351 unsupported)");
   if(i==0&&req.memoryRequirements.size>bytes)return error("ERROR import requirements exceed backing");
   uint32_t bits=req.memoryRequirements.memoryTypeBits&(i==0?ptr.memoryTypeBits:~0u),type=UINT32_MAX;
   for(uint32_t t=0;t<mp.memoryTypeCount;++t)if((bits&(1u<<t))&&(mp.memoryTypes[t].propertyFlags&VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT)){type=t;break;}
   if(type==UINT32_MAX)return error("ERROR no compatible host visible memory type");
   VkMemoryAllocateFlagsInfo flags{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_FLAGS_INFO,nullptr,VK_MEMORY_ALLOCATE_DEVICE_ADDRESS_BIT};
   VkImportMemoryHostPointerInfoEXT imp{VK_STRUCTURE_TYPE_IMPORT_MEMORY_HOST_POINTER_INFO_EXT,&flags,VK_EXTERNAL_MEMORY_HANDLE_TYPE_HOST_ALLOCATION_BIT_EXT,host};
   VkMemoryAllocateInfo ai{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,i==0?(void*)&imp:(void*)&flags,req.memoryRequirements.size,type};
   if(!record("allocate",d.vkAllocateMemory(dev,&ai,nullptr,&mem[i])))return 1;
   if(!record("bind",d.vkBindBufferMemory(dev,buffers[i],mem[i],0)))return 1;
   if(!record("map",d.vkMapMemory(dev,mem[i],0,VK_WHOLE_SIZE,0,&mapped[i])))return 1;
   VkBufferDeviceAddressInfo bi{VK_STRUCTURE_TYPE_BUFFER_DEVICE_ADDRESS_INFO,nullptr,buffers[i]};uint64_t va=address(dev,&bi);
   char line[256];snprintf(line,sizeof line,"DRV0 buffer=%d bytes=%zu req=%llu type=%u flags=%x BDA=%llx mapped=%p hole_overlap=%d",i,bytes,(unsigned long long)ai.allocationSize,type,mp.memoryTypes[type].propertyFlags,(unsigned long long)va,mapped[i],!outside(va,bytes));log.Put(line);
   if(!va||!outside(va,bytes)||!outside((uintptr_t)mapped[i],ai.allocationSize))return error("ERROR allocated range intersects VA hole or zero BDA");
  }
  auto* src=(unsigned char*)host;auto* dst=(unsigned char*)mapped[1];
  for(size_t n=0;n<bytes;++n)src[n]=(unsigned char)((n*37u)^(n>>8)^0xa5u);
  memset(dst,0,bytes);
  VkMappedMemoryRange ranges[2]={{VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE,nullptr,mem[0],0,VK_WHOLE_SIZE},{VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE,nullptr,mem[1],0,VK_WHOLE_SIZE}};
  if(!record("flush_host_writes",d.vkFlushMappedMemoryRanges(dev,2,ranges)))return 1;
  VkCommandPoolCreateInfo pc{VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,nullptr,0,family};
  if(!record("command_pool",d.vkCreateCommandPool(dev,&pc,nullptr,&pool)))return 1;
  VkCommandBuffer cmd{};VkCommandBufferAllocateInfo ca{VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,nullptr,pool,VK_COMMAND_BUFFER_LEVEL_PRIMARY,1};
  if(!record("command_buffer",d.vkAllocateCommandBuffers(dev,&ca,&cmd)))return 1;
  VkCommandBufferBeginInfo begin{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO,nullptr,VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT};
  if(!record("begin",d.vkBeginCommandBuffer(cmd,&begin)))return 1;
  VkMemoryBarrier before{VK_STRUCTURE_TYPE_MEMORY_BARRIER,nullptr,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT|VK_ACCESS_TRANSFER_WRITE_BIT};
  d.vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,0,1,&before,0,nullptr,0,nullptr);
  VkBufferCopy copy{0,0,bytes};d.vkCmdCopyBuffer(cmd,buffers[0],buffers[1],1,&copy);
  VkMemoryBarrier after{VK_STRUCTURE_TYPE_MEMORY_BARRIER,nullptr,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT};
  d.vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,1,&after,0,nullptr,0,nullptr);
  if(!record("end",d.vkEndCommandBuffer(cmd)))return 1;
  VkFenceCreateInfo fc{VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};if(!record("fence",d.vkCreateFence(dev,&fc,nullptr,&fence)))return 1;
  VkQueue queue{};d.vkGetDeviceQueue(dev,family,0,&queue);VkSubmitInfo si{VK_STRUCTURE_TYPE_SUBMIT_INFO};si.commandBufferCount=1;si.pCommandBuffers=&cmd;
  const auto submit_rc=d.vkQueueSubmit(queue,1,&si,fence);
  if(!ProbeLifetime::Submitted(int(submit_rc),submitted,pending_ticket,[&](int rc){return record("submit",VkResult(rc));}))return 1;
  if(!record("wait_5s",d.vkWaitForFences(dev,1,&fence,VK_TRUE,5000000000ull)))return 1;
  complete=true;pending_ticket=false;
  if(!record("invalidate_GPU_writes",d.vkInvalidateMappedMemoryRanges(dev,1,&ranges[1])))return 1;
  for(size_t n=0;n<bytes;++n){unsigned char expected=(unsigned char)((n*37u)^(n>>8)^0xa5u);if(dst[n]!=expected){char line[160];snprintf(line,sizeof line,"ERROR GPU content offset=%zu expected=%u actual=%u",n,expected,dst[n]);return error(line);}}
  log.Put("PASS GPU copy all bytes verified; sampled BDA/host/map ranges exclude [fe000000,100000000). Global allocator reservation and full arena remain UNPROVEN.");return log.good?0:2;
 }();
 cleanup();if(!log.good)return 2;log.Put(status?"FINAL ERROR":"FINAL small_probe_PASS physical compatibility NOT_DECLARED");return log.good?status:2;
}
