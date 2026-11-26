// SPDX-License-Identifier: GPL-2.0-or-later
// Native Vulkan/VMA bank; ResolveOverlaps is extracted from the emitted19/T209 TU.
#define VMA_IMPLEMENTATION
#include <vk_mem_alloc.h>
#include "t209_growth.h"
#include "m2_buffer_allocation.h"
#include "t249_oom_retry.h"
#include <functional>
#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
#include <map>
#include <memory>
#include <chrono>
using u64=uint64_t;using u32=uint32_t;using VAddr=u64;using BufferId=int;
namespace boost::container {template<class T,int N>using small_vector=std::vector<T>;}
namespace Common {u64 DivCeil(u64 a,u64 n){return (a+n-1)/n;}}
constexpr u64 MiB=1024*1024;
bool force_required=false; unsigned requirements_calls=0;
VKAPI_ATTR void VKAPI_CALL Requirements(VkDevice d,const VkBufferMemoryRequirementsInfo2* i,VkMemoryRequirements2* o){
 vkGetBufferMemoryRequirements2(d,i,o);++requirements_calls;
 if(force_required)for(auto* p=(VkBaseOutStructure*)o->pNext;p;p=p->pNext)if(p->sType==VK_STRUCTURE_TYPE_MEMORY_DEDICATED_REQUIREMENTS)((VkMemoryDedicatedRequirements*)p)->requiresDedicatedAllocation=VK_TRUE;
}
uint64_t driver_calls=0;
VKAPI_ATTR VkResult VKAPI_CALL Allocate(VkDevice d,const VkMemoryAllocateInfo* i,const VkAllocationCallbacks* c,VkDeviceMemory* m){++driver_calls;return vkAllocateMemory(d,i,c,m);}
VkDevice device;VkQueue queue;VkSemaphore timeline,gate;VmaAllocator allocator;
VkCommandPool command_pool;VkCommandBuffer command_buffer;
struct Master {u64 current=1,known=0;u64 KnownGpuTick(){return known;} };
std::function<void()> drain=[]{};
struct Scheduler {
 Master master;u64 CurrentTick(){return master.current;} Master* GetMasterSemaphore(){return &master;}
 void Flush(){
  assert(vkEndCommandBuffer(command_buffer)==VK_SUCCESS);
  u64 tick=master.current++;
  VkTimelineSemaphoreSubmitInfo ti{VK_STRUCTURE_TYPE_TIMELINE_SEMAPHORE_SUBMIT_INFO};ti.signalSemaphoreValueCount=1;ti.pSignalSemaphoreValues=&tick;
  VkSubmitInfo si{VK_STRUCTURE_TYPE_SUBMIT_INFO};si.pNext=&ti;si.commandBufferCount=1;si.pCommandBuffers=&command_buffer;si.signalSemaphoreCount=1;si.pSignalSemaphores=&timeline;
  assert(vkQueueSubmit(queue,1,&si,{})==VK_SUCCESS);
  VkCommandBufferAllocateInfo ai{VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO};ai.commandPool=command_pool;ai.commandBufferCount=1;assert(vkAllocateCommandBuffers(device,&ai,&command_buffer)==VK_SUCCESS);
  VkCommandBufferBeginInfo begin{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};assert(vkBeginCommandBuffer(command_buffer,&begin)==VK_SUCCESS);
 }
 void PopPendingOperations(){assert(vkGetSemaphoreCounterValue(device,timeline,&master.known)==VK_SUCCESS);if(master.known==master.current-1)drain();T249::OnPop();}
} scheduler;
VkResult Wait(u64 tick,u64 timeout){VkSemaphoreWaitInfo wi{VK_STRUCTURE_TYPE_SEMAPHORE_WAIT_INFO};wi.semaphoreCount=1;wi.pSemaphores=&timeline;wi.pValues=&tick;return vkWaitSemaphores(device,&wi,timeout);}
struct MemoryTracker {static constexpr int MAX_CPU_PAGE_BITS=28;};
struct Buffer {
 u64 address,bytes;int score=0;bool is_picked=false;VkBuffer handle{};VmaAllocation allocation{};
 Buffer(u64 a,u64 n):address(a),bytes(n){}
 u64 CpuAddr()const{return address;}u64 SizeBytes()const{return bytes;}int StreamScore()const{return score;}
 ~Buffer(){if(handle)vmaDestroyBuffer(allocator,handle,allocation);}
 VkResult Create(){
  VkBufferCreateInfo ci{VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO};ci.size=bytes;ci.usage=0x201f3;
  VmaAllocationCreateInfo ai{};ai.flags=(M2_ENABLED ? 0 : VMA_ALLOCATION_CREATE_DEDICATED_MEMORY_BIT)|VMA_ALLOCATION_CREATE_WITHIN_BUDGET_BIT|VMA_ALLOCATION_CREATE_HOST_ACCESS_RANDOM_BIT;ai.usage=VMA_MEMORY_USAGE_AUTO_PREFER_DEVICE;ai.requiredFlags=VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT;
  auto attempt=[&](){return M2_ENABLED ? M2::CreateBuffer(allocator,&ci,&ai,&handle,&allocation,nullptr) : vmaCreateBuffer(allocator,&ci,&ai,&handle,&allocation,nullptr);};
  auto result=T249::CreateWithRetry(&scheduler,allocator,bytes,attempt,Wait);
  if(result==VK_SUCCESS){ VkBufferDeviceAddressInfo bda{VK_STRUCTURE_TYPE_BUFFER_DEVICE_ADDRESS_INFO};bda.buffer=handle;assert(vkGetBufferDeviceAddress(device,&bda)!=0); }
  return result;
 }
 void Fill(const std::vector<unsigned char>& guest){void* data;assert(vmaMapMemory(allocator,allocation,&data)==VK_SUCCESS);memcpy(data,guest.data()+address,bytes);vmaFlushAllocation(allocator,allocation,0,VK_WHOLE_SIZE);vmaUnmapMemory(allocator,allocation);}
 bool Equal(const std::vector<unsigned char>& expected){void* data;assert(vmaMapMemory(allocator,allocation,&data)==VK_SUCCESS);vmaInvalidateAllocation(allocator,allocation,0,VK_WHOLE_SIZE);bool same=!memcmp(data,expected.data()+address,bytes);vmaUnmapMemory(allocator,allocation);return same;}
};
struct BufferCache {
 static constexpr u64 CACHING_PAGESIZE=16384,DEVICE_PAGESIZE=16384;static constexpr int CACHING_PAGEBITS=14;
 struct OverlapResult{std::vector<int> ids;u64 begin,end;bool has_stream_leap=false;};
 struct Page{int buffer_id=0;};
 std::map<u64,Page> page_table;std::map<int,std::unique_ptr<Buffer>> slots;
 struct Slots {BufferCache* cache;Buffer& operator[](int id){return *cache->slots.at(id);}} slot_buffers{this};
 OverlapResult ResolveOverlaps(VAddr,u32);
};
// RESOLVE_BODY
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
 VmaVulkanFunctions functions{};functions.vkGetInstanceProcAddr=vkGetInstanceProcAddr;functions.vkGetDeviceProcAddr=vkGetDeviceProcAddr;functions.vkAllocateMemory=Allocate;
 VmaAllocatorCreateInfo aci{};aci.flags=VMA_ALLOCATOR_CREATE_BUFFER_DEVICE_ADDRESS_BIT;aci.physicalDevice=physical;aci.device=device;aci.instance=instance;aci.vulkanApiVersion=VK_API_VERSION_1_2;aci.preferredLargeHeapBlockSize=M2_ENABLED ? M2::BlockBytes : 0;aci.pHeapSizeLimit=limits;functions.vkGetBufferMemoryRequirements2KHR=Requirements;functions.vkFreeMemory=T198::WrapFree(vkFreeMemory);aci.pDeviceMemoryCallbacks=&T198::memory_callbacks;aci.pVulkanFunctions=&functions;assert(vmaCreateAllocator(&aci,&allocator)==VK_SUCCESS);
}

uint64_t peak_type[VK_MAX_MEMORY_TYPES]{},idle_type[VK_MAX_MEMORY_TYPES]{};
u64 Committed(){ VmaTotalStatistics stats{};vmaCalculateStatistics(allocator,&stats);for(unsigned i=0;i<VK_MAX_MEMORY_TYPES;++i){auto s=stats.memoryType[i].statistics;peak_type[i]=std::max(peak_type[i],s.blockBytes);idle_type[i]=std::max(idle_type[i],s.blockBytes-s.allocationBytes);}
VmaBudget heaps[VK_MAX_MEMORY_HEAPS]{};vmaGetHeapBudgets(allocator,heaps);const VkPhysicalDeviceMemoryProperties* props;vmaGetMemoryProperties(allocator,&props);u64 total=0;for(u32 i=0;i<props->memoryHeapCount;++i)total+=heaps[i].statistics.blockBytes;return total;}
int main(int argc,char**argv){
 if(argc==2){
  Setup(512*MiB);
  Buffer small(0,32768),other(32768,32768),large(0,40*MiB),required(0,32768);
  assert(small.Create()==VK_SUCCESS && other.Create()==VK_SUCCESS);
  VmaAllocationInfo2 a{},b{},c{},d{};
  vmaGetAllocationInfo2(allocator,small.allocation,&a);vmaGetAllocationInfo2(allocator,other.allocation,&b);
  assert(!a.dedicatedMemory && !b.dedicatedMemory && a.allocationInfo.deviceMemory==b.allocationInfo.deviceMemory);
  assert(large.Create()==VK_SUCCESS);vmaGetAllocationInfo2(allocator,large.allocation,&c);assert(c.dedicatedMemory);
  force_required=true;assert(required.Create()==VK_SUCCESS);vmaGetAllocationInfo2(allocator,required.allocation,&d);assert(d.dedicatedMemory && requirements_calls>0);
  printf("PASS shared small BDA; large dedicated; injected requiresDedicatedAllocation honored; requirements2_calls=%u\n",requirements_calls);return 0;
 }
 assert(argc==7);const bool returning=atoi(argv[6]);const int steps=atoi(argv[1]),batch=atoi(argv[2]);const u64 threshold=strtoull(argv[3],nullptr,0),budget=strtoull(argv[4],nullptr,0);const bool island=atoi(argv[5]);Setup(budget);
 std::vector<unsigned char> guest(32*MiB);for(u64 i=0;i<guest.size();++i)guest[i]=(i*17+(i>>12))&255;auto expected=guest;
 BufferCache cache;std::vector<int> retired;int next=1,allocations=0,fusions=0,failed_step=-1;u64 peak=0,copy_bytes=0,anticipation=0,pressure_allocations=0;int current=0;
 drain=[&]{for(int id:retired)cache.slots.erase(id);retired.clear();};
 auto flush=[&]{auto tick=scheduler.CurrentTick();scheduler.Flush();assert(Wait(tick,10000000000ull)==VK_SUCCESS);scheduler.PopPendingOperations();if(current)assert(cache.slots.at(current)->Equal(expected));};
 auto insert=[&](u64 address,u64 bytes,int score){int id=next++;auto b=std::make_unique<Buffer>(address,bytes);assert(b->Create()==VK_SUCCESS);++allocations;b->score=score;b->Fill(guest);peak=std::max(peak,Committed());cache.slots.emplace(id,std::move(b));for(u64 p=address/16384;p<(address+bytes)/16384;++p)cache.page_table[p].buffer_id=id;return id;};
 // Seed a hot source and an optional nearby island. The 17 score models prior
 // merges; subsequent requests drive actual score accumulation as upstream does.
 const u64 base=8*MiB;current=insert(base,32768,17);
 // A GPU-written marker must survive every copy, while guest backing stays older.
 vkCmdFillBuffer(command_buffer,cache.slots.at(current)->handle,0,4096,0xd7d7d7d7);memset(expected.data()+base,0xd7,4096);
 if(island)insert(base-1048576,32768,0);
 const auto started=std::chrono::steady_clock::now();
 for(int i=0;i<steps;++i){
  const u64 address=returning && i>=steps/2 ? base-16384*(i-steps/2+1) : base+16384*(i+1);const u64 wanted=32768;const int id=cache.page_table[address/16384].buffer_id;
  if(id){auto& old=*cache.slots.at(id);if(address>=old.address && address+wanted<=old.address+old.bytes){if((i+1)%batch==0)flush();continue;}}
  T209::PolicyScope policy(allocator,threshold,wanted);if(!T209::policy.allow)++pressure_allocations;
  auto overlap=cache.ResolveOverlaps(address,wanted);const auto required=T209::required;
  assert(overlap.begin<=required.begin && overlap.end>=required.end);anticipation+=(overlap.end-overlap.begin)-(required.end-required.begin);
  auto replacement=std::make_unique<Buffer>(overlap.begin,overlap.end-overlap.begin);++allocations;const auto result=replacement->Create();
  if(result!=VK_SUCCESS){failed_step=i;for(int old:overlap.ids)cache.slots.at(old)->is_picked=false;break;}
  peak=std::max(peak,Committed());replacement->Fill(guest);int new_id=next++;
  VkMemoryBarrier barrier{VK_STRUCTURE_TYPE_MEMORY_BARRIER};barrier.srcAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT|VK_ACCESS_HOST_WRITE_BIT;barrier.dstAccessMask=VK_ACCESS_TRANSFER_READ_BIT|VK_ACCESS_TRANSFER_WRITE_BIT;
  vkCmdPipelineBarrier(command_buffer,VK_PIPELINE_STAGE_ALL_COMMANDS_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,0,1,&barrier,0,nullptr,0,nullptr);
  for(int old_id:overlap.ids){auto& old=*cache.slots.at(old_id);VkBufferCopy copy{0,old.address-overlap.begin,old.bytes};vkCmdCopyBuffer(command_buffer,old.handle,replacement->handle,1,&copy);copy_bytes+=old.bytes;++fusions;if(!overlap.has_stream_leap)replacement->score+=old.score+1;retired.push_back(old_id);for(u64 p=old.address/16384;p<(old.address+old.bytes)/16384;++p)if(cache.page_table[p].buffer_id==old_id)cache.page_table[p].buffer_id=0;}
  cache.slots.emplace(new_id,std::move(replacement));for(u64 p=overlap.begin/16384;p<overlap.end/16384;++p)cache.page_table[p].buffer_id=new_id;current=new_id;
  if((i+1)%batch==0)flush();
 }
 flush();for(auto& [id,buffer]:cache.slots)assert(buffer->Equal(expected));const auto elapsed=std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now()-started).count();
 for(unsigned i=0;i<VK_MAX_MEMORY_TYPES;++i)if(peak_type[i])printf("TYPE index=%u peak=%llu idle_peak=%llu\n",i,(unsigned long long)peak_type[i],(unsigned long long)idle_type[i]);
 printf("M1 attempts=%llu recovered=%llu\n",(unsigned long long)T249::attempts.load(),(unsigned long long)T249::recovered.load());
 printf("DRIVER calls=%llu\n",(unsigned long long)driver_calls);
 printf("RESULT adaptive=%d steps=%d batch=%d threshold=%llu budget=%llu island=%d peak=%llu reserves=%d fusions=%d copied=%llu anticipation=%llu pressured=%llu failed_step=%d contents=1 elapsed_us=%lld\n",T209_ADAPTIVE_GROWTH,steps,batch,(unsigned long long)threshold,(unsigned long long)budget,island,(unsigned long long)peak,allocations,fusions,(unsigned long long)copy_bytes,(unsigned long long)anticipation,(unsigned long long)pressure_allocations,failed_step,(long long)elapsed);
}
