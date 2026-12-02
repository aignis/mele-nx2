// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <atomic>
#include <array>
#include <chrono>
#include <cstdint>
#ifndef T2217_TRACE
#define T2217_TRACE 0
#endif
#if T2217_TRACE != 0 && T2217_TRACE != 1
#error T2217_TRACE must be 0 or 1
#endif
#if T2217_TRACE
#ifdef __SWITCH__
#include <switch.h>
#elif defined(__linux__)
#include <unistd.h>
#include <sys/syscall.h>
#endif
#endif
namespace T2217 {
enum Kind : uint64_t { BridgeEnter=1,BridgeExit,Enqueue,Notify,QueueWaitBegin,QueueWaitEnd,
 CpEnter,CpExit,CpComplete,TicketWaitBegin,TicketWaitEnd,IdleWaitBegin,IdleWaitEnd,
 SubmitEnter,SubmitExit,FenceWaitBegin,FenceWaitEnd,FrameEnter,FrameExit,CommandEnter,CommandExit,PublishFailed,CommandWaitBegin,CommandWaitEnd };
struct Context { uint64_t batch{},frame{}; };
struct Event { uint64_t serial{},ns{},tid{},kind{},batch{},frame{},object{},value{}; };
constexpr uint64_t Capacity=16384;
static_assert(sizeof(Event)==64);
static_assert(std::atomic<uint64_t>::is_always_lock_free);
#if T2217_TRACE
// Reuses the bounded publication/release-acquire pattern of Blackbox116::Ring.
// Append-only capture avoids silent overwrite; slots become immutable after commit.
struct Slot { std::atomic<bool> ready{}; Event event{}; };
inline std::array<Slot,Capacity> slots{};
inline constexpr uint64_t StorageBytes(){return sizeof(slots);}
inline std::atomic<uint64_t> next{},lost{},ids{},frames{};
inline std::atomic<bool> armed{};
inline bool Arm(){bool no=false;return armed.compare_exchange_strong(no,true,std::memory_order_relaxed);}
inline thread_local Context current{};
inline uint64_t Now(){return std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count();}
inline uint64_t Tid(){
#ifdef __SWITCH__
 u64 tid=0; return R_SUCCEEDED(svcGetThreadId(&tid,CUR_THREAD_HANDLE))?tid:0;
#elif defined(__linux__)
 return static_cast<uint64_t>(syscall(SYS_gettid));
#else
 return 0; // Unsupported identity is explicit; never a hashed pseudo-TID.
#endif
}
inline Context Current(){return current;}
inline Context NewBatch(){return {ids.fetch_add(1,std::memory_order_relaxed)+1,frames.load(std::memory_order_relaxed)};}
inline Context NewFrame(){return {0,frames.fetch_add(1,std::memory_order_relaxed)+1};}
inline void Emit(Kind kind,uint64_t object=0,uint64_t value=0){
 if(!armed.load(std::memory_order_relaxed))return;
 const auto i=next.fetch_add(1,std::memory_order_relaxed);
 if(i>=Capacity){lost.fetch_add(1,std::memory_order_relaxed);return;}
 auto& s=slots[i];s.event={i+1,Now(),Tid(),kind,current.batch,current.frame,object,value};
 s.ready.store(true,std::memory_order_release);
}
inline bool Read(uint64_t index,Event& out){if(index>=Capacity || !slots[index].ready.load(std::memory_order_acquire))return false;out=slots[index].event;return true;}
struct Bind {Context old; explicit Bind(Context c):old(current){current=c;} ~Bind(){current=old;}};
inline bool Armed(){return armed.load(std::memory_order_relaxed);}
inline uint64_t Attempts(){return next.load(std::memory_order_relaxed);}
inline uint64_t Lost(){return lost.load(std::memory_order_relaxed);}
#else
inline constexpr uint64_t StorageBytes(){return 0;}
inline bool Arm(){return false;}
inline Context Current(){return {};}
inline Context NewBatch(){return {};}
inline Context NewFrame(){return {};}
inline void Emit(Kind,uint64_t=0,uint64_t=0){}
inline bool Read(uint64_t,Event&){return false;}
struct Bind {explicit Bind(Context){}};
inline bool Armed(){return false;}
inline uint64_t Attempts(){return 0;}
inline uint64_t Lost(){return 0;}
#endif
struct Scope {Kind end;uint64_t object,value;Scope(Kind begin,Kind finish,uint64_t o=0,uint64_t v=0):end(finish),object(o),value(v){Emit(begin,o,v);}~Scope(){Emit(end,object,value);}};
} // namespace T2217
