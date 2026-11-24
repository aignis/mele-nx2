#include "t8_oom_diag.h"
#include <cassert>
#include <cstdint>
#include <cstring>
#include <unistd.h>
extern "C" int lift_session_start(const char*,const char*,uint64_t,uint64_t);
extern "C" uint64_t t8_oom_test_tick(void){return 987654321;}
extern "C" uint64_t t8_oom_test_tick_freq(void){return 19200000;}
static VkPhysicalDeviceMemoryProperties memory_properties{};static VkPhysicalDeviceProperties physical_properties{};static int syncs;
extern "C" int __real_fsync(int);
extern "C" int __wrap_fsync(int fd){++syncs;return __real_fsync(fd);}
extern "C" void vmaGetMemoryProperties(VmaAllocator,const VkPhysicalDeviceMemoryProperties **p){*p=&memory_properties;}
extern "C" void vmaGetPhysicalDeviceProperties(VmaAllocator,const VkPhysicalDeviceProperties **p){*p=&physical_properties;}
extern "C" void vmaCalculateStatistics(VmaAllocator,VmaTotalStatistics *p){memset(p,0,sizeof *p);}
extern "C" void vmaGetHeapBudgets(VmaAllocator,VmaBudget *p){memset(p,0,sizeof(VmaBudget)*VK_MAX_MEMORY_HEAPS);}
int main(){assert(lift_session_start("session.partial","0123456789abcdef0123456789abcdef",1,2));int before=syncs;auto allocator=(VmaAllocator)(uintptr_t)1;t8_oom_init(allocator,(VkDevice)(uintptr_t)1,0,0,nullptr);VkBufferCreateInfo b{};VmaAllocationCreateInfo a{};t8_oom_report(allocator,&b,&a,VK_ERROR_OUT_OF_DEVICE_MEMORY);assert(syncs==before+1);}
