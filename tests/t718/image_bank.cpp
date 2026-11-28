// SPDX-License-Identifier: GPL-2.0-or-later
// Real Vulkan/VMA images; scheduler completion is controlled, not a guest replay.
#define VMA_IMPLEMENTATION
#include <vk_mem_alloc.h>
#include "t249_oom_retry.h"
#include <cassert>
#include <cstdio>
#include <string>
#include <vector>
#include <functional>
constexpr uint64_t MiB=1024*1024, Capacity=32*MiB, Baseline=T514::Limit-Capacity;
VkInstance inst; VkPhysicalDevice phys; VkDevice dev; VmaAllocator allocator; VmaPool pool;
uint64_t denied{}, driver_calls{};
VKAPI_ATTR VkResult VKAPI_CALL Allocate(VkDevice d,const VkMemoryAllocateInfo* i,const VkAllocationCallbacks* c,VkDeviceMemory* m) {
 if(!T514::Reserve(i->allocationSize)){++denied;*m=VK_NULL_HANDLE;return VK_ERROR_OUT_OF_DEVICE_MEMORY;}
 ++driver_calls;auto r=vkAllocateMemory(d,i,c,m);if(r!=VK_SUCCESS)T514::Release(i->allocationSize);return r;
}
T249::Report report{};
namespace T249 { void t249_record(const Report& r){report=r;} }
extern "C" int t272_mark(const char*,const char*,uintptr_t,int32_t,uint64_t,uintptr_t){return 0;}
struct Master {uint64_t known=0;uint64_t KnownGpuTick(){return known;}};
struct Scheduler {
 Master master; uint64_t tick=1; unsigned flushes=0; bool blocked=false;
 std::vector<std::function<void()>> pending;
 uint64_t CurrentTick(){return tick;}
 Master* GetMasterSemaphore(){return &master;}
 void Flush(){++flushes;++tick;if(!blocked)master.known=tick-1;}
 void PopPendingOperations(){if(master.known) {auto p=std::move(pending);pending.clear();for(auto& f:p)f();}}
};
struct Image {VkImage image{};VmaAllocation allocation{};};
VkImageCreateInfo CI(uint32_t w,uint32_t h) {
 VkImageCreateInfo ci{VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO};ci.imageType=VK_IMAGE_TYPE_2D;
 ci.format=VK_FORMAT_R8G8B8A8_UNORM;ci.extent={w,h,1};ci.mipLevels=1;ci.arrayLayers=1;
 ci.samples=VK_SAMPLE_COUNT_1_BIT;ci.tiling=VK_IMAGE_TILING_OPTIMAL;
 ci.usage=VK_IMAGE_USAGE_SAMPLED_BIT|VK_IMAGE_USAGE_TRANSFER_DST_BIT;return ci;
}
VkResult Create(Image& image,uint32_t w,uint32_t h) {
 auto ci=CI(w,h);VmaAllocationCreateInfo ai{};ai.pool=pool;ai.usage=VMA_MEMORY_USAGE_AUTO_PREFER_DEVICE;
 ai.flags=VMA_ALLOCATION_CREATE_WITHIN_BUDGET_BIT;
 return vmaCreateImage(allocator,&ci,&ai,&image.image,&image.allocation,nullptr);
}
void Destroy(Image& i){if(i.image){vmaDestroyImage(allocator,i.image,i.allocation);i={};}}
void Setup() {
 VkApplicationInfo app{VK_STRUCTURE_TYPE_APPLICATION_INFO};app.apiVersion=VK_API_VERSION_1_2;
 VkInstanceCreateInfo ici{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};ici.pApplicationInfo=&app;
 assert(vkCreateInstance(&ici,nullptr,&inst)==VK_SUCCESS);
 uint32_t n=1;assert(vkEnumeratePhysicalDevices(inst,&n,&phys)==VK_SUCCESS);
 float priority=1;VkDeviceQueueCreateInfo qi{VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO};qi.queueFamilyIndex=0;qi.queueCount=1;qi.pQueuePriorities=&priority;
 VkDeviceCreateInfo di{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO};di.queueCreateInfoCount=1;di.pQueueCreateInfos=&qi;
 assert(vkCreateDevice(phys,&di,nullptr,&dev)==VK_SUCCESS);
 T514::enabled=true;assert(T514::Reserve(Baseline));
 VmaVulkanFunctions fn{};fn.vkGetInstanceProcAddr=vkGetInstanceProcAddr;fn.vkGetDeviceProcAddr=vkGetDeviceProcAddr;
 fn.vkAllocateMemory=Allocate;fn.vkFreeMemory=T198::WrapFree(vkFreeMemory);
 VmaAllocatorCreateInfo ai{};ai.instance=inst;ai.physicalDevice=phys;ai.device=dev;ai.vulkanApiVersion=VK_API_VERSION_1_2;
 ai.pVulkanFunctions=&fn;ai.pDeviceMemoryCallbacks=&T198::memory_callbacks;
 assert(vmaCreateAllocator(&ai,&allocator)==VK_SUCCESS);
 auto ci=CI(256,256);VmaAllocationCreateInfo ac{};ac.usage=VMA_MEMORY_USAGE_AUTO_PREFER_DEVICE;
 uint32_t type;assert(vmaFindMemoryTypeIndexForImageInfo(allocator,&ci,&ac,&type)==VK_SUCCESS);
 VmaPoolCreateInfo pi{};pi.memoryTypeIndex=type;pi.blockSize=8*MiB;
 assert(vmaCreatePool(allocator,&pi,&pool)==VK_SUCCESS);
}
int main(int argc,char** argv) {
 assert(argc==2);std::string mode=argv[1];Setup();Scheduler scheduler;
 std::vector<Image> images(128);for(auto& i:images)assert(Create(i,256,256)==VK_SUCCESS);
 VmaStatistics initial{};vmaGetPoolStatistics(allocator,pool,&initial);
 assert(initial.blockCount==4 && initial.allocationCount==128 && T514::committed==T514::Limit);
 if(mode=="empty_retained") {
  for(auto& i:images)Destroy(i);
  VmaStatistics stats{};vmaGetPoolStatistics(allocator,pool,&stats);
  assert(stats.blockCount==1 && stats.allocationCount==0);
  assert(T514::committed==Baseline+8*MiB && T198::live==8*MiB);
  puts("RESULT mode=empty_retained result=0 after_blocks=1 after_allocations=0 retained_empty_bytes=8388608 returned=25165824");
  vmaDestroyPool(allocator,pool);vmaDestroyAllocator(allocator);
  assert(T198::live==0 && T198::tracking_errors==0 && T514::committed==Baseline);
  T514::Release(Baseline);vkDestroyDevice(dev,nullptr);vkDestroyInstance(inst,nullptr);return 0;
 }
 unsigned evicted=0;
 T249::EvictionScope scope{[&]{
  // Odd slots are deliberately interleaved inside every VMA block. Slot 0
  // represents an image used by the current draw and is always protected.
  std::vector<unsigned> candidates;
  for(unsigned i=1;i<128;i+=2)candidates.push_back(i);
  if(mode!="batch64" && mode!="pinned")for(unsigned i=2;i<128;i+=2)candidates.push_back(i);
  for(auto id:candidates) {
   ++evicted;scheduler.pending.push_back([&,id]{
    if(mode=="young" && T249::KeepYoung(T249::Epoch())){++T249::kept_young;return;}
    Destroy(images[id]);
   });
  }
 }};
 scheduler.blocked=mode=="blocked";
 Image replacement;auto ci=CI(1024,1024);
 // Vulkan 1.2 fixture: query a temporary image without allocating its memory.
 VkImage query;assert(vkCreateImage(dev,&ci,nullptr,&query)==VK_SUCCESS);VkMemoryRequirements req{};
 vkGetImageMemoryRequirements(dev,query,&req);vkDestroyImage(dev,query,nullptr);
 auto attempt=[&]{return Create(replacement,1024,1024);};
 auto wait=[&](uint64_t,uint64_t){return scheduler.blocked?VK_TIMEOUT:VK_SUCCESS;};
 VkResult result;
 if(mode=="callback"){T249::CallbackScope callback;result=T249::CreateWithRetry(&scheduler,allocator,req.size,attempt,wait);}
 else result=T249::CreateWithRetry(&scheduler,allocator,req.size,attempt,wait);
 auto committed=T514::committed.load(),returned=T198::returned.load();
 VmaStatistics after{};vmaGetPoolStatistics(allocator,pool,&after);
 assert(images[0].image && images[0].allocation);
 if(mode=="all_eligible")assert(result==VK_SUCCESS && returned>0 && evicted==127);
 else assert(result==VK_ERROR_OUT_OF_DEVICE_MEMORY && returned==0);
 if(mode=="batch64"||mode=="pinned")assert(after.blockCount==4 && after.allocationCount==64 && evicted==64);
 if(mode=="blocked"||mode=="young")assert(after.allocationCount==128);
 if(mode=="callback")assert(evicted==0 && scheduler.flushes==0);
 printf("RESULT mode=%s result=%d requested=%llu initial_blocks=%u initial_allocations=%u after_blocks=%u after_allocations=%u committed=%llu returned=%llu evicted=%u denied=%llu driver_calls=%llu current_protected=1 first=%d retry=%d wait=%d freed=%llu kept_young=%llu\n",
 mode.c_str(),int(result),(unsigned long long)req.size,initial.blockCount,initial.allocationCount,after.blockCount,after.allocationCount,
 (unsigned long long)committed,(unsigned long long)returned,evicted,(unsigned long long)denied,(unsigned long long)driver_calls,
 report.first,report.retry,report.wait,(unsigned long long)(report.allocs_before-report.allocs_after),(unsigned long long)report.kept_young);
 Destroy(replacement);for(auto& i:images)Destroy(i);
 vmaDestroyPool(allocator,pool);vmaDestroyAllocator(allocator);
 assert(T198::live==0 && T198::tracking_errors==0 && T514::committed==Baseline);
 T514::Release(Baseline);vkDestroyDevice(dev,nullptr);vkDestroyInstance(inst,nullptr);
}
