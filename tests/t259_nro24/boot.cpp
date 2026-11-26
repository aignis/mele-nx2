#include "t249_oom_retry.h"
#include "t196_buffer_diag.h"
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
 Scheduler s;unsigned calls=0;T198::live=2097152;
 auto attempt=[&](){return ++calls==1?VK_ERROR_OUT_OF_DEVICE_MEMORY:VK_SUCCESS;};
 auto wait=[&](uint64_t tick,uint64_t deadline){assert(deadline==500000000);s.master.tick=tick;return VK_SUCCESS;};
 assert(T249::CreateWithRetry(&s,nullptr,2097152,attempt,wait)==VK_SUCCESS);
 assert(calls==2 && T198::returned==1048576 && T249::recovered==1);
 s.completed=false;calls=0;allocs=2;
 auto fail=[&](){++calls;return VK_ERROR_OUT_OF_DEVICE_MEMORY;};
 auto blocked=[&](uint64_t,uint64_t){return VK_TIMEOUT;};
 assert(T249::CreateWithRetry(&s,nullptr,2097152,fail,blocked)==VK_ERROR_OUT_OF_DEVICE_MEMORY);
 assert(calls==2 && T198::returned==1048576 && T249::attempts==2);
 lift_session_end();
}
