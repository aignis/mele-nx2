#include <vk_mem_alloc.h>
#include "t249_oom_retry.h"
#include "t196_buffer_diag.h"
#include "t276_memory_scope.h"
#include "lift_session.h"
#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
#include <sys/resource.h>
using u64=uint64_t;constexpr u64 MiB=1048576;
#define CHECK(x) do{if(!(x))std::abort();}while(0)
VkDevice device;VkQueue queue;VkSemaphore timeline,gate;VmaAllocator allocator;VkCommandPool command_pool;static const char* mode;
VKAPI_ATTR VkResult VKAPI_CALL Driver(VkDevice d,const VkMemoryAllocateInfo*i,const VkAllocationCallbacks*c,VkDeviceMemory*m){
 if(!strcmp(mode,"abort"))std::abort();if(!strcmp(mode,"driver_oom"))return VK_ERROR_OUT_OF_DEVICE_MEMORY;return vkAllocateMemory(d,i,c,m);
}
static void Setup(u64 budget) {
    VkApplicationInfo app{VK_STRUCTURE_TYPE_APPLICATION_INFO}; app.apiVersion = VK_API_VERSION_1_2;
    VkInstanceCreateInfo ici{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO}; ici.pApplicationInfo = &app; VkInstance instance;
    CHECK(vkCreateInstance(&ici, nullptr, &instance) == VK_SUCCESS);
    uint32_t count = 1; VkPhysicalDevice physical; CHECK(vkEnumeratePhysicalDevices(instance, &count, &physical) >= 0 && count);
    VkPhysicalDeviceProperties props; vkGetPhysicalDeviceProperties(physical, &props); fprintf(stderr, "GPU %s\n", props.deviceName);
    uint32_t qn = 0; vkGetPhysicalDeviceQueueFamilyProperties(physical, &qn, nullptr); std::vector<VkQueueFamilyProperties> fam(qn);
    vkGetPhysicalDeviceQueueFamilyProperties(physical, &qn, fam.data()); unsigned family = 0; while (!(fam.at(family).queueFlags & VK_QUEUE_GRAPHICS_BIT)) ++family;
    float priority = 1; VkDeviceQueueCreateInfo qci{VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO}; qci.queueFamilyIndex = family; qci.queueCount = 1; qci.pQueuePriorities = &priority;
    VkPhysicalDeviceVulkan12Features f12{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VULKAN_1_2_FEATURES}; f12.timelineSemaphore = VK_TRUE;
    VkDeviceCreateInfo dci{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO}; dci.pNext = &f12; dci.queueCreateInfoCount = 1; dci.pQueueCreateInfos = &qci;
    CHECK(vkCreateDevice(physical, &dci, nullptr, &device) == VK_SUCCESS); vkGetDeviceQueue(device, family, 0, &queue);
    VkSemaphoreTypeCreateInfo type{VK_STRUCTURE_TYPE_SEMAPHORE_TYPE_CREATE_INFO}; type.semaphoreType = VK_SEMAPHORE_TYPE_TIMELINE;
    VkSemaphoreCreateInfo sci{VK_STRUCTURE_TYPE_SEMAPHORE_CREATE_INFO}; sci.pNext = &type;
    CHECK(vkCreateSemaphore(device, &sci, nullptr, &timeline) == VK_SUCCESS); CHECK(vkCreateSemaphore(device, &sci, nullptr, &gate) == VK_SUCCESS);
    VkCommandPoolCreateInfo pci{VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO}; pci.queueFamilyIndex = family;
    CHECK(vkCreateCommandPool(device, &pci, nullptr, &command_pool) == VK_SUCCESS);
    VkDeviceSize limits[VK_MAX_MEMORY_HEAPS]; for (auto& l : limits) l = budget;
    VmaVulkanFunctions fn{}; fn.vkGetInstanceProcAddr = vkGetInstanceProcAddr; fn.vkGetDeviceProcAddr = vkGetDeviceProcAddr;
    fn.vkAllocateMemory = t196_wrap_allocate(Driver); fn.vkFreeMemory = T198::WrapFree(vkFreeMemory);
    VmaAllocatorCreateInfo aci{}; aci.physicalDevice = physical; aci.device = device; aci.instance = instance; aci.vulkanApiVersion = VK_API_VERSION_1_2;
    aci.pHeapSizeLimit = limits; aci.pVulkanFunctions = &fn; aci.pDeviceMemoryCallbacks = &T198::memory_callbacks;
    CHECK(vmaCreateAllocator(&aci, &allocator) == VK_SUCCESS);
}
int main(int argc,char**argv){CHECK(argc==3);struct rlimit limit{0,0};setrlimit(RLIMIT_CORE,&limit);mode=argv[2];CHECK(lift_session_reserve(argv[1],"00000000000000000000000000000276",1,2));t196_init();Setup(4*MiB);
 VkBufferCreateInfo ci{VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO};ci.size=!strcmp(mode,"internal_oom")?8*MiB:32768;ci.usage=VK_BUFFER_USAGE_TRANSFER_SRC_BIT|VK_BUFFER_USAGE_TRANSFER_DST_BIT;
 VmaAllocationCreateInfo ai{};ai.usage=VMA_MEMORY_USAGE_AUTO_PREFER_DEVICE;ai.flags=VMA_ALLOCATION_CREATE_WITHIN_BUDGET_BIT|VMA_ALLOCATION_CREATE_DEDICATED_MEMORY_BIT;
 T276::Scope logical("GPU.test",ci.size);VkBuffer buffer{};VmaAllocation allocation{};auto result=vmaCreateBuffer(allocator,&ci,&ai,&buffer,&allocation,nullptr);logical.End(result);
 CHECK((result==VK_SUCCESS)==!strcmp(mode,"success"));if(result==VK_SUCCESS)vmaDestroyBuffer(allocator,buffer,allocation);vmaDestroyAllocator(allocator);lift_session_end();}
