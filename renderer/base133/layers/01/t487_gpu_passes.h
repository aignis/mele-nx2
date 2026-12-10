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
enum class Category { Draw, Compute, UploadDetile, Stencil, StencilFlush, StencilDetile, StencilCopy };
struct Pass {
 uint32_t index; bool compute; uint64_t hash; uint32_t draws; int lds; double gpu_us; Category category=Category::Draw;
 uint16_t width=0; uint16_t height=0; uint16_t num_color_attachments=0; bool has_depth=false; uint32_t submit_idx=0;
};
inline const char* CategoryName(Category c) { switch(c) { case Category::Draw: return "DRAW"; case Category::Compute: return "COMPUTE"; case Category::UploadDetile: return "UPLOAD/DETILE"; case Category::Stencil: return "STENCIL"; case Category::StencilFlush: return "STENCIL_FLUSH"; case Category::StencilDetile: return "STENCIL_DETILE"; case Category::StencilCopy: return "STENCIL_COPY"; } return "UNKNOWN"; }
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
inline int Write(FILE* f,std::vector<Pass> v,unsigned dropped,unsigned submits=0) {
 double totals[7]={}; unsigned max_submit=0;
 struct TargetSum { uint16_t width, height, num_color_attachments; bool has_depth; unsigned passes; uint32_t draws; double gpu_us; };
 struct SubmitSum { uint32_t submit_idx; unsigned passes; uint32_t draws; double gpu_us; };
 std::vector<TargetSum> targets;
 std::vector<SubmitSum> submit_sums;
 for(const auto& p:v) {
  totals[static_cast<unsigned>(p.category)] += p.gpu_us;
  if(p.submit_idx>max_submit) max_submit=p.submit_idx;
  auto ti=std::find_if(targets.begin(),targets.end(),[&](const TargetSum& t){
   return t.width==p.width && t.height==p.height && t.num_color_attachments==p.num_color_attachments && t.has_depth==p.has_depth;
  });
  if(ti==targets.end()) targets.push_back({p.width,p.height,p.num_color_attachments,p.has_depth,1,p.draws,p.gpu_us});
  else { ++ti->passes; ti->draws+=p.draws; ti->gpu_us+=p.gpu_us; }
  auto si=std::find_if(submit_sums.begin(),submit_sums.end(),[&](const SubmitSum& s){ return s.submit_idx==p.submit_idx; });
  if(si==submit_sums.end()) submit_sums.push_back({p.submit_idx,1,p.draws,p.gpu_us});
  else { ++si->passes; si->draws+=p.draws; si->gpu_us+=p.gpu_us; }
 }
 const unsigned submit_count=submits ? submits : (v.empty() ? 0u : max_submit+1u);
 Sort(v);
 std::stable_sort(targets.begin(),targets.end(),[](const TargetSum& a,const TargetSum& b){return a.gpu_us>b.gpu_us;});
 std::stable_sort(submit_sums.begin(),submit_sums.end(),[](const SubmitSum& a,const SubmitSum& b){return a.submit_idx<b.submit_idx;});
 if(std::fprintf(f,"gpu_passes count=%zu dropped=%u submits=%u lds=-1_unknown hash=0_mixed_or_missing\n",v.size(),dropped,submit_count)<0)return -1;
 const size_t limit=std::min<size_t>(v.size(),100);
 for(size_t i=0;i<limit;++i) {
  const auto& p=v[i];
  if(std::fprintf(f,"index=%u type=%s category=%s hash=%016llx draws=%u lds_barriers=%d width=%u height=%u num_color_attachments=%u has_depth=%u submit_idx=%u gpu_us=%.3f\n",
   p.index,p.compute?"compute":"draw",CategoryName(p.category),(unsigned long long)p.hash,p.draws,p.lds,
   unsigned(p.width),unsigned(p.height),unsigned(p.num_color_attachments),unsigned(p.has_depth?1u:0u),unsigned(p.submit_idx),p.gpu_us)<0)return -1;
 }
 if(std::fprintf(f,"gpu_ms UPLOAD/DETILE=%.6f STENCIL=%.6f COMPUTE=%.6f DRAW=%.6f\n",totals[2]/1000.,(totals[3]+totals[4]+totals[5]+totals[6])/1000.,totals[1]/1000.,totals[0]/1000.)<0)return -1;
 if(std::fprintf(f,"stencil_gpu_ms STENCIL_FLUSH=%.6f STENCIL_DETILE=%.6f STENCIL_COPY=%.6f\n",totals[4]/1000.,totals[5]/1000.,totals[6]/1000.)<0)return -1;
 for(const auto& t:targets) {
  if(std::fprintf(f,"target_gpu_ms width=%u height=%u num_color_attachments=%u has_depth=%u passes=%u draws=%u gpu_ms=%.6f\n",
   unsigned(t.width),unsigned(t.height),unsigned(t.num_color_attachments),unsigned(t.has_depth?1u:0u),t.passes,t.draws,t.gpu_us/1000.)<0)return -1;
 }
 for(const auto& s:submit_sums) {
  if(std::fprintf(f,"submit_gpu_ms submit_idx=%u passes=%u draws=%u gpu_ms=%.6f\n",
   unsigned(s.submit_idx),s.passes,s.draws,s.gpu_us/1000.)<0)return -1;
 }
 return std::ferror(f)?-1:0;
}
void FrameBoundary(Vulkan::Scheduler&,const Vulkan::Instance&);
void Cancel(Vulkan::Scheduler&);
void NextSubmit(Vulkan::Scheduler&);
void BeginRender(Vulkan::Scheduler&);
void EndRender(Vulkan::Scheduler&);
void Draw(uint64_t hash);
void BeginCompute(Vulkan::Scheduler&,uint64_t hash,int lds);
void EndCompute(Vulkan::Scheduler&);
// Bracket transfer commands outside a render pass. A capture can include one such
// scope at a time; call EndCategory before beginning another.
void BeginCategory(Vulkan::Scheduler&, Category);
void EndCategory(Vulkan::Scheduler&);
}
