#include <vk_mem_alloc.h>
#include "t249_oom_retry.h"
#include "t196_buffer_diag.h"
#include "lift_memory_trace.h"
#include "lift_session.h"
#include <cassert>
#include <cstring>
static unsigned calls;
extern "C" void vmaCalculateStatistics(VmaAllocator,VmaTotalStatistics*s){*s={};}
struct Master{uint64_t KnownGpuTick(){return 0;}};
struct Scheduler{Master m;uint64_t CurrentTick(){return 1;}Master*GetMasterSemaphore(){return &m;}void Flush(){assert(false);}void PopPendingOperations(){assert(false);}};
int main(int c,char**v){assert(c==2);assert(lift_session_reserve(v[1],"00000000000000000000000000000276",1,2));t196_init();auto token=lift_memory_begin("logical.host_oom",32,0,0,-1,0,0,"none",0);Scheduler s;auto attempt=[](){++calls;return VK_ERROR_OUT_OF_HOST_MEMORY;};auto wait=[](uint64_t,uint64_t){assert(false);return VK_SUCCESS;};assert(T249::CreateWithRetry(&s,nullptr,32,attempt,wait)==VK_ERROR_OUT_OF_HOST_MEMORY&&calls==1);lift_memory_end(token,"logical.host_oom",-1,0,0,-1,0,0,"none",0);}
