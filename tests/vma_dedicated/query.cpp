#define VMA_IMPLEMENTATION
#define VMA_STATIC_VULKAN_FUNCTIONS 1
#define VMA_DYNAMIC_VULKAN_FUNCTIONS 0
#include <vk_mem_alloc.h>
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <array>
#include <cassert>
struct Observed { VkDeviceMemory handle{}; VkDeviceSize bytes{}; bool live{}; };
static std::array<Observed,64> observed;
static uint64_t allocations,frees;
static void VKAPI_PTR allocated(VmaAllocator,uint32_t,VkDeviceMemory memory,VkDeviceSize bytes,void*) {
 for(auto& a:observed)if(!a.live){a={memory,bytes,true};allocations++;return;}
 std::abort();
}
static void VKAPI_PTR freed(VmaAllocator,uint32_t,VkDeviceMemory memory,VkDeviceSize,void*) {
 for(auto& a:observed)if(a.live&&a.handle==memory){a.live=false;frees++;return;}
 std::abort();
}
static uint64_t live(){uint64_t n=0;for(auto& a:observed)n+=a.live;return n;}
static void check(VkResult r){if(r!=VK_SUCCESS){fprintf(stderr,"VK_FAILED=%d\n",r);std::abort();}}
struct Buffer {VkBuffer buffer{};VmaAllocation allocation{};};
static Buffer make(VmaAllocator a,VkDeviceSize bytes,VmaPool pool={},VmaAllocationCreateFlags flags=0){
 VkBufferCreateInfo ci{VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO};ci.size=bytes;ci.usage=VK_BUFFER_USAGE_STORAGE_BUFFER_BIT|VK_BUFFER_USAGE_TRANSFER_DST_BIT;ci.sharingMode=VK_SHARING_MODE_EXCLUSIVE;
 VmaAllocationCreateInfo aci{};aci.usage=VMA_MEMORY_USAGE_AUTO;aci.flags=flags;aci.pool=pool;
 Buffer b;check(vmaCreateBuffer(a,&ci,&aci,&b.buffer,&b.allocation,nullptr));return b;
}
static VmaAllocationInfo2 info(VmaAllocator a,Buffer b,const char *name,VmaAllocationCreateFlags flags){
 VmaAllocationInfo2 i{};vmaGetAllocationInfo2(a,b.allocation,&i);
 printf("{\"case\":\"%s\",\"flags_requested\":%u,\"dedicatedMemory\":%u,\"allocation_bytes\":%llu,\"block_bytes\":%llu,\"offset\":%llu,\"memory\":%llu}\n",name,flags,i.dedicatedMemory,(unsigned long long)i.allocationInfo.size,(unsigned long long)i.blockSize,(unsigned long long)i.allocationInfo.offset,(unsigned long long)(uintptr_t)i.allocationInfo.deviceMemory);return i;
}
static void stats(VmaAllocator a,const char *stage){VmaTotalStatistics s{};vmaCalculateStatistics(a,&s);assert(s.total.statistics.blockCount==live());printf("{\"stage\":\"%s\",\"observed_allocations\":%llu,\"observed_frees\":%llu,\"live_vulkan_memory\":%llu,\"vma_blocks\":%u,\"vma_allocations\":%u}\n",stage,(unsigned long long)allocations,(unsigned long long)frees,(unsigned long long)live(),s.total.statistics.blockCount,s.total.statistics.allocationCount);}
int main(){
 VkApplicationInfo app{VK_STRUCTURE_TYPE_APPLICATION_INFO};app.apiVersion=VK_API_VERSION_1_1;
 VkInstanceCreateInfo ici{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};ici.pApplicationInfo=&app;VkInstance instance{};check(vkCreateInstance(&ici,nullptr,&instance));uint32_t count=0;check(vkEnumeratePhysicalDevices(instance,&count,nullptr));assert(count);std::array<VkPhysicalDevice,16> physical{};assert(count<=physical.size());check(vkEnumeratePhysicalDevices(instance,&count,physical.data()));VkPhysicalDeviceProperties properties{};vkGetPhysicalDeviceProperties(physical[0],&properties);printf("{\"device\":\"%s\",\"driver\":%u}\n",properties.deviceName,properties.driverVersion);
 uint32_t queues=0;vkGetPhysicalDeviceQueueFamilyProperties(physical[0],&queues,nullptr);std::array<VkQueueFamilyProperties,32> q{};assert(queues<=q.size());vkGetPhysicalDeviceQueueFamilyProperties(physical[0],&queues,q.data());uint32_t family=0;while(family<queues&&!(q[family].queueFlags&VK_QUEUE_COMPUTE_BIT))family++;assert(family<queues);float priority=1;VkDeviceQueueCreateInfo queue{VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO};queue.queueFamilyIndex=family;queue.queueCount=1;queue.pQueuePriorities=&priority;VkDeviceCreateInfo dci{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO};dci.queueCreateInfoCount=1;dci.pQueueCreateInfos=&queue;VkDevice device{};check(vkCreateDevice(physical[0],&dci,nullptr,&device));
 VmaDeviceMemoryCallbacks cb{};cb.pfnAllocate=allocated;cb.pfnFree=freed;VmaAllocatorCreateInfo ac{};ac.instance=instance;ac.physicalDevice=physical[0];ac.device=device;ac.vulkanApiVersion=VK_API_VERSION_1_1;ac.preferredLargeHeapBlockSize=1048576;ac.pDeviceMemoryCallbacks=&cb;VmaAllocator allocator{};check(vmaCreateAllocator(&ac,&allocator));
 VkBufferCreateInfo bci{VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO};bci.size=65536;bci.usage=VK_BUFFER_USAGE_STORAGE_BUFFER_BIT;VmaAllocationCreateInfo allocci{};allocci.usage=VMA_MEMORY_USAGE_AUTO;uint32_t type=0;check(vmaFindMemoryTypeIndexForBufferInfo(allocator,&bci,&allocci,&type));VmaPoolCreateInfo pci{};pci.memoryTypeIndex=type;pci.blockSize=65536;pci.minBlockCount=1;pci.maxBlockCount=1;VmaPool pool{};check(vmaCreatePool(allocator,&pci,&pool));
 auto first=make(allocator,32768,pool);auto second=make(allocator,32768,pool);auto a=info(allocator,first,"pooled_0",0);auto b=info(allocator,second,"pooled_1",0);assert(!a.dedicatedMemory&&!b.dedicatedMemory&&a.allocationInfo.deviceMemory==b.allocationInfo.deviceMemory);stats(allocator,"two_pooled");
 vmaDestroyBuffer(allocator,first.buffer,first.allocation);vmaDestroyBuffer(allocator,second.buffer,second.allocation);stats(allocator,"pooled_objects_freed_block_retained");
 auto exact=make(allocator,65536,pool);auto e=info(allocator,exact,"pooled_equal_size_offset_zero",0);assert(!e.dedicatedMemory&&e.blockSize==e.allocationInfo.size&&e.allocationInfo.offset==0);vmaDestroyBuffer(allocator,exact.buffer,exact.allocation);
 auto forced=make(allocator,32768,{},VMA_ALLOCATION_CREATE_DEDICATED_MEMORY_BIT);auto f=info(allocator,forced,"forced_dedicated",VMA_ALLOCATION_CREATE_DEDICATED_MEMORY_BIT);assert(f.dedicatedMemory&&f.blockSize==f.allocationInfo.size);stats(allocator,"dedicated_live");uint64_t before=frees;vmaDestroyBuffer(allocator,forced.buffer,forced.allocation);assert(frees==before+1);stats(allocator,"dedicated_freed");
 auto automatic=make(allocator,8388608);auto aut=info(allocator,automatic,"automatic_policy_not_flag",0);assert(aut.dedicatedMemory);stats(allocator,"automatic_live");vmaDestroyBuffer(allocator,automatic.buffer,automatic.allocation);vmaDestroyPool(allocator,pool);stats(allocator,"all_resources_freed");vmaDestroyAllocator(allocator);assert(allocations==frees&&!live());vkDestroyDevice(device,nullptr);vkDestroyInstance(instance,nullptr);puts("VMA_DEDICATED_QUERY_AND_CALLBACK_COUNTS_PASS");
}
