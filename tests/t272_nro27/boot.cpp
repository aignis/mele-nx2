#include "t249_oom_retry.h"
#include "t196_buffer_diag.h"
#include "lift_session.h"
#include <cassert>
#include <cstdlib>
#include <cstring>
#include <utility>
using u64=uint64_t;
static bool fail_refresh=false;static const char* mode;
extern "C" void vmaCalculateStatistics(VmaAllocator,VmaTotalStatistics* s){*s={};s->total.statistics.allocationCount=1;s->total.statistics.blockCount=1;}
namespace vk {enum class Result:int32_t{eSuccess=0,eErrorDeviceLost=-4};}
struct Device{auto getSemaphoreCounterValue(int){return std::pair{fail_refresh?vk::Result::eErrorDeviceLost:vk::Result::eSuccess,u64(1)};}};
struct Instance{Device GetDevice(){return {};}};
#define ASSERT_MSG(condition,...) do{if(!(condition))std::abort();}while(0)
namespace Vulkan {
struct MasterSemaphore {Instance instance;int value=0;int* semaphore=&value;std::atomic<u64> gpu_tick{0};u64 KnownGpuTick(){return gpu_tick.load();}void Refresh();};
// REFRESH_BODY
}
struct Scheduler{Vulkan::MasterSemaphore master;u64 cpu=1;
 u64 CurrentTick(){return cpu;}auto* GetMasterSemaphore(){return &master;}
 void Flush(){++cpu;fail_refresh=!strcmp(mode,"flush_lost");T272::Caller caller{"Scheduler::SubmitExecution"};master.Refresh();}
 void PopPendingOperations(){fail_refresh=!strcmp(mode,"pop_lost");T272::Caller caller{"Scheduler::PopPendingOperations"};master.Refresh();}
};
int main(int argc,char**argv){assert(argc==5);mode=argv[3];assert(lift_session_reserve(argv[1],argv[2],1,2));t196_init();Scheduler scheduler;unsigned calls=0;
 auto attempt=[&](){return ++calls==1?VK_ERROR_OUT_OF_DEVICE_MEMORY:VK_SUCCESS;};
 auto wait=[](u64,uint64_t){return VK_SUCCESS;};
 if(!strcmp(mode,"callback"))T249::callback_depth=1;
 if(!strcmp(mode,"nested"))T249::recovering=true;
 Scheduler* target=!strcmp(mode,"no_scheduler")?nullptr:&scheduler;
 auto result=T249::CreateWithRetry(target,nullptr,32768,attempt,wait);
 if(!strcmp(mode,"success"))assert(result==VK_SUCCESS&&calls==2);
 else assert(result==VK_ERROR_OUT_OF_DEVICE_MEMORY&&calls==1);
 lift_session_end();
}
