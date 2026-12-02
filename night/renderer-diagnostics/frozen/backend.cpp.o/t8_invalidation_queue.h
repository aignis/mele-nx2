// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <array>
#include <cstdint>
#include <mutex>
#include <algorithm>
namespace T8 {
class InvalidationQueue {
public:
 struct Range { uint64_t begin,end; };
 struct Batch { std::array<Range,64> ranges{}; size_t count=0; bool failed=false; };
 enum class State { Accepted, Full, Invalid, Closed };
 struct Attempt {State state; uint64_t session;};
 void Open(uint64_t lo,uint64_t hi) { std::lock_guard lock(mutex); pending={}; lower=lo;upper=hi; accepting=true;failed=false;++session; }
 Attempt Push(uint64_t addr,uint64_t size) {
  std::lock_guard lock(mutex);
  if(!accepting)return {State::Closed,session};
  if(!size)return {State::Accepted,session};
  if(addr<lower || addr>upper || size>upper-addr){failed=true;return {State::Invalid,session};}
  Range r{addr,addr+size};
  if(pending.count) {
   auto& tail=pending.ranges[pending.count-1];
   // Only merge connected ranges: NEVER synthesize an unrequested gap.
   if(r.begin<=tail.end && tail.begin<=r.end) {tail={std::min(tail.begin,r.begin),std::max(tail.end,r.end)};return {State::Accepted,session};}
  }
  if(pending.count==pending.ranges.size())return {State::Full,session};
  pending.ranges[pending.count++]=r;return {State::Accepted,session};
 }
 Batch Take(bool close=false) {std::lock_guard lock(mutex);auto out=pending;out.failed=failed;pending={};if(close)accepting=false;return out;}
 bool Current(uint64_t id) {std::lock_guard lock(mutex);return accepting && session==id;}
private:
 std::mutex mutex; Batch pending{}; uint64_t lower=0,upper=0,session=0;bool accepting=false,failed=false;
};
}
