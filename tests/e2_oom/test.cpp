#include "t8_oom_diag.h"
#include <cassert>
#include <cstdint>
#include <cstring>
#include <cerrno>
#include <cstdio>
#include <unistd.h>
static char output[32768]; static size_t length; static int deny, calls, partial, writes, syncs, sync_mode, opens;
extern "C" int lift_session_start(const char *,const char *,uint64_t,uint64_t);
extern "C" int __wrap_close(int fd){assert(fd==9);return 0;}
extern "C" uint64_t t8_oom_test_tick(void){return UINT64_MAX;}
extern "C" uint64_t t8_oom_test_tick_freq(void){return 19200000;}
extern "C" int __wrap_fsync(int fd){assert(fd==9);syncs++;if(deny && partial!=3)assert(length && output[length-1]=='\n');if(sync_mode){errno=sync_mode==2 ? EIO : EINTR;return -1;}return 0;}
extern "C" void *__real_malloc(size_t);
extern "C" void *__wrap_malloc(size_t n) { if(deny){++calls;return nullptr;}return __real_malloc(n); }
extern "C" int __wrap_open(const char *,int,...) {++opens;return 9;}
extern "C" ssize_t __wrap_write(int, const void *p,size_t n) { ++writes; if(partial==3){errno=EINTR;return -1;} if(partial==1){partial++;errno=EINTR;return -1;} if(partial==2 && n>7)n=7;assert(length+n<sizeof output);memcpy(output+length,p,n);length+=n;output[length]=0;return (ssize_t)n; }
static VkPhysicalDeviceMemoryProperties properties{};
static VkPhysicalDeviceProperties device_properties{};
extern "C" void vmaGetPhysicalDeviceProperties(VmaAllocator,const VkPhysicalDeviceProperties **p) {*p=&device_properties;}
extern "C" void vmaGetMemoryProperties(VmaAllocator,const VkPhysicalDeviceMemoryProperties **p) {*p=&properties;}
extern "C" void vmaCalculateStatistics(VmaAllocator,VmaTotalStatistics *p) {memset(p,0,sizeof *p);p->memoryHeap[0].statistics.blockBytes=UINT64_MAX;p->memoryHeap[0].unusedRangeSizeMax=42;p->memoryHeap[0].allocationSizeMax=123;p->total.allocationSizeMax=UINT64_MAX;}
extern "C" void vmaGetHeapBudgets(VmaAllocator,VmaBudget *p) {memset(p,0,sizeof(VmaBudget)*VK_MAX_MEMORY_HEAPS);p[0].budget=UINT64_MAX;p[0].usage=7;}
static unsigned query_count;
static void VKAPI_CALL query(VkDevice,const VkDeviceBufferMemoryRequirements *,VkMemoryRequirements2 *p) { ++query_count; VkBufferCreateInfo nested{}; VmaAllocationCreateInfo a{};t8_oom_report((VmaAllocator)(uintptr_t)1,&nested,&a,VK_ERROR_OUT_OF_HOST_MEMORY);p->memoryRequirements.size=UINT64_MAX;p->memoryRequirements.alignment=4096;p->memoryRequirements.memoryTypeBits=3;}
int main() {auto initial=(VmaAllocator)(uintptr_t)1;t8_oom_init(initial,(VkDevice)(uintptr_t)1,0,0,nullptr);assert(opens==0);assert(lift_session_start("fixture.partial","0123456789abcdef0123456789abcdef",1,2));assert(strstr(output,"RUN_BEGIN build=0123456789abcdef0123456789abcdef run=00000000000000010000000000000002"));length=0;output[0]=0;syncs=0;auto allocator=(VmaAllocator)(uintptr_t)1; device_properties.limits.maxMemoryAllocationCount=4096;properties.memoryHeapCount=1;properties.memoryHeaps[0].size=UINT64_MAX;
 VkBufferCreateInfo b{};b.size=UINT64_MAX;b.usage=5;VmaAllocationCreateInfo a{};a.flags=3;a.memoryTypeBits=7;
 t8_oom_init(allocator,(VkDevice)(uintptr_t)1,0,0,nullptr);deny=1;assert(__wrap_malloc(64)==nullptr);int failed_calls=calls;partial=1;t8_oom_report(allocator,&b,&a,VK_ERROR_OUT_OF_DEVICE_MEMORY);deny=0;
 assert(calls==failed_calls && syncs==1 && strstr(output,"build=0123456789abcdef0123456789abcdef run=00000000000000010000000000000002 tick=18446744073709551615 tick_freq=19200000 physical_properties_available=1 max_memory_allocation_count=4096 total_allocation_size_max=18446744073709551615") && strstr(output,"allocation_size_max=123") && strstr(output,"requirements_available=0") && strstr(output,"budget_extension=0 vma_budget_enabled=0") && strstr(output,"18446744073709551615") && strstr(output,"largest_unused=42"));
 length=0;output[0]=0;partial=0;t8_oom_init(allocator,(VkDevice)(uintptr_t)1,1,VMA_ALLOCATOR_CREATE_EXT_MEMORY_BUDGET_BIT,query);deny=1;t8_oom_report(allocator,&b,&a,VK_ERROR_OUT_OF_HOST_MEMORY);deny=0;
 assert(calls==failed_calls && query_count==1 && strstr(output,"requirements_available=1 req_size=18446744073709551615 req_alignment=4096 req_types=3") && strstr(output,"budget_extension=1 vma_budget_enabled=1"));
 length=0;output[0]=0;properties.memoryHeapCount=VK_MAX_MEMORY_HEAPS;properties.memoryTypeCount=VK_MAX_MEMORY_TYPES;partial=0;deny=1;t8_oom_report(allocator,&b,&a,VK_ERROR_OUT_OF_HOST_MEMORY);deny=0;assert(strstr(output,"T8_OOM_HEAP index=15") && strstr(output,"T8_OOM_TYPE index=31"));
 partial=3;writes=0;syncs=0;sync_mode=1;deny=1;t8_oom_report(allocator,&b,&a,VK_ERROR_OUT_OF_HOST_MEMORY);deny=0;assert(writes==512 && syncs==16 && calls==failed_calls);
 length=0;output[0]=0;partial=0;sync_mode=2;syncs=0;deny=1;t8_oom_report(allocator,&b,&a,VK_ERROR_OUT_OF_HOST_MEMORY);deny=0;assert(syncs==1 && calls==failed_calls);
 partial=0;sync_mode=0;puts("OOM_ID_TICK_FSYNC_HOST_ALLOC_FAIL_PARTIAL_EINTR_EXTREMES_REENTRY_PASS");
}
