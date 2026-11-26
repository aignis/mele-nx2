// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <atomic>
#include <vk_mem_alloc.h>
namespace T221 {
inline std::atomic<uint64_t> allocated{},freed{},peak{},errors{},test_limit{};
inline PFN_vkAllocateMemory original_allocate{};
inline PFN_vkFreeMemory original_free{};
inline thread_local VkDeviceMemory pending_memory{};
inline thread_local uint64_t pending_bytes{};
inline void VKAPI_PTR OnAllocate(VmaAllocator,uint32_t,VkDeviceMemory,VkDeviceSize bytes,void*) {
 auto live=allocated.fetch_add(bytes)+bytes;auto prior=peak.load();while(live>prior&&!peak.compare_exchange_weak(prior,live)){}
}
inline void VKAPI_PTR OnFree(VmaAllocator,uint32_t,VkDeviceMemory memory,VkDeviceSize bytes,void*) {pending_memory=memory;pending_bytes=bytes;}
inline VkResult VKAPI_PTR Allocate(VkDevice device,const VkMemoryAllocateInfo* info,const VkAllocationCallbacks* cb,VkDeviceMemory* memory) {
 const auto limit=test_limit.load();const auto live=allocated.load();
 if(limit && (live>limit || info->allocationSize>limit-live))return VK_ERROR_OUT_OF_DEVICE_MEMORY;
 return original_allocate(device,info,cb,memory);
}
inline void VKAPI_PTR Free(VkDevice device,VkDeviceMemory memory,const VkAllocationCallbacks* cb) {
 auto bytes=pending_memory==memory?pending_bytes:0;pending_bytes=0;pending_memory={};original_free(device,memory,cb);
 if(bytes){allocated-=bytes;freed+=bytes;}else ++errors;
}
inline PFN_vkAllocateMemory WrapAllocate(PFN_vkAllocateMemory p){original_allocate=p;return Allocate;}
inline PFN_vkFreeMemory WrapFree(PFN_vkFreeMemory p){original_free=p;return Free;}
inline const VmaDeviceMemoryCallbacks callbacks{OnAllocate,OnFree,nullptr};
}
