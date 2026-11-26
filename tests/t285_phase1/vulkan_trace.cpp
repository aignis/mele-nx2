// SPDX-License-Identifier: MIT
#include <vulkan/vulkan.h>
#include <cstdio>
#include <cstring>
#include <atomic>
#include <unistd.h>
static PFN_vkGetDeviceProcAddr actual_get;
static PFN_vkAllocateMemory actual_allocate;
static std::atomic<unsigned long> sequence;
static VKAPI_ATTR VkResult VKAPI_CALL allocate(VkDevice d,const VkMemoryAllocateInfo* info,const VkAllocationCallbacks* callbacks,VkDeviceMemory* memory) {
 const auto id=++sequence;
 std::fprintf(stderr,"T285_VK_ALLOC_BEGIN pid=%d id=%lu size=%llu memory_type=%u\n",getpid(),id,(unsigned long long)info->allocationSize,info->memoryTypeIndex);std::fflush(stderr);
 const VkResult rc=actual_allocate(d,info,callbacks,memory);
 std::fprintf(stderr,"T285_VK_ALLOC_END pid=%d id=%lu rc=%d memory=%p\n",getpid(),id,int(rc),rc==VK_SUCCESS?(void*)*memory:nullptr);std::fflush(stderr);
 return rc;
}
extern "C" VKAPI_ATTR PFN_vkVoidFunction VKAPI_CALL t285_device_proc(VkDevice d,const char* name) {
 auto fn=actual_get(d,name);
 if(std::strcmp(name,"vkAllocateMemory")==0){actual_allocate=reinterpret_cast<PFN_vkAllocateMemory>(fn);return reinterpret_cast<PFN_vkVoidFunction>(allocate);}
 return fn;
}
extern "C" void t285_set_device_proc(PFN_vkGetDeviceProcAddr fn){actual_get=fn;}
