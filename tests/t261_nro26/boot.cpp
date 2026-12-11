#include "t249_oom_retry.h"
#include "t196_buffer_diag.h"
#include "t209_growth.h"
static unsigned rawcalls=0;static bool force_fail=false;
static VkResult FakeCreate(VmaAllocator,const VkBufferCreateInfo*,const VmaAllocationCreateInfo*,VkBuffer*,VmaAllocation*,VmaAllocationInfo*){++rawcalls;return !force_fail && rawcalls==3?VK_SUCCESS:VK_ERROR_OUT_OF_DEVICE_MEMORY;}
#define vmaCreateBuffer FakeCreate
#include "m2_buffer_allocation.h"
#undef vmaCreateBuffer
extern "C" void vmaGetMemoryProperties(VmaAllocator,const VkPhysicalDeviceMemoryProperties** p){static VkPhysicalDeviceMemoryProperties v{};v.memoryHeapCount=1;*p=&v;}
extern "C" void vmaGetHeapBudgets(VmaAllocator,VmaBudget* b){b[0]={};b[0].statistics.blockBytes=2097152;}

#include "lift_session.h"
#include <cassert>
static unsigned allocs=2;
extern "C" void vmaCalculateStatistics(VmaAllocator,VmaTotalStatistics* s) {
 *s={};s->total.statistics.allocationCount=allocs;s->total.statistics.blockCount=allocs;
}
struct Master { uint64_t tick=0; uint64_t KnownGpuTick(){return tick;} };
struct Scheduler { Master master;uint64_t cpu=1;bool completed=true;
 uint64_t CurrentTick(){return cpu;} Master* GetMasterSemaphore(){return &master;}
 void Flush(){++cpu;} void PopPendingOperations(){if(completed){allocs=1;T198::returned+=1048576;T198::live-=1048576;}}
};
int main(int argc,char** argv) {
 assert(argc==3);assert(lift_session_reserve(argv[1],argv[2],1,2));t196_init();
 T209::PolicyScope policy(nullptr,1048576,32768);assert(!T209::policy.allow);
 VmaAllocationCreateInfo ai{};ai.flags=VMA_ALLOCATION_CREATE_WITHIN_BUDGET_BIT;
 Scheduler s;unsigned calls=0;T198::live=2097152;
 auto attempt=[&](){++calls;return M2::CreateBuffer(nullptr,nullptr,&ai,nullptr,nullptr,nullptr);};
 auto wait=[&](uint64_t tick,uint64_t deadline){assert(deadline==500000000);s.master.tick=tick;return VK_SUCCESS;};
 assert(T249::CreateWithRetry(&s,nullptr,2097152,attempt,wait)==VK_SUCCESS);
 assert(calls==2 && rawcalls==3 && T198::returned==1048576 && T249::recovered==1);
 s.completed=false;calls=0;allocs=2;rawcalls=0;force_fail=true;
 auto fail=[&](){++calls;return M2::CreateBuffer(nullptr,nullptr,&ai,nullptr,nullptr,nullptr);};
 auto blocked=[&](uint64_t,uint64_t){return VK_TIMEOUT;};
 assert(T249::CreateWithRetry(&s,nullptr,2097152,fail,blocked)==VK_ERROR_OUT_OF_DEVICE_MEMORY);
 assert(calls==2 && rawcalls==4 && T198::returned==1048576 && T249::attempts==2);
 lift_session_end();
}
