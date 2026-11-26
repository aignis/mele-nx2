#include <vk_mem_alloc.h>
#include "lift_memory_trace.h"
#include "lift_session.h"
#include <cassert>
static unsigned calls;
extern "C" void vmaCalculateStatistics(VmaAllocator,VmaTotalStatistics*s){*s={};}
static VkResult Fake(VmaAllocator,const VkBufferCreateInfo*,const VmaAllocationCreateInfo*,VkBuffer*,VmaAllocation*,VmaAllocationInfo*){return ++calls==1?VK_ERROR_OUT_OF_DEVICE_MEMORY:VK_SUCCESS;}
#define vmaCreateBuffer Fake
#include "m2_buffer_allocation.h"
int main(int c,char**v){assert(c==2);assert(lift_session_reserve(v[1],"00000000000000000000000000000276",1,2));auto token=lift_memory_begin("logical.m2",32,0,0,-1,0,0,"none",0);VmaAllocationCreateInfo info{};info.flags=VMA_ALLOCATION_CREATE_WITHIN_BUDGET_BIT;assert(M2::CreateBuffer(nullptr,nullptr,&info,nullptr,nullptr,nullptr)==VK_SUCCESS&&calls==2);calls=0;info.flags|=VMA_ALLOCATION_CREATE_DEDICATED_MEMORY_BIT;assert(M2::CreateBuffer(nullptr,nullptr,&info,nullptr,nullptr,nullptr)==VK_ERROR_OUT_OF_DEVICE_MEMORY&&calls==1);lift_memory_end(token,"logical.m2",-2,0,0,-1,0,0,"none",0);}
