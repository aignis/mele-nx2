// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include "t55_cpu_trace.h"
#include <array>
#include <atomic>
#include <chrono>
#include <cstdio>
#include <vulkan/vulkan.h>
#ifndef T577_ENABLE
#define T577_ENABLE 0
#endif
namespace T577 {
// Explicit single-use capture. One scheduler claims the request; never rearmed.
constexpr unsigned Capacity=4096, Queues=8, PollBudget=64;
constexpr uint64_t Frozen=uint64_t{1}<<63;
inline std::atomic<bool> fatal{false};
// 0 inactive, 1 requested, 2 recording, 3 saturated, 4 error.
inline std::atomic<unsigned> state{0}, rejected{0};
extern "C" void lift_overlay_log(const char*, ...) __attribute__((weak));
inline uint64_t Now(){return std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count();}
inline const char* Status(){static const char* s[]={"Inactiva","Solicitada","Grabando","Saturada","Error"};return s[state.load(std::memory_order_acquire)];}
inline bool Request(){unsigned expected=0;bool ok=T577_ENABLE && state.compare_exchange_strong(expected,1,std::memory_order_acq_rel);
 if(!ok)rejected.fetch_add(1);
 if(lift_overlay_log)lift_overlay_log("T579_ARM ts_ns=%llu accepted=%u state=%s rejected=%u",(unsigned long long)Now(),unsigned(ok),Status(),rejected.load());return ok;}

struct Record { uint64_t queue,submit,id,graphics,compute,observed_ns; };
struct Window {
 VkDevice device{}; uint64_t queue{},stream{};
 std::array<VkEvent,Capacity> events{};
 std::array<Record,Capacity> rows{};
 std::array<std::atomic<bool>,Capacity> observed{};
 std::array<T55::PublishedRow,Capacity> scopes{}; // producer only
 unsigned used{},submitted{},cursor{},created{};
 bool enabled{};
 std::atomic<bool> initialized{false};
 std::atomic<uint64_t> latest{0}; // release publication + fatal freeze in one atomic
 std::atomic<unsigned> published{0};
 std::atomic<uint64_t> saturated{0},record_ns{0},poll_ns{0},polls{0},errors{0},init_ns{0};
 bool Init(VkDevice d,uint64_t q,PFN_vkCreateEvent create) {
  device=d;queue=q;auto start=std::chrono::steady_clock::now();
  VkEventCreateInfo ci{VK_STRUCTURE_TYPE_EVENT_CREATE_INFO};
  VkResult rc=VK_SUCCESS;
  while(created<Capacity && (rc=create(d,&ci,nullptr,&events[created]))==VK_SUCCESS)++created;
  enabled=created==Capacity;
  if(!enabled){errors.fetch_add(1);enabled=false;state.store(4,std::memory_order_release);if(lift_overlay_log)lift_overlay_log("T579_ERROR ts_ns=%llu init_rc=%d",(unsigned long long)Now(),int(rc));}
  if(lift_overlay_log)lift_overlay_log("T579_INIT ts_ns=%llu stream=%llu created=%u enabled=%u",(unsigned long long)Now(),(unsigned long long)stream,created,unsigned(enabled));
  init_ns.store(std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-start).count());
  initialized.store(true,std::memory_order_release);return enabled;
 }
 void Mark(VkCommandBuffer cmd,uint64_t submit,uint64_t gfx,uint64_t cs,PFN_vkCmdSetEvent fn,const T55::Row* scope=nullptr) {
  if(!enabled || fatal.load(std::memory_order_acquire))return;
  if(used==Capacity)return;
  auto start=std::chrono::steady_clock::now(); auto i=used++;
  rows[i]={queue,submit,i+1,gfx,cs,0};
  T55::Row map{};if(scope)map=*scope;else{map.name="scope_unavailable";map.fault=T55::Unknown;}map.ordinal=i+1;map.kind=T55::Kind::Marker;map.words[0]=stream;map.words[1]=i+1;map.count=12;map.words[8]=gfx;map.words[9]=cs;map.words[10]=submit;scopes[i].Store(map);
  fn(cmd,events[i],VK_PIPELINE_STAGE_ALL_COMMANDS_BIT);
  if(i==0 && lift_overlay_log)lift_overlay_log("T579_FIRST ts_ns=%llu submit=%llu id=1",(unsigned long long)Now(),(unsigned long long)submit);
  if(used==Capacity){saturated.store(1);state.store(3,std::memory_order_release);
   if(lift_overlay_log){lift_overlay_log("T579_SATURATED ts_ns=%llu submit=%llu last_id=%u",(unsigned long long)Now(),(unsigned long long)submit,used);Log();}}

  record_ns.fetch_add(std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-start).count(),std::memory_order_relaxed);
 }
 void Poll(PFN_vkGetEventStatus fn) {
  if(!enabled || published.load()==Capacity || !submitted || fatal.load(std::memory_order_acquire))return;
  auto start=std::chrono::steady_clock::now();
  for(unsigned n=0;n<PollBudget && n<submitted;++n) {
   if(fatal.load(std::memory_order_acquire))break;
   auto i=cursor++%submitted;
   if(observed[i])continue;
   auto rc=fn(device,events[i]);polls.fetch_add(1,std::memory_order_relaxed);
   if(rc==VK_EVENT_SET) {
    observed[i]=true;
    rows[i].observed_ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count();
    auto old=latest.load(std::memory_order_relaxed);
    while(!(old&Frozen) && old<i+1 && !latest.compare_exchange_weak(old,i+1,std::memory_order_release,std::memory_order_relaxed)){}
    published.fetch_add(1,std::memory_order_relaxed);
    if(i+1==Capacity && saturated.load())Log();
   } else if(rc!=VK_EVENT_RESET) {errors.fetch_add(1);enabled=false;state.store(4,std::memory_order_release);if(lift_overlay_log)lift_overlay_log("T579_ERROR ts_ns=%llu rc=%d id=%u",(unsigned long long)Now(),int(rc),i+1);Log();if(rc==VK_ERROR_DEVICE_LOST){fatal.store(true,std::memory_order_release);Freeze();}break;}
  }
  poll_ns.fetch_add(std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-start).count(),std::memory_order_relaxed);
 }
 void Log() const {if(lift_overlay_log)Dump([](const char* s,int){lift_overlay_log("%s",s);});}
 void Freeze(){latest.fetch_or(Frozen,std::memory_order_acq_rel);}
 template<class Emit> void Dump(Emit emit) const {
  char line[640];auto id=latest.load(std::memory_order_acquire)&~Frozen;
  emit(line,std::snprintf(line,sizeof line,"T657_EVENTS stream=%llu scope=all_commands_preceding_marker_in_same_command_buffer unmarked=all_other_operations_no_completion_claim prefix_complete=0 capacity=%u\n",(unsigned long long)stream,Capacity));
  for(unsigned i=0;i<Capacity;++i){T55::Row r{};if(!scopes[i].Read(i+1,r))continue;emit(line,std::snprintf(line,sizeof line,"T657_EVENT stream=%llu id=%u queue=%llx tick=%llu domain=%llx cmd=%llx first=%llu last=%llu target_work=%llu pass_begin=%llu pass_end=%llu guest=%llu graphics=%llx compute=%llx submit_tick=%llu observed=%u metadata_fault=%u prefix_complete=0\n",(unsigned long long)r.words[0],i+1,(unsigned long long)r.queue,(unsigned long long)r.tick,(unsigned long long)r.domain,(unsigned long long)r.object,(unsigned long long)r.words[2],(unsigned long long)r.words[3],(unsigned long long)r.words[4],(unsigned long long)r.words[5],(unsigned long long)r.words[6],(unsigned long long)r.words[7],(unsigned long long)r.words[8],(unsigned long long)r.words[9],(unsigned long long)r.words[10],unsigned(observed[i].load()),r.fault));}
  if(id) {const auto& a=rows[id-1];emit(line,std::snprintf(line,sizeof line,"T577_PROGRESS stream=%llu queue=%llu submit=%llu id=%llu graphics=%016llx compute=%016llx observed_ns=%llu lower_bound=1 prefix_complete=0 culprit_proof=0 scope=all_commands_preceding_marker_in_same_command_buffer\n",(unsigned long long)stream,(unsigned long long)a.queue,(unsigned long long)a.submit,(unsigned long long)a.id,(unsigned long long)a.graphics,(unsigned long long)a.compute,(unsigned long long)a.observed_ns));}
  if(!id)emit(line,std::snprintf(line,sizeof line,"T577_PROGRESS stream=%llu id=0 confirmed=none lower_bound=1 prefix_complete=0 culprit_proof=0\n",(unsigned long long)stream));
  emit(line,std::snprintf(line,sizeof line,"T577_COST stream=%llu capacity=%u published=%u saturated=%llu init_ns=%llu record_ns=%llu poll_ns=%llu polls=%llu errors=%llu\n",(unsigned long long)stream,Capacity,published.load(),(unsigned long long)saturated.load(),(unsigned long long)init_ns.load(),(unsigned long long)record_ns.load(),(unsigned long long)poll_ns.load(),(unsigned long long)polls.load(),(unsigned long long)errors.load()));
 }
 // Called only after the scheduler's existing lifetime wait, never by fatal code.
 void Destroy(PFN_vkDestroyEvent fn){for(unsigned i=0;i<created;++i)fn(device,events[i],nullptr);}
};
inline std::array<Window,Queues> windows;
inline std::atomic<unsigned> allocated{0};
inline Window* Allocate(){auto i=allocated.fetch_add(1);if(i>=Queues)return nullptr;windows[i].stream=i+1;return &windows[i];}
inline void Freeze(){T55::trace.Freeze();fatal.store(true,std::memory_order_release);for(auto& w:windows)w.Freeze();}
}
