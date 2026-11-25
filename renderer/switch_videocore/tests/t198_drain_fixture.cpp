// SPDX-License-Identifier: GPL-2.0-or-later
// Native Vulkan fixture, not a guest replay. The marked methods are extracted
// verbatim from emitted18/T196/T198 sources by test_t198_drain.py.
#define VMA_IMPLEMENTATION
#include <vk_mem_alloc.h>
#include "t198_prealloc_drain.h"
#include "t196_buffer_diag.h"
#include "lift_session.h"
#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <functional>
#include <memory>
#include <mutex>
#include <queue>
#include <unordered_map>
#include <cstring>
using u64=uint64_t;
constexpr u64 MiB=1024*1024;
VkDevice device; VkQueue queue; VkSemaphore timeline,gate; VmaAllocator allocator;
VkCommandPool command_pool; VkCommandBuffer command_buffer;
struct Master {
 u64 known{};
 u64 KnownGpuTick(){return known;}
 void Refresh(){assert(vkGetSemaphoreCounterValue(device,timeline,&known)==VK_SUCCESS);}
 bool IsFree(u64 tick){return known>=tick;}
};
struct Pending {std::function<void()> callback;u64 gpu_tick;};
class Scheduler {
public:
 std::recursive_mutex pending_ops_mutex;std::queue<Pending> pending_ops;Master master_semaphore;u64 current=1;
 u64 CurrentTick(){return current;} Master* GetMasterSemaphore(){return &master_semaphore;}
 void DeferOperation(std::function<void()> fn){pending_ops.push({std::move(fn),current});}
 void PopPendingOperations();
 bool held=false;
 void SubmitWait(bool hold=false){
  assert(vkEndCommandBuffer(command_buffer)==VK_SUCCESS);
  VkTimelineSemaphoreSubmitInfo ti{VK_STRUCTURE_TYPE_TIMELINE_SEMAPHORE_SUBMIT_INFO};ti.signalSemaphoreValueCount=1;ti.pSignalSemaphoreValues=&current;
  VkSubmitInfo si{VK_STRUCTURE_TYPE_SUBMIT_INFO};si.pNext=&ti;si.commandBufferCount=1;si.pCommandBuffers=&command_buffer;si.signalSemaphoreCount=1;si.pSignalSemaphores=&timeline;
  u64 gate_value=1;VkPipelineStageFlags stage=VK_PIPELINE_STAGE_ALL_COMMANDS_BIT;
  if(hold){ti.waitSemaphoreValueCount=1;ti.pWaitSemaphoreValues=&gate_value;si.waitSemaphoreCount=1;si.pWaitSemaphores=&gate;si.pWaitDstStageMask=&stage;}
  assert(vkQueueSubmit(queue,1,&si,{})==VK_SUCCESS);
  if(hold){held=true;return;}
  CompleteQueued();
 }
 void CompleteQueued(){
  if(held){VkSemaphoreSignalInfo signal{VK_STRUCTURE_TYPE_SEMAPHORE_SIGNAL_INFO};signal.semaphore=gate;signal.value=1;assert(vkSignalSemaphore(device,&signal)==VK_SUCCESS);held=false;}
  VkSemaphoreWaitInfo wi{VK_STRUCTURE_TYPE_SEMAPHORE_WAIT_INFO};wi.semaphoreCount=1;wi.pSemaphores=&timeline;wi.pValues=&current;
  assert(vkWaitSemaphores(device,&wi,UINT64_MAX)==VK_SUCCESS);++current;
  assert(vkResetCommandPool(device,command_pool,0)==VK_SUCCESS);
  VkCommandBufferBeginInfo begin{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};assert(vkBeginCommandBuffer(command_buffer,&begin)==VK_SUCCESS);
 }
};
// POP_BODY
struct BufferId {unsigned index;};
struct Buffer {
 VkBuffer handle{};VmaAllocation allocation{};u64 address{},bytes{};bool is_deleted=false;
 u64 SizeBytes(){return bytes;} u64 CpuAddr(){return address;}
 ~Buffer(){if(handle)vmaDestroyBuffer(allocator,handle,allocation);}
 VkResult Create(u64 addr,u64 size){
  address=addr;bytes=size;
  VkBufferCreateInfo ci{VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO};ci.size=size;ci.usage=0x201f3;
  VmaAllocationCreateInfo ai{};ai.flags=VMA_ALLOCATION_CREATE_DEDICATED_MEMORY_BIT|VMA_ALLOCATION_CREATE_WITHIN_BUDGET_BIT|VMA_ALLOCATION_CREATE_HOST_ACCESS_RANDOM_BIT;ai.usage=VMA_MEMORY_USAGE_AUTO_PREFER_DEVICE;ai.requiredFlags=VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT;
  t196_vma_begin(size);VkResult result=vmaCreateBuffer(allocator,&ci,&ai,&handle,&allocation,nullptr);t196_vma_end(result);return result;
 }
 void FillCPU(unsigned char pattern){void* data;assert(vmaMapMemory(allocator,allocation,&data)==VK_SUCCESS);memset(data,pattern,bytes);vmaFlushAllocation(allocator,allocation,0,VK_WHOLE_SIZE);vmaUnmapMemory(allocator,allocation);}
 bool Equals(unsigned char pattern,u64 offset,u64 count){void* data;assert(vmaMapMemory(allocator,allocation,&data)==VK_SUCCESS);vmaInvalidateAllocation(allocator,allocation,0,VK_WHOLE_SIZE);bool equal=true;for(u64 i=offset;i<offset+count;++i)equal&=static_cast<unsigned char*>(data)[i]==pattern;vmaUnmapMemory(allocator,allocation);return equal;}
};
struct Slots {
 std::unordered_map<unsigned,std::unique_ptr<Buffer>> values;
 Buffer& operator[](BufferId id){return *values.at(id.index);}
 void erase(BufferId id){assert(values.erase(id.index)==1);}
};
struct BufferCache {
 Scheduler& scheduler;Slots slot_buffers;std::unordered_map<u64,unsigned> owners;
 explicit BufferCache(Scheduler& s):scheduler(s){}
 void Unregister(BufferId id){auto& buffer=slot_buffers[id];assert(owners.at(buffer.CpuAddr())==id.index);owners.erase(buffer.CpuAddr());}
 void DeleteBuffer(BufferId);
 Buffer& Add(unsigned id,u64 address,u64 size){auto b=std::make_unique<Buffer>();assert(b->Create(address,size)==VK_SUCCESS);auto& ref=*b;slot_buffers.values.emplace(id,std::move(b));owners.emplace(address,id);t196_lifetime("create",id,address,size,scheduler.CurrentTick(),scheduler.master_semaphore.known,0);return ref;}
};
// DELETE_BODY
static void Setup(u64 budget){
 VkApplicationInfo app{VK_STRUCTURE_TYPE_APPLICATION_INFO};app.apiVersion=VK_API_VERSION_1_2;
 VkInstanceCreateInfo ici{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};ici.pApplicationInfo=&app;VkInstance instance;assert(vkCreateInstance(&ici,nullptr,&instance)==VK_SUCCESS);
 uint32_t count=1;VkPhysicalDevice physical;assert(vkEnumeratePhysicalDevices(instance,&count,&physical)==VK_SUCCESS);
 VkPhysicalDeviceProperties props;vkGetPhysicalDeviceProperties(physical,&props);fprintf(stderr,"GPU %s\n",props.deviceName);
 uint32_t qcount=0;vkGetPhysicalDeviceQueueFamilyProperties(physical,&qcount,nullptr);std::vector<VkQueueFamilyProperties> families(qcount);vkGetPhysicalDeviceQueueFamilyProperties(physical,&qcount,families.data());unsigned family=0;while(!(families.at(family).queueFlags&VK_QUEUE_GRAPHICS_BIT))++family;
 float priority=1;VkDeviceQueueCreateInfo qci{VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO};qci.queueFamilyIndex=family;qci.queueCount=1;qci.pQueuePriorities=&priority;
 VkPhysicalDeviceVulkan12Features features{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_2_FEATURES};features.timelineSemaphore=VK_TRUE;features.bufferDeviceAddress=VK_TRUE;
 VkDeviceCreateInfo dci{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO};dci.pNext=&features;dci.queueCreateInfoCount=1;dci.pQueueCreateInfos=&qci;assert(vkCreateDevice(physical,&dci,nullptr,&device)==VK_SUCCESS);vkGetDeviceQueue(device,family,0,&queue);
 VkSemaphoreTypeCreateInfo type{VK_STRUCTURE_TYPE_SEMAPHORE_TYPE_CREATE_INFO};type.semaphoreType=VK_SEMAPHORE_TYPE_TIMELINE;
 VkSemaphoreCreateInfo sci{VK_STRUCTURE_TYPE_SEMAPHORE_CREATE_INFO};sci.pNext=&type;assert(vkCreateSemaphore(device,&sci,nullptr,&timeline)==VK_SUCCESS);assert(vkCreateSemaphore(device,&sci,nullptr,&gate)==VK_SUCCESS);
 VkCommandPoolCreateInfo pci{VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO};pci.queueFamilyIndex=family;assert(vkCreateCommandPool(device,&pci,nullptr,&command_pool)==VK_SUCCESS);
 VkCommandBufferAllocateInfo cai{VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO};cai.commandPool=command_pool;cai.commandBufferCount=1;assert(vkAllocateCommandBuffers(device,&cai,&command_buffer)==VK_SUCCESS);
 VkCommandBufferBeginInfo begin{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};assert(vkBeginCommandBuffer(command_buffer,&begin)==VK_SUCCESS);
 VkDeviceSize limits[VK_MAX_MEMORY_HEAPS];for(auto& limit:limits)limit=budget;
 VmaVulkanFunctions functions{};functions.vkGetInstanceProcAddr=vkGetInstanceProcAddr;functions.vkGetDeviceProcAddr=vkGetDeviceProcAddr;functions.vkAllocateMemory=t196_wrap_allocate(vkAllocateMemory);functions.vkFreeMemory=T198::WrapFree(vkFreeMemory);
 VmaAllocatorCreateInfo aci{};aci.flags=VMA_ALLOCATOR_CREATE_BUFFER_DEVICE_ADDRESS_BIT;aci.physicalDevice=physical;aci.device=device;aci.instance=instance;aci.vulkanApiVersion=VK_API_VERSION_1_2;aci.pHeapSizeLimit=limits;aci.pVulkanFunctions=&functions;aci.pDeviceMemoryCallbacks=&T198::memory_callbacks;assert(vmaCreateAllocator(&aci,&allocator)==VK_SUCCESS);
}
int main(int argc,char**argv){
 assert(argc==4);assert(lift_session_reserve(argv[1],"00000000000000000000000000000198",1,2));t196_init();
 const u64 budget=strtoull(argv[2],nullptr,0)*MiB;const int completed=atoi(argv[3]);Setup(budget);
 Scheduler scheduler;BufferCache cache(scheduler);
 auto& old=cache.Add(1,0x400000,MiB);auto& source=cache.Add(2,0x400000,MiB); // replacement alias has its own owner below
 cache.owners[0x400000]=1;old.FillCPU(0x31);source.FillCPU(0);
 VkBufferCopy copy{0,0,MiB};vkCmdCopyBuffer(command_buffer,old.handle,source.handle,1,&copy);
 cache.DeleteBuffer({1});cache.owners[0x400000]=2;
 bool nested=false;scheduler.DeferOperation([&]{nested=true;T198::BeforeReserve(scheduler);});
 scheduler.SubmitWait(!completed);
 if(completed==2)scheduler.PopPendingOperations();
 VmaBudget budgets[VK_MAX_MEMORY_HEAPS]{};vmaGetHeapBudgets(allocator,budgets);fprintf(stderr,"VMA heap0 budget_estimate=%llu usage=%llu\n",(unsigned long long)budgets[0].budget,(unsigned long long)budgets[0].usage);
 const auto before=T198::Capture();T198::BeforeReserve(scheduler);const auto after=T198::Capture();
 Buffer replacement;const auto result=replacement.Create(0x400000,2*MiB);
 const auto reserve_peak=T198::Capture().peak;const auto drained=after.returned-before.returned;
 if(!completed){assert(drained==0 && cache.slot_buffers.values.count(1)==1 && !nested);scheduler.CompleteQueued();}
 if(result==VK_SUCCESS){
  vkCmdFillBuffer(command_buffer,replacement.handle,0,2*MiB,0xadadadad);
  VkMemoryBarrier barrier{VK_STRUCTURE_TYPE_MEMORY_BARRIER};barrier.srcAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT;barrier.dstAccessMask=VK_ACCESS_TRANSFER_READ_BIT|VK_ACCESS_TRANSFER_WRITE_BIT;
  vkCmdPipelineBarrier(command_buffer,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,0,1,&barrier,0,nullptr,0,nullptr);
  vkCmdCopyBuffer(command_buffer,source.handle,replacement.handle,1,&copy);
  cache.DeleteBuffer({2});scheduler.SubmitWait();scheduler.PopPendingOperations();
  assert(replacement.Equals(0x31,0,MiB)&&replacement.Equals(0xad,MiB,MiB));
  auto& reused=cache.Add(1,0x400000,MiB);reused.FillCPU(0x5c);scheduler.PopPendingOperations();
  assert(reused.Equals(0x5c,0,MiB)&&replacement.Equals(0x31,0,MiB));
 }else{scheduler.PopPendingOperations();assert(source.Equals(0x31,0,MiB));}
 printf("RESULT enabled=%d budget=%llu completed=%d returned=%llu peak=%llu reserve=%d contents=1 nested=%d errors=%llu\n",T198_PREALLOC_DRAIN,(unsigned long long)budget,completed,(unsigned long long)drained,(unsigned long long)reserve_peak,int(result),nested,(unsigned long long)T198::tracking_errors.load());
 // Fixture process exits after assertions; no game shutdown/lifetime claim.
}
