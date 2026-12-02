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
// Local SVC ABI declaration avoids libnx/libounce global u128 typedefs.
extern "C" uint32_t svcGetThreadId(uint64_t*, uint32_t);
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
// Bounded MPSC ring: one reservation attempt, never spin or wait for consumer/SD.
constexpr uint64_t Closed=uint64_t{1}<<63;
struct Slot {std::atomic<uint64_t> sequence{};Event event{};};
struct Ring {
 std::array<Slot,Capacity> slots{};
 std::atomic<uint64_t> tail{},head{},attempts{},lost{},gate{Closed};
 std::atomic<bool> started{};
 std::atomic_flag reader=ATOMIC_FLAG_INIT;
 Ring(){for(uint64_t i=0;i<Capacity;++i)slots[i].sequence.store(i,std::memory_order_relaxed);}
 bool Arm(){bool no=false;if(!started.compare_exchange_strong(no,true))return false;gate.store(0,std::memory_order_release);return true;}
 void Stop(){started.store(true,std::memory_order_relaxed);gate.fetch_or(Closed,std::memory_order_acq_rel);}
 bool Enter(){if(gate.load(std::memory_order_relaxed)&Closed)return false;
  if(gate.fetch_add(1,std::memory_order_acquire)&Closed){gate.fetch_sub(1,std::memory_order_release);return false;}return true;}
 void Leave(){gate.fetch_sub(1,std::memory_order_release);}
 bool Push(Event e){
  if(!Enter())return false;
  attempts.fetch_add(1,std::memory_order_relaxed);
  auto p=tail.load(std::memory_order_relaxed);auto& cell=slots[p%Capacity];
  if(cell.sequence.load(std::memory_order_acquire)!=p || !tail.compare_exchange_strong(p,p+1,std::memory_order_relaxed)){
   lost.fetch_add(1,std::memory_order_relaxed);Leave();return false;
  }
  e.serial=p+1;cell.event=e;cell.sequence.store(p+1,std::memory_order_release);Leave();return true;
 }
 bool Read(uint64_t index,Event& out){
  if(reader.test_and_set(std::memory_order_acquire))return false;
  const auto p=head.load(std::memory_order_relaxed);auto& cell=slots[p%Capacity];bool ok=false;
  if(index==p && cell.sequence.load(std::memory_order_acquire)==p+1){
   out=cell.event; // Complete copy precedes permission to reuse the slot.
   cell.sequence.store(p+Capacity,std::memory_order_release);head.store(p+1,std::memory_order_release);ok=true;
  }
  reader.clear(std::memory_order_release);return ok;
 }
};
inline Ring ring;
inline std::atomic<uint64_t> ids{},frames{};
inline thread_local Context current{};
inline constexpr uint64_t StorageBytes(){return sizeof(Ring);}
inline bool Arm(){return ring.Arm();}
inline void Stop(){ring.Stop();}
inline uint64_t Now(){return std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count();}
inline uint64_t Tid(){
#ifdef __SWITCH__
 uint64_t tid=0; return svcGetThreadId(&tid,0xFFFF8000u)==0?tid:0;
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
 if(ring.gate.load(std::memory_order_relaxed)&Closed)return;
 ring.Push({0,Now(),Tid(),kind,current.batch,current.frame,object,value});
}
inline bool Read(uint64_t index,Event& out){return ring.Read(index,out);}
struct Bind {Context old; explicit Bind(Context c):old(current){current=c;} ~Bind(){current=old;}};
inline bool Armed(){return ring.started.load() && !(ring.gate.load()&Closed);}
inline uint64_t Attempts(){return ring.attempts.load();}
inline uint64_t Lost(){return ring.lost.load();}
inline uint64_t Consumed(){return ring.head.load();}
inline uint64_t Reserved(){return ring.tail.load();}
inline uint64_t Inflight(){return ring.gate.load()&~Closed;}
inline bool Sealed(){return (ring.gate.load(std::memory_order_acquire)&Closed) && Inflight()==0;}
#else
inline constexpr uint64_t StorageBytes(){return 0;}
inline bool Arm(){return false;}
inline void Stop(){}
inline uint64_t Consumed(){return 0;}
inline uint64_t Reserved(){return 0;}
inline uint64_t Inflight(){return 0;}
inline bool Sealed(){return true;}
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
