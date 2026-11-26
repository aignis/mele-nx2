#pragma once
#include "t351_host_import_plan.h"
#include <vk_mem_alloc.h>
#include <cstdint>
#include <cstdio>
namespace T351 {
struct Imported { VkDevice dev{}; VkDeviceMemory mem{}; VkBuffer buffer{}; VkDeviceSize size{},atom{}; bool mapped{}; };
inline Imported imported;
inline bool enabled=false;
inline bool Create(VkPhysicalDevice physical,VkDevice device,void* host,uint64_t size,VkBufferUsageFlags usage) {
 auto &d=VULKAN_HPP_DEFAULT_DISPATCHER;
 VkPhysicalDeviceExternalMemoryHostPropertiesEXT hp{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_EXTERNAL_MEMORY_HOST_PROPERTIES_EXT};
 VkPhysicalDeviceMaintenance3Properties m3{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_MAINTENANCE_3_PROPERTIES,&hp};
 VkPhysicalDeviceMaintenance4Properties m4{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_MAINTENANCE_4_PROPERTIES,&m3};
 VkPhysicalDeviceProperties2 props{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2,&m4};
 d.vkGetPhysicalDeviceProperties2(physical,&props);
 Limits limits{m4.maxBufferSize,m3.maxMemoryAllocationSize,hp.minImportedHostPointerAlignment,props.properties.limits.nonCoherentAtomSize,props.properties.limits.minStorageBufferOffsetAlignment,props.properties.limits.maxStorageBufferRange,props.properties.limits.maxUniformBufferRange,props.properties.limits.minUniformBufferOffsetAlignment};
 if(!host || !SingleBufferSupported(size,(uintptr_t)host,limits))return false;
 auto query=(PFN_vkGetMemoryHostPointerPropertiesEXT)d.vkGetDeviceProcAddr(device,"vkGetMemoryHostPointerPropertiesEXT");if(!query)return false;
 VkExternalMemoryBufferCreateInfo ext{VK_STRUCTURE_TYPE_EXTERNAL_MEMORY_BUFFER_CREATE_INFO,nullptr,VK_EXTERNAL_MEMORY_HANDLE_TYPE_HOST_ALLOCATION_BIT_EXT};
 VkBufferCreateInfo bc{VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,&ext};bc.size=size;bc.usage=usage;bc.sharingMode=VK_SHARING_MODE_EXCLUSIVE;
 VkBuffer b{}; if(d.vkCreateBuffer(device,&bc,nullptr,&b)!=VK_SUCCESS)return false;
 VkMemoryRequirements req{};d.vkGetBufferMemoryRequirements(device,b,&req);
 VkMemoryHostPointerPropertiesEXT ptr{VK_STRUCTURE_TYPE_MEMORY_HOST_POINTER_PROPERTIES_EXT};
 if(req.size>size || query(device,VK_EXTERNAL_MEMORY_HANDLE_TYPE_HOST_ALLOCATION_BIT_EXT,host,&ptr)!=VK_SUCCESS){d.vkDestroyBuffer(device,b,nullptr);return false;}
 VkPhysicalDeviceMemoryProperties mp{};d.vkGetPhysicalDeviceMemoryProperties(physical,&mp);uint32_t type=UINT32_MAX,bits=req.memoryTypeBits&ptr.memoryTypeBits;
 for(uint32_t i=0;i<mp.memoryTypeCount;i++)if((bits&(1u<<i))&&(mp.memoryTypes[i].propertyFlags&VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT)){type=i;if(mp.memoryTypes[i].propertyFlags&VK_MEMORY_PROPERTY_HOST_COHERENT_BIT)break;}
 if(type==UINT32_MAX){d.vkDestroyBuffer(device,b,nullptr);return false;}
 VkMemoryAllocateFlagsInfo flags{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_FLAGS_INFO,nullptr,VK_MEMORY_ALLOCATE_DEVICE_ADDRESS_BIT};
 VkImportMemoryHostPointerInfoEXT imp{VK_STRUCTURE_TYPE_IMPORT_MEMORY_HOST_POINTER_INFO_EXT,&flags,VK_EXTERNAL_MEMORY_HANDLE_TYPE_HOST_ALLOCATION_BIT_EXT,host};
 VkMemoryAllocateInfo ai{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,&imp,req.size,type};VkDeviceMemory mem{};
 if(d.vkAllocateMemory(device,&ai,nullptr,&mem)!=VK_SUCCESS){d.vkDestroyBuffer(device,b,nullptr);return false;}
 void* map{};if(d.vkBindBufferMemory(device,b,mem,0)!=VK_SUCCESS || d.vkMapMemory(device,mem,0,req.size,0,&map)!=VK_SUCCESS){d.vkDestroyBuffer(device,b,nullptr);d.vkFreeMemory(device,mem,nullptr);return false;}
 imported={device,mem,b,req.size,limits.atom,true};return true;
}
inline void Destroy() {auto &d=VULKAN_HPP_DEFAULT_DISPATCHER;if(!imported.buffer)return;if(imported.mapped)d.vkUnmapMemory(imported.dev,imported.mem);d.vkDestroyBuffer(imported.dev,imported.buffer,nullptr);d.vkFreeMemory(imported.dev,imported.mem,nullptr);imported={};}
inline bool Sync(uint64_t offset,uint64_t size,bool flush) {Range r{};if(!AlignRange(offset,size,imported.size,imported.atom,r))return false;VkMappedMemoryRange range{VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE,nullptr,imported.mem,r.offset,r.size};auto &d=VULKAN_HPP_DEFAULT_DISPATCHER;return (flush?d.vkFlushMappedMemoryRanges(imported.dev,1,&range):d.vkInvalidateMappedMemoryRanges(imported.dev,1,&range))==VK_SUCCESS;}
}
