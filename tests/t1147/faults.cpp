// Fault injection at Vulkan boundaries; never linked to a production candidate.
#include <vulkan/vulkan.h>
#include <cstdlib>
#include <cstring>
#include <cstdio>
static bool Is(const char* s) { auto v=std::getenv("T1147_FAULT");return v&&std::strcmp(v,s)==0; }
static void* mapped;
extern "C" {
VkResult __real_vkAllocateMemory(VkDevice,const VkMemoryAllocateInfo*,const VkAllocationCallbacks*,VkDeviceMemory*);
VkResult __wrap_vkAllocateMemory(VkDevice d,const VkMemoryAllocateInfo* i,const VkAllocationCallbacks* a,VkDeviceMemory* m){
    if(Is("oom"))return VK_ERROR_OUT_OF_DEVICE_MEMORY;
    return __real_vkAllocateMemory(d,i,a,m);
}
VkResult __real_vkWaitForFences(VkDevice,uint32_t,const VkFence*,VkBool32,uint64_t);
VkResult __wrap_vkWaitForFences(VkDevice d,uint32_t n,const VkFence* f,VkBool32 all,uint64_t t){
    // Finish real work before injecting the boundary result. No live driver loss is claimed.
    auto r=__real_vkWaitForFences(d,n,f,all,t);if(r!=VK_SUCCESS)return r;
    if(Is("lost"))return VK_ERROR_DEVICE_LOST;
    if(Is("timeout"))return VK_TIMEOUT;
    return r;
}
VkResult __real_vkMapMemory(VkDevice,VkDeviceMemory,VkDeviceSize,VkDeviceSize,VkMemoryMapFlags,void**);
VkResult __wrap_vkMapMemory(VkDevice d,VkDeviceMemory m,VkDeviceSize o,VkDeviceSize s,VkMemoryMapFlags f,void** p){
    auto r=__real_vkMapMemory(d,m,o,s,f,p);if(r==VK_SUCCESS)mapped=*p;return r;
}
VkResult __real_vkInvalidateMappedMemoryRanges(VkDevice,uint32_t,const VkMappedMemoryRange*);
VkResult __wrap_vkInvalidateMappedMemoryRanges(VkDevice d,uint32_t n,const VkMappedMemoryRange* r){
    std::fprintf(stderr,"OUTPUT_INVALIDATE\n");
    auto result=__real_vkInvalidateMappedMemoryRanges(d,n,r);
    if(result==VK_SUCCESS&&Is("incorrect"))static_cast<uint32_t*>(mapped)[32]^=1;
    return result;
}
}
