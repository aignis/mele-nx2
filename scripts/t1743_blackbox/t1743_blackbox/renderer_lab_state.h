#pragma once
#include "renderer_lab_v1.h"
#include <atomic>
namespace RendererLabBlackbox {
inline constinit std::atomic<uint32_t> requested{};
inline constinit std::atomic<uint64_t> current{}, boundaries{};
inline bool Recording() noexcept {return !(uint32_t(current.load(std::memory_order_acquire))&RENDERER_LAB_V1_BLACKBOX_CAPTURE_DISABLED);}
inline void ApplyAtIdleBoundary() noexcept {
 const auto next=requested.load(std::memory_order_acquire);
 const auto old=current.load(std::memory_order_relaxed);
 if(uint32_t(old)!=next)current.store((((old>>32)+1)<<32)|next,std::memory_order_release);
 boundaries.fetch_add(1,std::memory_order_relaxed);
}
}
