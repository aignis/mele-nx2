#include "t8_oom_diag.h"
#include <cassert>
#include <cstdint>
#include <cstring>
#include <cerrno>
#include <cstdio>
#include <unistd.h>
static char output[32768]; static size_t length; static int deny, calls, partial, writes;
extern "C" void *__real_malloc(size_t);
extern "C" void *__wrap_malloc(size_t n) { if(deny){++calls;return nullptr;}return __real_malloc(n); }
extern "C" int __wrap_open(const char *,int,...) {return 9;}
extern "C" ssize_t __wrap_write(int, const void *p,size_t n) { ++writes; if(partial==3){errno=EINTR;return -1;} if(partial==1){partial++;errno=EINTR;return -1;} if(partial==2 && n>7)n=7;assert(length+n<sizeof output);memcpy(output+length,p,n);length+=n;output[length]=0;return (ssize_t)n; }
static VkPhysicalDeviceMemoryProperties properties{};
extern "C" void vmaGetMemoryProperties(VmaAllocator,const VkPhysicalDeviceMemoryProperties **p) {*p=&properties;}
extern "C" void vmaCalculateStatistics(VmaAllocator,VmaTotalStatistics *p) {memset(p,0,sizeof *p);p->memoryHeap[0].statistics.blockBytes=UINT64_MAX;p->memoryHeap[0].unusedRangeSizeMax=42;}
extern "C" void vmaGetHeapBudgets(VmaAllocator,VmaBudget *p) {memset(p,0,sizeof(VmaBudget)*VK_MAX_MEMORY_HEAPS);p[0].budget=UINT64_MAX;p[0].usage=7;}
static unsigned query_count;
static void VKAPI_CALL query(VkDevice,const VkDeviceBufferMemoryRequirements *,VkMemoryRequirements2 *p) { ++query_count; VkBufferCreateInfo nested{}; VmaAllocationCreateInfo a{};t8_oom_report((VmaAllocator)(uintptr_t)1,&nested,&a,VK_ERROR_OUT_OF_HOST_MEMORY);p->memoryRequirements.size=UINT64_MAX;p->memoryRequirements.alignment=4096;p->memoryRequirements.memoryTypeBits=3;}
int main() {auto allocator=(VmaAllocator)(uintptr_t)1; properties.memoryHeapCount=1;properties.memoryHeaps[0].size=UINT64_MAX;
 VkBufferCreateInfo b{};b.size=UINT64_MAX;b.usage=5;VmaAllocationCreateInfo a{};a.flags=3;a.memoryTypeBits=7;
 t8_oom_init(allocator,(VkDevice)(uintptr_t)1,0,0,nullptr);deny=1;assert(__wrap_malloc(64)==nullptr);int failed_calls=calls;partial=1;t8_oom_report(allocator,&b,&a,VK_ERROR_OUT_OF_DEVICE_MEMORY);deny=0;
 assert(calls==failed_calls && strstr(output,"requirements_available=0") && strstr(output,"budget_extension=0 vma_budget_enabled=0") && strstr(output,"18446744073709551615") && strstr(output,"largest_unused=42"));
 length=0;output[0]=0;partial=0;t8_oom_init(allocator,(VkDevice)(uintptr_t)1,1,VMA_ALLOCATOR_CREATE_EXT_MEMORY_BUDGET_BIT,query);deny=1;t8_oom_report(allocator,&b,&a,VK_ERROR_OUT_OF_HOST_MEMORY);deny=0;
 assert(calls==failed_calls && query_count==1 && strstr(output,"requirements_available=1 req_size=18446744073709551615 req_alignment=4096 req_types=3") && strstr(output,"budget_extension=1 vma_budget_enabled=1"));
 length=0;output[0]=0;properties.memoryHeapCount=VK_MAX_MEMORY_HEAPS;properties.memoryTypeCount=VK_MAX_MEMORY_TYPES;partial=0;deny=1;t8_oom_report(allocator,&b,&a,VK_ERROR_OUT_OF_HOST_MEMORY);deny=0;assert(strstr(output,"T8_OOM_HEAP index=15") && strstr(output,"T8_OOM_TYPE index=31"));
 partial=3;writes=0;deny=1;t8_oom_report(allocator,&b,&a,VK_ERROR_OUT_OF_HOST_MEMORY);deny=0;assert(writes==512 && calls==failed_calls);
 puts("OOM_FORCED_HOST_ALLOC_FAIL_NO_NEW_ALLOC_PARTIAL_EINTR_EXTREMES_REENTRY_PASS");
}
