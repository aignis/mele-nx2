/* SPDX-License-Identifier: MIT */
#pragma once
#include "lift_generation_pause.h"
#include <cstdint>
#include <cstdlib>
#include <atomic>
#include <memory>
namespace T8 {
/* One packet, not the CP OS thread: leave is transferable to the GPU retirement
 * executor. Keep this object alive through the timeline callback, even after the
 * PM4 coroutine advances/dies. Admission must yield its coroutine when false. */
class CpDmaWrite {
 uint64_t handle;bool active{};std::atomic<bool> retired{};
public:
 const uint64_t dst,src;const uint32_t bytes;
 CpDmaWrite(uint64_t d,uint64_t s,uint32_t n,const char*label="CP DMA_DATA memory->memory in flight"):handle(lift_pause_writer_register(d,label)),dst(d),src(s),bytes(n){}
 bool TryEnter(){if(active)abort();active=lift_pause_writer_try_enter(handle);return active;}
 void Retire(){if(!active)abort();lift_pause_writer_leave(handle);active=false;retired.store(true,std::memory_order_release);}
 bool Done()const{return retired.load(std::memory_order_acquire);}
 ~CpDmaWrite(){if(active)abort();lift_pause_writer_unregister(handle);}
 CpDmaWrite(const CpDmaWrite&)=delete;
};
}
