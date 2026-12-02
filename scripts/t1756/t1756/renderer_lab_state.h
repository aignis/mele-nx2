#pragma once
#include "renderer_lab_v1.h"
#include <atomic>
#include <chrono>
namespace RendererLab1756 {
static_assert(std::atomic<uint64_t>::is_always_lock_free);
inline constinit std::atomic<uint32_t> requested{}, active{};
inline constinit std::atomic<uint64_t> epoch{}, boundaries{}, batches{}, ranges{}, bytes{}, detection_ns{};
inline void ApplyBoundary() noexcept {
 const auto next=requested.load(std::memory_order_acquire);
 if(active.exchange(next,std::memory_order_acq_rel)!=next) epoch.fetch_add(1,std::memory_order_release);
 boundaries.fetch_add(1,std::memory_order_relaxed);
}
// Deliberately read no guest memory: existing tracking has no exclusive-writer
// certificate valid through submit. A missing proof always retains the range.
// This measures rejection cost only, not a hypothetical page scan/hash cost.
inline void RetainUncertified(uint64_t count,uint64_t size) noexcept {
 if(!(active.load(std::memory_order_relaxed)&RENDERER_LAB_V1_CHANGED_FLUSH_RANGES)) return;
 const auto begin=std::chrono::steady_clock::now();
 batches.fetch_add(1,std::memory_order_relaxed);
 ranges.fetch_add(count,std::memory_order_relaxed);
 bytes.fetch_add(size,std::memory_order_relaxed);
 const auto ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-begin).count();
 detection_ns.fetch_add(static_cast<uint64_t>(ns),std::memory_order_relaxed);
}
}
