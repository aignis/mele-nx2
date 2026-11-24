/* SPDX-License-Identifier: GPL-2.0-or-later */
#include "t8_oom_diag.h"
#include <fcntl.h>
#include <unistd.h>
#include <errno.h>
#include <stdint.h>
#include <stddef.h>
static int fd = -1, ext_budget, allocator_budget;
static VmaAllocator owner;
static VkDevice dev;
static PFN_vkGetDeviceBufferMemoryRequirements requirements;
static unsigned busy;
static VmaTotalStatistics stats;
static VmaBudget budgets[VK_MAX_MEMORY_HEAPS];
static char text[32768];
struct Writer { size_t n; bool overflow; };
static void str(Writer &w, const char *s) { while (*s) { if (w.n == sizeof text) { w.overflow=true; return; } text[w.n++]=*s++; } }
static void number(Writer &w, const char *key, uint64_t value) {
 str(w,key); char b[20]; unsigned n=0; do { b[n++]=(char)('0'+value%10); value/=10; } while(value);
 while(n) { if(w.n==sizeof text) {w.overflow=true;return;} text[w.n++]=b[--n]; }
}
static void write_all(const char *p,size_t n) { unsigned attempts=0; while(n && attempts++ < 512) { ssize_t k=write(fd,p,n); if(k<0 && errno==EINTR) continue; if(k<=0) break; p+=k;n-=(size_t)k; } }
extern "C" void t8_oom_init(VmaAllocator allocator,VkDevice device,int ext,VmaAllocatorCreateFlags flags,PFN_vkGetDeviceBufferMemoryRequirements query) {
 owner=allocator; dev=device; ext_budget=ext!=0; allocator_budget=(flags & VMA_ALLOCATOR_CREATE_EXT_MEMORY_BUDGET_BIT)!=0; requirements=query;
 fd=open("sdmc:/me1/t8-oom.log",O_WRONLY|O_CREAT|O_APPEND,0666);
}
extern "C" void t8_oom_report(VmaAllocator allocator,const VkBufferCreateInfo *buffer,const VmaAllocationCreateInfo *alloc,VkResult result) {
 if(fd<0 || !allocator || allocator!=owner || !buffer || !alloc || __atomic_exchange_n(&busy,1,__ATOMIC_ACQUIRE))return;
 const VkPhysicalDeviceMemoryProperties *props=nullptr; vmaGetMemoryProperties(allocator,&props);
 vmaCalculateStatistics(allocator,&stats); vmaGetHeapBudgets(allocator,budgets);
 VkMemoryRequirements2 req{}; req.sType=VK_STRUCTURE_TYPE_MEMORY_REQUIREMENTS_2;
 if(requirements) { VkDeviceBufferMemoryRequirements info{};info.sType=VK_STRUCTURE_TYPE_DEVICE_BUFFER_MEMORY_REQUIREMENTS;info.pCreateInfo=buffer;requirements(dev,&info,&req); }
 Writer w{};str(w,"T8_OOM schema=1");number(w," result_u32=",(uint32_t)result);number(w," size=",buffer->size);number(w," buffer_flags=",buffer->flags);number(w," usage_flags=",buffer->usage);number(w," sharing=",buffer->sharingMode);number(w," alloc_flags=",alloc->flags);number(w," alloc_usage=",alloc->usage);number(w," required_flags=",alloc->requiredFlags);number(w," preferred_flags=",alloc->preferredFlags);number(w," memory_type_bits=",alloc->memoryTypeBits);number(w," budget_extension=",ext_budget);number(w," vma_budget_enabled=",allocator_budget);number(w," requirements_available=",requirements!=nullptr);
 if(requirements) {number(w," req_size=",req.memoryRequirements.size);number(w," req_alignment=",req.memoryRequirements.alignment);number(w," req_types=",req.memoryRequirements.memoryTypeBits);}str(w,"\n");
 if(props) for(uint32_t i=0;i<props->memoryHeapCount && i<VK_MAX_MEMORY_HEAPS;i++) {const auto &h=props->memoryHeaps[i];const auto &s=stats.memoryHeap[i]; const auto &b=budgets[i];str(w,"T8_OOM_HEAP");number(w," index=",i);number(w," size=",h.size);number(w," flags=",h.flags);number(w," blocks=",s.statistics.blockCount);number(w," allocations=",s.statistics.allocationCount);number(w," block_bytes=",s.statistics.blockBytes);number(w," allocation_bytes=",s.statistics.allocationBytes);number(w," unused_ranges=",s.unusedRangeCount);number(w," largest_unused=",s.unusedRangeSizeMax);number(w," budget_estimate=",b.budget);number(w," usage_estimate=",b.usage);str(w,"\n");}
 if(props) for(uint32_t i=0;i<props->memoryTypeCount && i<VK_MAX_MEMORY_TYPES;i++) { const auto &t=props->memoryTypes[i];const auto &s=stats.memoryType[i];str(w,"T8_OOM_TYPE");number(w," index=",i);number(w," heap=",t.heapIndex);number(w," flags=",t.propertyFlags);number(w," blocks=",s.statistics.blockCount);number(w," allocations=",s.statistics.allocationCount);number(w," block_bytes=",s.statistics.blockBytes);number(w," allocation_bytes=",s.statistics.allocationBytes);number(w," largest_unused=",s.unusedRangeSizeMax);str(w,"\n"); }
 if(!w.overflow)write_all(text,w.n);
 __atomic_store_n(&busy,0,__ATOMIC_RELEASE);
}
