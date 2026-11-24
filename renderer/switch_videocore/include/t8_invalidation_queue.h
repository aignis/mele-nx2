// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <array>
#include <cstdint>
#include <mutex>
#include <algorithm>
namespace T8 {
class InvalidationQueue {
public:
 struct Range { uint64_t begin,end; }; // half-open, validated before enqueue
 struct Batch { std::array<Range,64> ranges{}; size_t count=0; uint64_t collapsed=0; };
 void Open(uint64_t lo,uint64_t hi) { std::lock_guard lock(mutex); pending={}; lower=lo;upper=hi; accepting=true; }
 bool Push(uint64_t addr,uint64_t size) {
  std::lock_guard lock(mutex);
  if(!accepting || !size)return true;
  if(addr<lower || addr>upper || size>upper-addr)return false;
  Range r{addr,addr+size};
  if(pending.count) {
   auto& tail=pending.ranges[pending.count-1];
   if(r.begin<=tail.end && tail.begin<=r.end) {tail={std::min(tail.begin,r.begin),std::max(tail.end,r.end)};return true;}
  }
  if(pending.count==pending.ranges.size()) {
   for(size_t i=0;i<pending.count;i++){r.begin=std::min(r.begin,pending.ranges[i].begin);r.end=std::max(r.end,pending.ranges[i].end);}
   pending.count=0;pending.collapsed++;
  }
  pending.ranges[pending.count++]=r;return true;
 }
 Batch Take(bool close=false) {std::lock_guard lock(mutex);auto out=pending;pending={};if(close)accepting=false;return out;}
private:
 std::mutex mutex; Batch pending{}; uint64_t lower=0,upper=0;bool accepting=false;
};
}
