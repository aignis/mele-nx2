// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <atomic>
#include <cstdint>
namespace T514 {
// Shared by all VMA heaps/types, including allocations racing on different threads.
inline constexpr uint64_t Limit = 2252ull * 1024 * 1024;
inline std::atomic<uint64_t> committed{};
inline bool enabled{};
inline bool Reserve(uint64_t bytes) {
 auto old = committed.load(std::memory_order_relaxed);
 do { if (old > Limit || bytes > Limit - old) return false; }
 while (!committed.compare_exchange_weak(old, old + bytes, std::memory_order_acq_rel));
 return true;
}
inline void Release(uint64_t bytes) { committed.fetch_sub(bytes, std::memory_order_release); }
}
