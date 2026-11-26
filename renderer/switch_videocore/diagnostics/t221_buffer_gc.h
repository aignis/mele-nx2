// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <unordered_map>
#include <vector>
#include "lift_gc_guard.h"
namespace T221 {
inline thread_local bool requested=false;
inline thread_local uint64_t wanted=0,last_retired=0;
struct Request {
 Request(uint64_t n=0){if(requested)std::abort();requested=true;wanted=n;last_retired=0;}
 ~Request(){requested=false;wanted=0;}
};
struct Stamp {uint64_t nonce,address,size,mapping;};
struct State {uint64_t sequence=0;std::unordered_map<uint32_t,Stamp> live;};
inline std::unordered_map<const void*,State> caches;
inline void Created(const void* cache,uint32_t id,uint64_t address,uint64_t size) {
 auto& state=caches[cache];if(++state.sequence==0)std::abort();
 state.live[id]={state.sequence,address,size,lift_gc_mapping_generation(address,size)};
}
}
