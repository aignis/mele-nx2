// SPDX-License-Identifier: GPL-2.0-or-later
#include <vk_mem_alloc.h>
#include <cassert>
static unsigned calls; static VmaAllocationCreateFlags original;
static VkResult Fake(VmaAllocator, const VkBufferCreateInfo*, const VmaAllocationCreateInfo* a,
 VkBuffer*,VmaAllocation*,VmaAllocationInfo*) {
 ++calls;
 if(calls==1){original=a->flags;return VK_ERROR_OUT_OF_DEVICE_MEMORY;}
 assert(a->flags & VMA_ALLOCATION_CREATE_NEVER_ALLOCATE_BIT);
 assert(!(a->flags & VMA_ALLOCATION_CREATE_WITHIN_BUDGET_BIT));
 assert((a->flags & ~(VMA_ALLOCATION_CREATE_NEVER_ALLOCATE_BIT|VMA_ALLOCATION_CREATE_WITHIN_BUDGET_BIT)) == (original & ~VMA_ALLOCATION_CREATE_WITHIN_BUDGET_BIT));
 return VK_SUCCESS;
}
#include "lift_session.h"
static void Stats(VmaAllocator, VmaTotalStatistics* s) {
 *s = {}; auto& v=s->memoryType[0].statistics;
 v.blockCount=1;v.allocationCount=1;v.blockBytes=65536;v.allocationBytes=32768;
}
#define vmaCalculateStatistics Stats
#define __SWITCH__ 1
#define vmaCreateBuffer Fake
#include "m2_buffer_allocation.h"
int main(int argc,char** argv){
 assert(argc==3);assert(lift_session_reserve(argv[1],argv[2],1,2));
 VmaAllocationCreateInfo a{};a.flags=VMA_ALLOCATION_CREATE_WITHIN_BUDGET_BIT|VMA_ALLOCATION_CREATE_MAPPED_BIT|VMA_ALLOCATION_CREATE_HOST_ACCESS_RANDOM_BIT;
 auto flags=a.flags;assert(M2::CreateBuffer({},nullptr,&a,nullptr,nullptr,nullptr)==VK_SUCCESS && calls==2 && a.flags==flags);
 calls=0;a.flags|=VMA_ALLOCATION_CREATE_DEDICATED_MEMORY_BIT;
 assert(M2::CreateBuffer({},nullptr,&a,nullptr,nullptr,nullptr)==VK_ERROR_OUT_OF_DEVICE_MEMORY && calls==1);
 lift_session_end();
}
