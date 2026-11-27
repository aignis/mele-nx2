// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <atomic>
#include <cstdint>
namespace T521 {
// SAMPLER: successful periodic saves, cumulative snapshot+write nanoseconds,
// and payload bytes of the latest successful save (without the cache header).
inline std::atomic<uint64_t> pipelines{}, saves{}, save_ns{}, bytes{};
constexpr uint64_t IntervalNs=60ull*1000*1000*1000;
struct Cadence {
 uint64_t last_attempt{}, saved_generation{};
 explicit Cadence(uint64_t now):last_attempt(now){}
 bool Due(uint64_t now,uint64_t generation)const{return generation>saved_generation && now>=last_attempt && now-last_attempt>=IntervalNs;}
 void Attempt(uint64_t now){last_attempt=now;}
 void Saved(uint64_t generation){saved_generation=generation;}
};
}
