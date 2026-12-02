#pragma once
#include "renderer_lab_v1.h"
#include <atomic>
namespace RendererLabV1 {
extern std::atomic<uint32_t> requested;
extern std::atomic<uint64_t> current;
inline bool Quiet() {return (current.load(std::memory_order_acquire)&RENDERER_LAB_V1_QUIET_DIAGNOSTICS)!=0;}
/* Single renderer owner, only after the CP queue is idle at present boundary. */
inline void ApplyAtIdleBoundary() {
 const auto next=requested.load(std::memory_order_acquire);
 const auto old=current.load(std::memory_order_relaxed);
 if(uint32_t(old)!=next)current.store(((old>>32)+1)<<32|next,std::memory_order_release);
}
}
