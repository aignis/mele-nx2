#include <vk_mem_alloc.h>
#define __SWITCH__
#include "m2_buffer_allocation.h"
#include <cassert>
static int calls, snapshots;static VkResult result;
extern "C" VkResult vmaCreateBuffer(VmaAllocator,const VkBufferCreateInfo*,const VmaAllocationCreateInfo*,VkBuffer*,VmaAllocation*,VmaAllocationInfo*){++calls;return result;}
extern "C" void vmaCalculateStatistics(VmaAllocator,VmaTotalStatistics* s){++snapshots;*s={};}
extern "C" int lift_session_path(char*,size_t,const char*){return 0;}
extern "C" const char* lift_session_build(){return "test";}
extern "C" const char* lift_session_run(){return "test";}
int main(){VkBufferCreateInfo b{};VmaAllocationCreateInfo a{};VkBuffer handle{};VmaAllocation memory{};
result=VK_SUCCESS;assert(M2::CreateBuffer({},&b,&a,&handle,&memory,nullptr)==VK_SUCCESS);assert(calls==1&&snapshots==0);
result=VK_ERROR_OUT_OF_DEVICE_MEMORY;assert(M2::CreateBuffer({},&b,&a,&handle,&memory,nullptr)==result);assert(calls==3&&snapshots==1);
a.flags=VMA_ALLOCATION_CREATE_DEDICATED_MEMORY_BIT;assert(M2::CreateBuffer({},&b,&a,&handle,&memory,nullptr)==result);assert(calls==4&&snapshots==2);}
