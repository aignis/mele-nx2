#pragma once
#include <atomic>
#include <array>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <thread>
extern "C" const char* pf_switch_status(void) __attribute__((weak));
namespace Texture1520 {
// No object references or guest pointers survive capture. Hash validity is explicit.
enum Kind : uint32_t { Evict=1, Upload=2, Frame=3, Reset=4 };
enum Reason : uint32_t { Retire=1, GC=2, Recovery=3, CpuUpload=4, StencilUpload=5 };
struct Event {
 uint64_t uid{},address{},size{},bytes{},hash{},time_ns{},complete_ns{},tick{},frame{},epoch{},complete_frame{};
 uint32_t kind{},reason{},hash_valid{},width{},height{},depth{},format{},type{},levels{},layers{},samples{},pitch{},tile{},bits{},array_mode{},bank{},alt_tile{};
};
constexpr size_t Capacity=512, FileLimit=16384;
inline std::atomic<bool> enabled{false};
inline std::atomic_flag gate=ATOMIC_FLAG_INIT;
inline std::atomic<uint64_t> lost{},written{},file_lost{},accepted{},gated{};
inline std::array<Event,Capacity> queue{};
inline size_t count{};
inline std::atomic<uint64_t> frame{},epoch{};
struct Guard {bool held=!gate.test_and_set(std::memory_order_acquire);~Guard(){if(held)gate.clear(std::memory_order_release);}};
inline bool PushLocked(Event e){if(count==Capacity){++lost;return false;}e.frame=frame;e.epoch=epoch;queue[count++]=e;++accepted;return true;}
// Effective RUN is an atomic load in runtime 06a3fc77, returning immortal literals.
// The final RUN load under gate is the admission linearization point. A producer
// already admitted before DONE may finish its bounded copy; close joins it below.
inline bool Running(){if(!pf_switch_status)return false;const char* s=pf_switch_status();return s && !std::strcmp(s,"RUN");}
inline bool Admitting(){return enabled.load(std::memory_order_acquire) && Running();}
inline void Push(Event e){
 if(!enabled.load(std::memory_order_acquire))return;
 if(!Running()){++gated;return;}
 Guard g;if(!g.held){++lost;return;}
 if(!enabled.load(std::memory_order_acquire) || !Running()){++gated;return;}
 PushLocked(e);
}
// Writer/control only. Hooks never spin. Recheck under gate prevents late enqueue.
inline void CloseAdmission(){enabled.store(false,std::memory_order_release);
 while(gate.test_and_set(std::memory_order_acquire))std::this_thread::yield();
 gate.clear(std::memory_order_release);
}
// Caller is a successful presentation path, after CPU-confirmed semaphore progress.
// A pending upload is never called complete based on a post-DeviceLost marker.
inline void Presented(uint64_t known,uint64_t now){if(!enabled.load())return;++frame;Guard g;if(!g.held){++lost;return;}if(!enabled.load(std::memory_order_acquire))return;
 for(size_t i=0;i<count;++i)if(queue[i].kind==Upload && !queue[i].complete_ns && queue[i].epoch==epoch && queue[i].tick<=known){queue[i].complete_ns=now;queue[i].complete_frame=frame.load();}
 if(Running()){Event e{};e.kind=Frame;e.time_ns=now;e.tick=known;PushLocked(e);}
}
inline void NewEpoch(uint64_t now){if(!enabled.load())return;++epoch;frame=0;Guard g;if(!g.held){++lost;return;}if(!enabled.load(std::memory_order_acquire))return;size_t keep=0;for(size_t i=0;i<count;++i){if(queue[i].kind==Upload && !queue[i].complete_ns){++lost;}else queue[keep++]=queue[i];}count=keep;Event e{};e.kind=Reset;e.time_ns=now;PushLocked(e);}
// Called only by the existing cache writer, never by renderer hooks.
inline size_t Take(Event* out,size_t cap){Guard g;if(!g.held)return 0;size_t n=0,keep=0;
 for(size_t i=0;i<count;++i){const auto& e=queue[i];if(n<cap && (e.kind!=Upload || e.complete_ns)){out[n++]=e;}else queue[keep++]=e;}count=keep;return n;
}
inline size_t Pending(){Guard g;return g.held?count:SIZE_MAX;}
class Writer {
 FILE* file{};
public:
 explicit Writer(const char* path,bool on){if(on){file=std::fopen(path,"wb");if(file){std::fprintf(file,"T1520 v1 event_size=%zu capacity=%zu limit=%zu hash_valid_0=indeterminate frame=last_completed_T8_Profile\n",sizeof(Event),Capacity,FileLimit);enabled.store(true);}}}
 void Drain(){if(!file)return;std::array<Event,32> batch;size_t n;
  // Bounded work per cadence; hooks can continue concurrently.
  for(size_t b=0;b<Capacity/32 && (n=Take(batch.data(),batch.size()));++b)for(size_t i=0;i<n;++i){
   if(written.load()>=FileLimit){++file_lost;continue;}
   if(std::fwrite(&batch[i],sizeof(Event),1,file)!=1){++file_lost;enabled.store(false);}else ++written;
  }std::fflush(file);
 }
 ~Writer(){if(file){CloseAdmission();Drain();std::fprintf(file,"\nEND written=%llu lost=%llu file_lost=%llu pending=%zu accepted=%llu gated=%llu\n",(unsigned long long)written.load(),(unsigned long long)lost.load(),(unsigned long long)file_lost.load(),Pending(),(unsigned long long)accepted.load(),(unsigned long long)gated.load());std::fclose(file);}}
};
}
