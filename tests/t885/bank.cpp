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
// New 80b-derived parameterization of the preserved T774 VMA fixture.
int main(int argc,char** argv) {
 assert(argc==3);std::string scenario=argv[1], collector=argv[2];
 assert(collector=="old64" || collector=="t718");
 const uint64_t margin=1359872, requested=22372352;
 const unsigned image_count=scenario=="retained32"?128:256;
 Capacity=(image_count/32)*8*MiB+margin;Baseline=T514::Limit-Capacity;
 Setup();Scheduler scheduler;
 std::vector<Image> images(image_count);
 for(auto& i:images)assert(Create(i,256,256)==VK_SUCCESS);
 VmaStatistics initial{};vmaGetPoolStatistics(allocator,pool,&initial);
 assert(initial.blockCount==image_count/32 && initial.allocationCount==image_count);
 assert(T514::Limit-T514::committed.load()==margin);
 auto classify=[&](unsigned id){
  if(id==0)return T718::Current;
  if(scenario=="protected")return T718::Reason(1+id%4);
  if(scenario=="fragmented" && id%2==0)return T718::Modified;
  return T718::Safe;
 };
 // Canonicalize actual Vulkan block handles; compare offsets, sizes, protections
 // and block membership between collectors, never unstable handle values.
 uint64_t layout=1469598103934665603ull;
 std::vector<VkDeviceMemory> blocks;
 auto hash=[&](uint64_t v){for(unsigned k=0;k<8;++k){layout^=(v>>(k*8))&255;layout*=1099511628211ull;}};
 for(unsigned id=0;id<image_count;++id){
  VmaAllocationInfo info{};vmaGetAllocationInfo(allocator,images[id].allocation,&info);
  auto it=std::find(blocks.begin(),blocks.end(),info.deviceMemory);
  unsigned block=it==blocks.end()?blocks.size():it-blocks.begin();if(it==blocks.end())blocks.push_back(info.deviceMemory);
  hash(id);hash(block);hash(info.offset);hash(info.size);hash(classify(id));
 }
 unsigned evicted=0;T718::Summary summary;uint64_t collector_ns=0;
 T249::EvictionScope scope{[&]{
  auto start=T718::Now();
  std::vector<unsigned> order;order.push_back(0);
  for(unsigned i=1;i<image_count;i+=2)order.push_back(i);
  for(unsigned i=2;i<image_count;i+=2)order.push_back(i);
  auto retire=[&](unsigned id){++evicted;scheduler.pending.push_back([&,id]{Destroy(images[id]);});};
  if(collector=="old64"){
   unsigned remaining=64;
   for(auto id:order){if(!remaining)break;++summary.visited;
    auto reason=classify(id);if(reason!=T718::Safe){++summary.excluded[reason];continue;}
    --remaining;retire(id);++summary.retired;
   }
  }else summary=T718::Collect<unsigned>([&](auto visit){for(auto id:order)if(visit(id))break;},classify,retire);
  collector_ns=T718::Now()-start;
 }};
 VkBuffer buffer{};VmaAllocation ba{};unsigned attempts=0;
 auto attempt=[&]{++attempts;VkBufferCreateInfo bi{VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO};bi.size=requested;bi.usage=VK_BUFFER_USAGE_TRANSFER_DST_BIT;
  VmaAllocationCreateInfo ac{};ac.usage=VMA_MEMORY_USAGE_AUTO_PREFER_DEVICE;ac.flags=VMA_ALLOCATION_CREATE_DEDICATED_MEMORY_BIT;
  return vmaCreateBuffer(allocator,&bi,&ac,&buffer,&ba,nullptr);
 };
 auto start=T718::Now();
 VkResult result=T249::CreateWithRetry(&scheduler,allocator,requested,attempt,[](uint64_t,uint64_t){return VK_SUCCESS;});
 uint64_t total_ns=T718::Now()-start;
 VmaStatistics after{};vmaGetPoolStatistics(allocator,pool,&after);
 assert(attempts==2 && scheduler.flushes==1 && report.wait==VK_SUCCESS);
 assert(images[0].image && images[0].allocation);
 for(unsigned id=0;id<image_count;++id)if(classify(id)!=T718::Safe)assert(images[id].image);
 assert(result==((collector=="t718" && scenario=="safe64")?VK_SUCCESS:VK_ERROR_OUT_OF_DEVICE_MEMORY));
 assert(last_denied==requested);if(result==VK_SUCCESS)assert(last_admitted==requested);
 assert(report.allocs_before-report.allocs_after==evicted);
 if(scenario=="protected" || scenario=="fragmented" || collector=="old64")assert(T198::returned==0);
 if(scenario=="retained32" && collector=="t718")assert(T198::returned==16*MiB && after.blockCount==2 && after.allocationCount==1);
 if(scenario=="safe64" && collector=="t718")assert(T198::returned==48*MiB && after.blockCount==2 && after.allocationCount==1);
 printf("RESULT scenario=%s collector=%s result=%d requested=%llu margin=%llu layout=%016llx initial_blocks=%u initial_allocations=%u after_blocks=%u after_allocations=%u returned=%llu freed=%u driver_live_before=%llu driver_live_after=%llu collector_ns=%llu recovery_ns=%llu total_ns=%llu visited=%llu scan_limited=%u retire_limited=%u protected_intact=1 first=%d retry=%d\n",
 scenario.c_str(),collector.c_str(),int(result),(unsigned long long)requested,(unsigned long long)margin,(unsigned long long)layout,
 initial.blockCount,initial.allocationCount,after.blockCount,after.allocationCount,(unsigned long long)T198::returned.load(),evicted,
 (unsigned long long)report.before.live,(unsigned long long)report.after.live,(unsigned long long)collector_ns,(unsigned long long)report.duration_ns,(unsigned long long)total_ns,
 (unsigned long long)summary.visited,unsigned(summary.scan_limited),unsigned(summary.retire_limited),report.first,report.retry);
 if(buffer)vmaDestroyBuffer(allocator,buffer,ba);for(auto& i:images)Destroy(i);
 vmaDestroyPool(allocator,pool);vmaDestroyAllocator(allocator);
 assert(T198::live==0 && T198::tracking_errors==0 && T514::committed==Baseline);
 T514::Release(Baseline);assert(T514::committed==0);vkDestroyDevice(dev,nullptr);vkDestroyInstance(inst,nullptr);
}
