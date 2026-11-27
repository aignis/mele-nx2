// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <algorithm>
#include <atomic>
#include <cstdint>
#include <cstdio>
#include <mutex>
#include <string>
#include <vector>
namespace Vulkan { class Scheduler; class Instance; }
namespace T487 {
struct Pass { uint32_t index; bool compute; uint64_t hash; uint32_t draws; int lds; double gpu_us; };
inline std::atomic<unsigned> state{0}; // idle, publishing, requested, capturing
inline std::mutex request_mutex;
inline std::string path;
inline bool Request(const std::string& name) {
 unsigned expected=0;
 if(!state.compare_exchange_strong(expected,1,std::memory_order_acquire)) return false;
 { std::lock_guard lock(request_mutex); path=name; }
 state.store(2,std::memory_order_release); return true;
}
inline bool Active() {return state.load(std::memory_order_relaxed)==3;}
inline void Sort(std::vector<Pass>& v) {
 std::stable_sort(v.begin(),v.end(),[](const Pass& a,const Pass& b){return a.gpu_us>b.gpu_us;});
}
inline int Write(FILE* f,std::vector<Pass> v,unsigned dropped) {
 Sort(v);
 if(std::fprintf(f,"gpu_passes count=%zu dropped=%u lds=-1_unknown hash=0_mixed_or_missing\n",v.size(),dropped)<0)return -1;
 const size_t limit=std::min<size_t>(v.size(),100);
 for(size_t i=0;i<limit;++i) {const auto& p=v[i]; if(std::fprintf(f,"index=%u type=%s hash=%016llx draws=%u lds_barriers=%d gpu_us=%.3f\n",p.index,p.compute?"compute":"draw",(unsigned long long)p.hash,p.draws,p.lds,p.gpu_us)<0)return -1;}
 return std::ferror(f)?-1:0;
}
void FrameBoundary(Vulkan::Scheduler&,const Vulkan::Instance&);
void Cancel(Vulkan::Scheduler&);
void BeginRender(Vulkan::Scheduler&);
void EndRender(Vulkan::Scheduler&);
void Draw(uint64_t hash);
void BeginCompute(Vulkan::Scheduler&,uint64_t hash,int lds);
void EndCompute(Vulkan::Scheduler&);
}
