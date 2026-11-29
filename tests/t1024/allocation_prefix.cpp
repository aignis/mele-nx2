#include "lift_instrumentation.h"
#include "t514_budget.h"
#include <vulkan/vulkan.h>
#include <chrono>
#include <cassert>
#include <cstdio>
unsigned allocation_stats,allocation_errors,driver_calls,flip;
bool fail;
VkResult driver(VkDevice,const VkMemoryAllocateInfo*,const VkAllocationCallbacks*,VkDeviceMemory*out){*out=(VkDeviceMemory)(uintptr_t)1;if(flip==1)lift_instrumentation_set(0);if(flip==2){lift_instrumentation_set(1);lift_instrumentation_set(0);}return fail?VK_ERROR_OUT_OF_DEVICE_MEMORY:VK_SUCCESS;}
PFN_vkAllocateMemory allocate_real=driver;
namespace T881{void Observe(uint64_t,uint32_t,int32_t,bool,uint64_t){}}
void t537_allocate(uint64_t,uint32_t,int32_t,uint64_t){++allocation_stats;}
void record(const char*,const char*,bool){++allocation_errors;}
extern "C" void t8_diag_reset(){}
