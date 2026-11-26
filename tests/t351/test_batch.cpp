#define VULKAN_HPP_DISPATCH_LOADER_DYNAMIC 1
#define VULKAN_HPP_NO_CONSTRUCTORS
#include <vulkan/vulkan.hpp>
VULKAN_HPP_DEFAULT_DISPATCH_LOADER_DYNAMIC_STORAGE
#include "t351_host_import.h"
#include <cassert>
#include <cstring>
static unsigned char cpu[256],gpu[256];
static unsigned calls, count;
static VKAPI_ATTR VkResult VKAPI_CALL flush(VkDevice,uint32_t n,const VkMappedMemoryRange* ranges) {
 ++calls;count=n;for(unsigned i=0;i<n;++i)std::memcpy(gpu+ranges[i].offset,cpu+ranges[i].offset,ranges[i].size);return VK_SUCCESS;
}
int main(){
 VULKAN_HPP_DEFAULT_DISPATCHER.vkFlushMappedMemoryRanges=flush;
 T351::imported.size=sizeof cpu;T351::imported.atom=64;
 assert(T351::QueueFlush(65,16));assert(T351::QueueFlush(110,30));assert(T351::QueueFlush(192,16));
 cpu[70]=3;cpu[70]=42;cpu[200]=17;assert(!calls && !gpu[70]);
 assert(T351::FlushPending());assert(calls==1 && count==1 && gpu[70]==42 && gpu[200]==17);assert(T351::pending_ranges.size()==1);T351::Submitted();assert(T351::pending_ranges.empty());
}
