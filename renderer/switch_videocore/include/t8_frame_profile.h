// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <atomic>
#include <chrono>
#ifdef __SWITCH__
#define u128 nx_u128
#include <switch.h>
#undef u128
#endif
namespace T8::Profile {
inline uint64_t Now() {
#ifdef __SWITCH__
 return armTicksToNs(armGetSystemTick()); // existing platform clock: CNTPCT, not forbidden CNTVCT
#else
 return std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count();
#endif
}
inline std::atomic<uint64_t> scan{},upload{},finish{},cp{};
struct Scope {std::atomic<uint64_t>& sum;uint64_t start=Now();~Scope(){sum.fetch_add(Now()-start,std::memory_order_relaxed);}};
}
