// SPDX-License-Identifier: GPL-2.0-or-later
// Real Vulkan/VMA images; scheduler completion is controlled, not a guest replay.
#define VMA_IMPLEMENTATION
#include <vk_mem_alloc.h>
#include "t249_oom_retry.h"
#include "t718_image_recovery.h"
#include <cassert>
#include <cstdio>
#include <string>
#include <vector>
#include <functional>
constexpr uint64_t MiB=1024*1024;
uint64_t Capacity=32*MiB, Baseline=T514::Limit-Capacity;
VkInstance inst; VkPhysicalDevice phys; VkDevice dev; VmaAllocator allocator; VmaPool pool;
uint64_t denied{}, driver_calls{}, last_denied{}, last_admitted{};
VKAPI_ATTR VkResult VKAPI_CALL Allocate(VkDevice d,const VkMemoryAllocateInfo* i,const VkAllocationCallbacks* c,VkDeviceMemory* m) {
 if(!T514::Reserve(i->allocationSize)){++denied;last_denied=i->allocationSize;*m=VK_NULL_HANDLE;return VK_ERROR_OUT_OF_DEVICE_MEMORY;}
 ++driver_calls;last_admitted=i->allocationSize;auto r=vkAllocateMemory(d,i,c,m);if(r!=VK_SUCCESS)T514::Release(i->allocationSize);return r;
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
 assert(argc==2);std::string mode=argv[1];
 if(mode=="bounds"){
  uint64_t visits=0, retires=0;
  auto walk=[&](auto visit){for(unsigned i=0;i<100000;++i){++visits;if(visit(i))break;}};
  auto s=T718::Collect<unsigned>(walk,[](unsigned){return T718::Current;},[&](unsigned){++retires;},[]{return uint64_t(0);});
  assert(s.scan_limited && s.visited==T718::MaxVisited && retires==0 && visits==T718::MaxVisited+1);
  uint64_t clock=0;
  s=T718::Collect<unsigned>(walk,[](unsigned){return T718::Safe;},[&](unsigned){++retires;},[&]{clock+=T718::BudgetNs/4;return clock;});
  assert(s.scan_limited && s.retire_limited && retires==0);
  unsigned reason=0;
  s=T718::Collect<unsigned>([](auto visit){visit(1);},[&](unsigned){return reason++?T718::Current:T718::Safe;},[&](unsigned){++retires;},[]{return uint64_t(0);});
  assert(s.candidates==1 && s.retired==0 && s.excluded[T718::Current]==1);
  puts("RESULT mode=bounds result=0 scan_bound=1 time_bound=1 recheck=1");return 0;
 }
 const bool exact=mode.starts_with("exact_");
 const bool wide=mode.find("64_")!=std::string::npos;
 const uint64_t requested=mode.ends_with("large")?67108864:44761088;
 if(exact){Capacity=(wide?64:32)*MiB+23756800;Baseline=T514::Limit-Capacity;}
 else if(mode=="wide"){Capacity=64*MiB;Baseline=T514::Limit-Capacity;}
 Setup();Scheduler scheduler;
 const unsigned image_count=(mode=="wide" || (exact && wide))?256:128;
 std::vector<Image> images(image_count);for(auto& i:images)assert(Create(i,256,256)==VK_SUCCESS);
 VmaStatistics initial{};vmaGetPoolStatistics(allocator,pool,&initial);
 assert(initial.blockCount==image_count/32 && initial.allocationCount==image_count && T514::committed==T514::Limit-(exact?23756800:0));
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
  for(unsigned i=1;i<image_count;i+=2)candidates.push_back(i);
  if(mode!="batch64" && mode!="pinned" && mode.find("fragmented")==std::string::npos)for(unsigned i=2;i<image_count;i+=2)candidates.push_back(i);
  auto stats=T718::Collect<unsigned>([&](auto visit){for(auto id:candidates)if(visit(id))break;},
   [&](unsigned id){
    if(mode.find("protected")!=std::string::npos && id%4==0)return T718::Current;
    if(mode.find("protected")!=std::string::npos && id%4==1)return T718::Download;
    if(mode.find("protected")!=std::string::npos && id%4==2)return T718::Modified;
    if(mode.find("protected")!=std::string::npos)return T718::Overlap;
    return T718::Safe;
   }, [&](unsigned id){
    ++evicted;scheduler.pending.push_back([&,id]{
     if(mode=="young" && T249::KeepYoung(T249::Epoch())){++T249::kept_young;return;}
     Destroy(images[id]);
    });
   });
  assert(stats.retired==evicted);
  if(mode=="protected")assert(stats.candidates==0 && stats.visited==127);

 }};
 scheduler.blocked=mode=="blocked";
 unsigned attempt_count=0;
 Image replacement;auto ci=CI(1024,1024);
 // Vulkan 1.2 fixture: query a temporary image without allocating its memory.
 VkImage query;assert(vkCreateImage(dev,&ci,nullptr,&query)==VK_SUCCESS);VkMemoryRequirements req{};
 vkGetImageMemoryRequirements(dev,query,&req);vkDestroyImage(dev,query,nullptr);
 if(exact)assert(T514::Limit-T514::committed.load()==23756800);
 VkBuffer buffer{};VmaAllocation ba{};
 auto attempt=[&]{++attempt_count;
 if(!exact)return Create(replacement,1024,1024);
 VkBufferCreateInfo bi{VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO};bi.size=requested;bi.usage=VK_BUFFER_USAGE_TRANSFER_DST_BIT;
 VmaAllocationCreateInfo ac{};ac.usage=VMA_MEMORY_USAGE_AUTO_PREFER_DEVICE;ac.flags=VMA_ALLOCATION_CREATE_DEDICATED_MEMORY_BIT;
 return vmaCreateBuffer(allocator,&bi,&ac,&buffer,&ba,nullptr);
 };
 auto wait=[&](uint64_t,uint64_t){return scheduler.blocked?VK_TIMEOUT:VK_SUCCESS;};
 VkResult result;
 if(mode=="callback"){T249::CallbackScope callback;result=T249::CreateWithRetry(&scheduler,allocator,exact?requested:req.size,attempt,wait);}
 else result=T249::CreateWithRetry(&scheduler,allocator,exact?requested:req.size,attempt,wait);
 assert(attempt_count==(mode=="callback"?1u:2u));
 assert(scheduler.flushes==(mode=="callback"?0u:1u));
 auto committed=T514::committed.load(),returned=T198::returned.load();
 VmaStatistics after{};vmaGetPoolStatistics(allocator,pool,&after);
 assert(images[0].image && images[0].allocation);
 if(exact){assert(evicted==(mode.find("protected")!=std::string::npos?0u:mode.find("fragmented")!=std::string::npos?image_count/2:image_count-1));assert(last_denied==requested);if(result==VK_SUCCESS)assert(last_admitted==requested);assert(result==((wide && mode.find("safe")!=std::string::npos)?VK_SUCCESS:VK_ERROR_OUT_OF_DEVICE_MEMORY));}
 else if(mode=="all_eligible" || mode=="wide")assert(result==VK_SUCCESS && returned>0 && evicted==image_count-1);
 else assert(result==VK_ERROR_OUT_OF_DEVICE_MEMORY && returned==0);
 if(mode=="batch64"||mode=="pinned")assert(after.blockCount==4 && after.allocationCount==64 && evicted==64);
 if(mode=="blocked"||mode=="young")assert(after.allocationCount==128);
 if(mode=="protected")assert(evicted==0 && after.allocationCount==128);
 if(mode=="callback")assert(evicted==0 && scheduler.flushes==0);
 printf("RESULT mode=%s result=%d requested=%llu initial_blocks=%u initial_allocations=%u after_blocks=%u after_allocations=%u committed=%llu returned=%llu evicted=%u denied=%llu driver_calls=%llu current_protected=1 first=%d retry=%d wait=%d freed=%llu kept_young=%llu\n",
 mode.c_str(),int(result),(unsigned long long)(exact?requested:req.size),initial.blockCount,initial.allocationCount,after.blockCount,after.allocationCount,
 (unsigned long long)committed,(unsigned long long)returned,evicted,(unsigned long long)denied,(unsigned long long)driver_calls,
 report.first,report.retry,report.wait,(unsigned long long)(report.allocs_before-report.allocs_after),(unsigned long long)report.kept_young);
 if(buffer)vmaDestroyBuffer(allocator,buffer,ba);Destroy(replacement);for(auto& i:images)Destroy(i);
 vmaDestroyPool(allocator,pool);vmaDestroyAllocator(allocator);
 assert(T198::live==0 && T198::tracking_errors==0 && T514::committed==Baseline);
 T514::Release(Baseline);vkDestroyDevice(dev,nullptr);vkDestroyInstance(inst,nullptr);
}
