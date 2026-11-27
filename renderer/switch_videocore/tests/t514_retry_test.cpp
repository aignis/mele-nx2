// SPDX-License-Identifier: GPL-2.0-or-later
#include "t249_oom_retry.h"
#include <cassert>
extern "C" void vmaCalculateStatistics(VmaAllocator, VmaTotalStatistics* out) { *out={}; }
extern "C" int t272_mark(const char*,const char*,uintptr_t,int32_t,uint64_t,uintptr_t) { return 0; }
void T249::t249_record(const T249::Report&) {}
struct Master { uint64_t KnownGpuTick() {return 0;} };
struct Scheduler {
 Master master; unsigned flushed{},popped{};
 uint64_t CurrentTick() {return 2;}
 Master* GetMasterSemaphore() {return &master;}
 void Flush() {++flushed;}
 void PopPendingOperations() {++popped;}
};
int main() {
 Scheduler scheduler; unsigned evictions=0,calls=0;
 T249::EvictionScope scope{[&] {
  assert(T249::recovering && T249::retiring_old);
  assert(!T249::KeepYoung(0)); assert(T249::KeepYoung(T249::Epoch())); ++evictions;
 }};
 auto attempt=[&] { return ++calls==1 ? VK_ERROR_OUT_OF_DEVICE_MEMORY : VK_SUCCESS; };
 auto wait=[](uint64_t,uint64_t){return VK_SUCCESS;};
 assert(T249::CreateWithRetry(&scheduler,{},1,attempt,wait)==VK_SUCCESS);
 assert(calls==2 && evictions==1 && scheduler.flushed==1 && scheduler.popped==1);
 assert(!T249::recovering && !T249::retiring_old);
 calls=0;
 { T249::CallbackScope callback;
  assert(T249::CreateWithRetry(&scheduler,{},1,attempt,wait)==VK_ERROR_OUT_OF_DEVICE_MEMORY);
 }
 assert(calls==1 && evictions==1);
 calls=0;
 assert(T249::CreateWithRetry(&scheduler,{},1,attempt,[](uint64_t,uint64_t){return VK_ERROR_DEVICE_LOST;})==VK_ERROR_DEVICE_LOST);
 assert(calls==1 && evictions==2 && scheduler.popped==1);
 assert(!T249::recovering && !T249::retiring_old);
}
