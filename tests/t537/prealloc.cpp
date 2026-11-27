#define VMA_IMPLEMENTATION
#include <vk_mem_alloc.h>
#include <cstdio>
#include <cassert>
int main(){
 VkApplicationInfo app{VK_STRUCTURE_TYPE_APPLICATION_INFO};app.apiVersion=VK_API_VERSION_1_2;
 VkInstanceCreateInfo ici{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};ici.pApplicationInfo=&app;
 VkInstance instance;assert(vkCreateInstance(&ici,nullptr,&instance)==VK_SUCCESS);
 uint32_t n=1;VkPhysicalDevice phys;assert(vkEnumeratePhysicalDevices(instance,&n,&phys)==VK_SUCCESS);
 float priority=1;VkDeviceQueueCreateInfo q{VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO};q.queueFamilyIndex=0;q.queueCount=1;q.pQueuePriorities=&priority;
 VkDeviceCreateInfo d{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO};d.queueCreateInfoCount=1;d.pQueueCreateInfos=&q;
 VkDevice device;assert(vkCreateDevice(phys,&d,nullptr,&device)==VK_SUCCESS);
 VmaAllocatorCreateInfo ci{};ci.instance=instance;ci.physicalDevice=phys;ci.device=device;ci.vulkanApiVersion=VK_API_VERSION_1_2;ci.preferredLargeHeapBlockSize=64ull*1024*1024;
 VmaAllocator a;assert(vmaCreateAllocator(&ci,&a)==VK_SUCCESS);
 VkMemoryRequirements req{32ull*1024*1024,256,1};VmaAllocationCreateInfo ac{};ac.memoryTypeBits=1;VmaAllocation warm{};
 assert(vmaAllocateMemory(a,&req,&ac,&warm,nullptr)==VK_SUCCESS);vmaFreeMemory(a,warm);
 VmaTotalStatistics stats{};vmaCalculateStatistics(a,&stats);
 printf("T537_PREALLOC blocks=%u bytes=%llu\n",stats.total.statistics.blockCount,(unsigned long long)stats.total.statistics.blockBytes);
 assert(stats.total.statistics.blockBytes==64ull*1024*1024);
 req.size=1024;assert(vmaAllocateMemory(a,&req,&ac,&warm,nullptr)==VK_SUCCESS);
 vmaCalculateStatistics(a,&stats);assert(stats.total.statistics.blockCount==1);vmaFreeMemory(a,warm);
 vmaDestroyAllocator(a);vkDestroyDevice(device,nullptr);vkDestroyInstance(instance,nullptr);
}
