// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <array>
#include <cstdint>
namespace T2798 {
enum class Operation : uint32_t { BufferCopy=1, ImageCopy=2, Detile=3 };
struct Slot { uint64_t generation{}, ticket{}; Operation operation{}; unsigned state{}; };
// 0 free, 1 recording, 2 closed/unsubmitted, 3 submitted. No reuse before query success.
struct Ring {
 static constexpr unsigned Count=64;
 std::array<Slot,Count> slots{};
 uint64_t sequence{}, dropped{};
 uint64_t Begin(Operation op) {
  for(unsigned i=0;i<Count;++i) if(!slots[i].state) {
   auto& s=slots[i]; s={++sequence,0,op,1}; return (s.generation<<8)|(i+1);
  }
  ++dropped; return 0;
 }
 bool End(uint64_t token) {
  if(!token || (token&255)>Count) return false;
  auto& s=slots[(token&255)-1];
  if(s.generation!=(token>>8)||s.state!=1) return false;
  s.state=2; return true;
 }
 void Submit(uint64_t ticket) { for(auto& s:slots) if(s.state==2) {s.ticket=ticket;s.state=3;} }
 bool Ready(unsigned i,uint64_t completed) const {return slots[i].state==3 && slots[i].ticket<=completed;}
 bool Recycle(unsigned i,uint64_t generation,bool completed,bool available) {
  auto& s=slots[i];if(s.state!=3||s.generation!=generation||!completed||!available)return false;
  s.state=0;return true;
 }
 uint64_t LastTicket() const {uint64_t t=0;for(auto& s:slots)if(s.ticket>t)t=s.ticket;return t;}
};
}
namespace Vulkan {
class Scheduler;
#ifdef __SWITCH__
uint64_t BeginCopyProbe(Scheduler&,T2798::Operation);
void EndCopyProbe(Scheduler&,uint64_t);
#else
inline uint64_t BeginCopyProbe(Scheduler&,T2798::Operation){return 0;}
inline void EndCopyProbe(Scheduler&,uint64_t){}
#endif
}
namespace T2798 {
struct Scope {
 Vulkan::Scheduler& scheduler;uint64_t token;
 Scope(Vulkan::Scheduler& s,Operation op):scheduler(s),token(Vulkan::BeginCopyProbe(s,op)){}
 ~Scope(){if(token)Vulkan::EndCopyProbe(scheduler,token);}
 Scope(const Scope&)=delete;Scope& operator=(const Scope&)=delete;
};
}
