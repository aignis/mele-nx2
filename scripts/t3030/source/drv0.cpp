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
#include "sample.h"
#include "driver_identity.h"
static bool pending_ticket=false;
extern "C" bool timestamp_pending_ticket(){return pending_ticket;}
extern "C" int timestamp_probe(VkPhysicalDevice pd,VkDevice dev,uint32_t family,const char* path){
 using Selfcheck132::Journal;Journal log(path);if(!log.good)return 2;
 auto& d=VULKAN_HPP_DEFAULT_DISPATCHER;
 auto record=[&](const char* stage,VkResult rc){char line[256];snprintf(line,sizeof line,"T3030 stage=%s VkResult=%d",stage,int(rc));return log.Put(line)&&rc==VK_SUCCESS;};
 auto error=[&](const char* why){log.Put(why);return 1;};
 VkPhysicalDeviceProperties prop{};d.vkGetPhysicalDeviceProperties(pd,&prop);
 char identity[512];snprintf(identity,sizeof identity,"T3030 START device=%s vendor=%x device=%x driver=%u api=%u; bounded small allocation test, NOT full 3758096384-byte arena validation",prop.deviceName,prop.vendorID,prop.deviceID,prop.driverVersion,prop.apiVersion);log.Put(identity);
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
 VkCommandPool pool{};VkQueryPool queries{};VkFence fence{};bool submitted=false,complete=false;
 auto cleanup=[&](){
  // Never free resources referenced by an uncompleted submission. Main watchdog bounds device destruction.
  if(ProbeLifetime::Retain(submitted,complete))return;
  if(queries)d.vkDestroyQueryPool(dev,queries,nullptr);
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
   char line[256];snprintf(line,sizeof line,"T3030 buffer=%d bytes=%zu req=%llu type=%u flags=%x BDA=%llx mapped=%p hole_overlap=%d",i,bytes,(unsigned long long)ai.allocationSize,type,mp.memoryTypes[type].propertyFlags,(unsigned long long)va,mapped[i],!outside(va,bytes));log.Put(line);
   if(!va||!outside(va,bytes)||!outside((uintptr_t)mapped[i],ai.allocationSize))return error("ERROR allocated range intersects VA hole or zero BDA");
  }
  uint32_t family_count=0;d.vkGetPhysicalDeviceQueueFamilyProperties(pd,&family_count,nullptr);
  if(family_count>64||family>=family_count)return error("ERROR timestamp queue family bounds");
  VkQueueFamilyProperties families[64]{};d.vkGetPhysicalDeviceQueueFamilyProperties(pd,&family_count,families);
  const unsigned valid_bits=families[family].timestampValidBits;const double period=prop.limits.timestampPeriod;
  if(!valid_bits||valid_bits>64||!(period>0))return error("ERROR invalid timestamp bits/period");
  {char line[256];snprintf(line,sizeof line,"T3030 timestampValidBits=%u timestampPeriod_ns=%.12g guest_hz=800000000 slots=0,1 epochs=18",valid_bits,period);log.Put(line);}
  if(!d.vkCreateQueryPool||!d.vkCmdResetQueryPool||!d.vkCmdWriteTimestamp||!d.vkGetQueryPoolResults)return error("ERROR timestamp entrypoint unavailable");
  VkQueryPoolCreateInfo qc{VK_STRUCTURE_TYPE_QUERY_POOL_CREATE_INFO};qc.queryType=VK_QUERY_TYPE_TIMESTAMP;qc.queryCount=2;
  if(!record("query_pool",d.vkCreateQueryPool(dev,&qc,nullptr,&queries)))return 1;
  VkCommandPoolCreateInfo pc{VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,nullptr,0,family};
  if(!record("command_pool",d.vkCreateCommandPool(dev,&pc,nullptr,&pool)))return 1;
  VkCommandBuffer cmd{};VkCommandBufferAllocateInfo ca{VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,nullptr,pool,VK_COMMAND_BUFFER_LEVEL_PRIMARY,1};
  if(!record("command_buffer",d.vkAllocateCommandBuffers(dev,&ca,&cmd)))return 1;
  VkFenceCreateInfo fc{VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};if(!record("fence",d.vkCreateFence(dev,&fc,nullptr,&fence)))return 1;
  VkQueue queue{};d.vkGetDeviceQueue(dev,family,0,&queue);
  VkMappedMemoryRange ranges[2]={{VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE,nullptr,mem[0],0,VK_WHOLE_SIZE},{VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE,nullptr,mem[1],0,VK_WHOLE_SIZE}};
  auto* src=(unsigned char*)host;auto* dst=(unsigned char*)mapped[1];
  T2720::Ring<2> slots;T2720::Clock clock;
  for(uint64_t epoch=1;epoch<=18;++epoch){
   const unsigned separation_ms=epoch<=9?100:500;
   if(epoch!=1&&epoch!=10)svcSleepThread(uint64_t(separation_ms)*1000000);
   // Reuse is legal only after prior ticket completed AND results were consumed.
   if(submitted&&!complete)return error("ERROR reset before ticket completion");
   if(!record("reset_command_pool",d.vkResetCommandPool(dev,pool,0)))return 1;
   if(!record("reset_fence",d.vkResetFences(dev,1,&fence)))return 1;
   submitted=false;complete=false;
   for(size_t n=0;n<bytes;++n)src[n]=(unsigned char)((n*37u)^(n>>8)^0xa5u^epoch);
   memset(dst,0,bytes);
   if(!record("flush_host_writes",d.vkFlushMappedMemoryRanges(dev,2,ranges)))return 1;
   const auto start_slot=slots.Reserve(epoch,0,epoch),end_slot=slots.Reserve(epoch,8,epoch);
   if(start_slot!=0||end_slot!=1)return error("ERROR unexpected query slot");
   VkCommandBufferBeginInfo begin{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO,nullptr,VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT};
   if(!record("begin",d.vkBeginCommandBuffer(cmd,&begin)))return 1;
   d.vkCmdResetQueryPool(cmd,queries,0,2);
   VkMemoryBarrier before{VK_STRUCTURE_TYPE_MEMORY_BARRIER,nullptr,VK_ACCESS_HOST_WRITE_BIT,VK_ACCESS_TRANSFER_READ_BIT|VK_ACCESS_TRANSFER_WRITE_BIT};
   d.vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_HOST_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,0,1,&before,0,nullptr,0,nullptr);
   d.vkCmdWriteTimestamp(cmd,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,queries,start_slot);
   VkBufferCopy copy{0,0,bytes};d.vkCmdCopyBuffer(cmd,buffers[0],buffers[1],1,&copy);
   d.vkCmdWriteTimestamp(cmd,VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT,queries,end_slot);
   VkMemoryBarrier after{VK_STRUCTURE_TYPE_MEMORY_BARRIER,nullptr,VK_ACCESS_TRANSFER_WRITE_BIT,VK_ACCESS_HOST_READ_BIT};
   d.vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,1,&after,0,nullptr,0,nullptr);
   if(!record("end",d.vkEndCommandBuffer(cmd)))return 1;
   VkSubmitInfo si{VK_STRUCTURE_TYPE_SUBMIT_INFO};si.commandBufferCount=1;si.pCommandBuffers=&cmd;
   const uint64_t cpu_before_tick=armGetSystemTick();
   const auto submit_rc=d.vkQueueSubmit(queue,1,&si,fence);
   if(!ProbeLifetime::Submitted(int(submit_rc),submitted,pending_ticket,[&](int rc){return record("submit",VkResult(rc));}))return 1;
   uint64_t early[4]{};auto early_rc=d.vkGetQueryPoolResults(dev,queries,0,2,sizeof early,early,2*sizeof(uint64_t),VK_QUERY_RESULT_64_BIT|VK_QUERY_RESULT_WITH_AVAILABILITY_BIT);
   auto early_ticket=d.vkGetFenceStatus(dev,fence);
   {char line[256];snprintf(line,sizeof line,"T3030 EARLY epoch=%llu generation=%llu ticket=%llu query_rc=%d available=%llu,%llu fence_rc=%d publication=withheld",(unsigned long long)epoch,(unsigned long long)slots.slots[0].generation,(unsigned long long)epoch,int(early_rc),(unsigned long long)early[1],(unsigned long long)early[3],int(early_ticket));log.Put(line);}
   if(early_rc!=VK_SUCCESS&&early_rc!=VK_NOT_READY)return error("ERROR early query result");
   if(early_ticket!=VK_SUCCESS&&early_ticket!=VK_NOT_READY)return error("ERROR early ticket result");
   const auto wait_rc=d.vkWaitForFences(dev,1,&fence,VK_TRUE,5000000000ull);
   const uint64_t cpu_after_tick=armGetSystemTick();
   if(!record("wait_ticket_5s",wait_rc))return 1;
   complete=true;pending_ticket=false;
   if(d.vkGetFenceStatus(dev,fence)!=VK_SUCCESS)return error("ERROR ticket status after successful wait");
   uint64_t values[4]{};bool ready=false;
   for(unsigned attempt=0;attempt<500;++attempt){
    const auto rc=d.vkGetQueryPoolResults(dev,queries,0,2,sizeof values,values,2*sizeof(uint64_t),VK_QUERY_RESULT_64_BIT|VK_QUERY_RESULT_WITH_AVAILABILITY_BIT);
    if(rc==VK_SUCCESS&&values[1]&&values[3]){ready=true;break;}
    if(rc!=VK_SUCCESS&&rc!=VK_NOT_READY)return error("ERROR query result after ticket");
    svcSleepThread(1000000);
   }
   if(!ready)return error("ERROR queries unavailable after ticket; no publication");
   slots.Check(0,epoch,epoch);slots.Check(1,epoch,epoch);
   // Same physical queries, deliberately second CPU publication. Never re-record.
   // No artificial publication delay: spacing is applied before the next submission.
   uint64_t delayed[4]{};auto rc=d.vkGetQueryPoolResults(dev,queries,0,2,sizeof delayed,delayed,2*sizeof(uint64_t),VK_QUERY_RESULT_64_BIT|VK_QUERY_RESULT_WITH_AVAILABILITY_BIT);
   if(rc!=VK_SUCCESS||!delayed[1]||!delayed[3]||delayed[0]!=values[0]||delayed[2]!=values[2])return error("ERROR identical queries changed after publication delay");
   TimestampProbe::Samples first{values[0],values[1],values[2],values[3]},second{delayed[0],delayed[1],delayed[2],delayed[3]};
   TimestampProbe::Interval interval{};
   if(!TimestampProbe::Ready(complete,true,first)||!TimestampProbe::CompareAndAdvance(clock,first,second,valid_bits,period,interval))return error("ERROR delta changed with CPU publication delay");
   if(!interval.delta)return error("ERROR zero elapsed GPU timestamp for nonempty copy");
   if(!record("invalidate_GPU_writes",d.vkInvalidateMappedMemoryRanges(dev,1,&ranges[1])))return 1;
   for(size_t n=0;n<bytes;++n){const auto expected=(unsigned char)((n*37u)^(n>>8)^0xa5u^epoch);if(dst[n]!=expected||src[n]!=expected)return error("ERROR GPU content mismatch");}
   char line[512];snprintf(line,sizeof line,"T3030 PUBLISH epoch=%llu generation=%llu slots=0,1 destinations=probe_local_0,8 ticket=%llu completed=1 availability=1,1 raw=%llu,%llu guest800=%llu,%llu delta=%llu delayed_delta=%llu delay_cpu_ns=0 bytes_verified=%zu",(unsigned long long)epoch,(unsigned long long)slots.slots[0].generation,(unsigned long long)epoch,(unsigned long long)values[0],(unsigned long long)values[2],(unsigned long long)interval.start,(unsigned long long)interval.end,(unsigned long long)interval.delta,(unsigned long long)interval.delayed_delta,bytes);
   if(!log.Put(line))return 2;
   // Label represents ordered local publication, never a guest-controller write.
   if(!log.Put("T3030 LABEL after start/end; same-query delayed delta invariant PASS"))return 2;
   char scale[1024];snprintf(scale,sizeof scale,"SCALE {\"epoch\":%llu,\"separation_ms\":%u,\"cpu_before_tick\":%llu,\"cpu_after_tick\":%llu,\"cpu_before_ns\":%llu,\"cpu_after_ns\":%llu,\"gpu_start\":%llu,\"gpu_end\":%llu,\"period_ns\":%.17g,\"valid_bits\":%u,\"driver_sha256\":\"%s\",\"completed\":true}",(unsigned long long)epoch,separation_ms,(unsigned long long)cpu_before_tick,(unsigned long long)cpu_after_tick,(unsigned long long)armTicksToNs(cpu_before_tick),(unsigned long long)armTicksToNs(cpu_after_tick),(unsigned long long)values[0],(unsigned long long)values[2],period,valid_bits,T3030_DRIVER_SHA256);
   if(!log.Put(scale))return 2;
   slots.Release(0);slots.Release(1);
  }
  // Synthetic wrap supplements physical values: hardware wrap is not forced.
  T2720::Clock wrap;const auto w0=wrap.Convert(250,8,2.5),w1=wrap.Convert(14,8,2.5);
  if(w1-w0!=40)return error("ERROR synthetic wrap conversion");
  log.Put("PASS real Vulkan timestamp copy probe; 18 completed tickets/reuses; identical-query delayed deltas; synthetic 8-bit wrap=40 guest ticks. Guest reader acquisition and physical compatibility NOT_DECLARED.");return log.good?0:2;
 }();
 cleanup();if(!log.good)return 2;log.Put(status?"FINAL ERROR":"FINAL timestamp_probe_PASS physical compatibility NOT_DECLARED");return log.good?status:2;
}
