#pragma once
#include <cassert>
#include <cerrno>
#include <functional>
#include <string>
#include "t2004_owned_submit.h"
using u32=uint32_t;using u64=uint64_t;
struct FakeGpu {
 using CmdBuffer=std::pair<std::span<const u32>,std::span<const u32>>;
 struct Entry {CmdBuffer words;u64 ticket{};};
 std::deque<Entry> work;
 std::vector<std::vector<u32>> consumed;
 u64 requested{},completed{};unsigned waits{},flushes{};int fail_after=-1;
 bool stopped=false,device_lost=false;
 void Step(){assert(!work.empty());auto e=work.front();
  if(e.ticket){if(device_lost)throw std::runtime_error("DeviceLost");completed=e.ticket;++flushes;}
  else {consumed.emplace_back(e.words.first.begin(),e.words.first.end());consumed.emplace_back(e.words.second.begin(),e.words.second.end());}
  work.pop_front();
 }
 u64 SubmitOwnedGfx(std::span<const CmdBuffer> pairs,bool& published){
  published=false;for(auto p:pairs){if(fail_after==0)throw std::bad_alloc();if(fail_after>0)--fail_after;work.push_back({p,0});published=true;}
  if(fail_after==0)throw std::bad_alloc();
  work.push_back({{},++requested});published=true;return requested;
 }
 bool IsSubmitComplete(u64 t)const{return completed>=t;}
 bool WaitSubmitTicket(u64 t){++waits;if(stopped||device_lost)return false;while(completed<t)Step();return true;}
 void Stop(){work.clear();stopped=true;}
};
struct Context {
 FakeGpu engine;FakeGpu* gpu=&engine;bool faulted=false,cache_boundary=false;
 T2004::Queue<FakeGpu> pending;
 ~Context(){engine.Stop();}
};
extern Context* fixture;
inline Context& active(){if(!fixture||fixture->faulted)throw std::runtime_error("backend faulted");return *fixture;}
inline bool range(u64 a,u64 n){return a>=0x400000 && a<=0x2000000 && n<=0x2000000-a;}
template<class F>int invoke(const char*,F&& f){try{f();return 0;}catch(const std::exception&){return -EIO;}}
