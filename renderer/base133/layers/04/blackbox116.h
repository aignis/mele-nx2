#include "va1354.h"
// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <array>
#include <atomic>
#include <cstdint>
#include <cstring>
#include <algorithm>
#include "journal115.h"

namespace Blackbox116 {
inline uint64_t ClockNs() {return std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count();}
constexpr size_t Capacity=512, MaxBindings=256, PushBytes=256, RegistrySize=16384;
enum Incomplete : uint64_t { Overflow=1, UnknownResource=2, RegistryBusy=4, DirectAddresses=8, PushOverflow=16 };
template<class H> uint64_t Id(H h) { return uint64_t((typename H::CType)h); }
struct Resource { uint64_t kind{}, handle{}, generation{}, parent{}, offset{}, size{}, address{}, last{}, current{}, completed{}, parent_generation{}, extent{}; };
struct Binding { uint64_t binding{}, element{}, type{}, layout{}, sampler{}; Resource resource{}; };
struct Dispatch {
 uint64_t serial{}, tick{}, completed{}, pipeline{}, shader{}, indirect{}, x{}, y{}, z{}, count{}, flags{}, push_size{};
 Resource arguments{};
 std::array<unsigned char,PushBytes> push{};
 std::array<Binding,MaxBindings> bindings{};
 uint64_t cpu_ns{};
};
struct Event { uint64_t serial{}, action{}; Resource resource{}; uint64_t flags{},cpu_ns{}; };
template<class T> struct Ring {
 struct Slot { std::atomic_flag busy{}; T value{}; };
 std::array<Slot,Capacity> slots{};
 std::atomic<uint64_t> next{}, dropped{};
 void Publish(T& value) {
  value.serial=next.fetch_add(1)+1; auto& s=slots[(value.serial-1)%Capacity];
  if(s.busy.test_and_set(std::memory_order_acquire)) {++dropped;return;}
  // A delayed publisher may never overwrite a newer generation of this slot.
  if(s.value.serial<value.serial) s.value=value; else ++dropped;
  s.busy.clear(std::memory_order_release);
 }
 bool Read(size_t i,T& out) {
  auto& s=slots[i];if(s.busy.test_and_set(std::memory_order_acquire)) return false;
  out=s.value;s.busy.clear(std::memory_order_release);return true;
 }
};
inline Ring<Dispatch> dispatches;
inline Ring<Event> events;
struct Observation {uint64_t serial{},tick{},cpu_ns{},source{};};
struct CommandRow {uint64_t serial{},cpu_ns{},tick{},completed{},opcode{},flags{},bytes{};Resource src{},dst{};std::array<unsigned char,128> parameters{};};
inline Ring<Observation> observations;
inline Ring<CommandRow> commands;
inline std::array<Resource,RegistrySize> registry{};
inline std::atomic_flag registry_lock{}, dump_lock{};
inline std::atomic<uint64_t> generations{}, registry_misses{}, dump_busy{};
inline std::atomic<uint64_t> current_tick{}, completed_tick{};
inline void Observed(uint64_t tick,uint64_t source) {Observation o{.tick=tick,.cpu_ns=ClockNs(),.source=source};observations.Publish(o);}
// Registry is a bounded probe table. Failure is explicit, never an invented generation.
inline Resource Lookup(uint64_t kind,uint64_t handle,bool create=false,Resource seed={}) {
 Resource out{.kind=kind,.handle=handle};
 if(!handle) return out;
 if(registry_lock.test_and_set(std::memory_order_acquire)) {++registry_misses;return out;}
 const auto start=((handle>>3)^(kind*131))%RegistrySize;
 for(size_t p=0;p<64;++p) {
  auto& r=registry[(start+p)%RegistrySize];
  if((r.handle==handle && r.kind==kind) || !r.handle) {
   if(create) {seed.kind=kind;seed.handle=handle;seed.generation=++generations;r=seed;}
   if(r.handle==handle && r.kind==kind) out=r;
   break;
  }
 }
 if(!out.generation) ++registry_misses;
 registry_lock.clear(std::memory_order_release);return out;
}
inline void EventFor(uint64_t action,Resource r,uint64_t tick=0,uint64_t done=0) {
 r.current=tick ? tick:current_tick.load();r.completed=done ? done:completed_tick.load();
 Event e{.action=action,.resource=r,.flags=uint64_t(!tick)|uint64_t(!r.generation)*2,.cpu_ns=ClockNs()};events.Publish(e);
}
inline void Create(uint64_t kind,uint64_t h,uint64_t size=0,uint64_t address=0,uint64_t parent=0,uint64_t offset=0,uint64_t extent=0) {
 auto pg=parent?Lookup(3,parent).generation:0;
 auto r=Lookup(kind,h,true,Resource{.parent=parent,.offset=offset,.size=size,.address=address,.parent_generation=pg,.extent=extent});EventFor(1,r);
}
inline void Address(uint64_t h,uint64_t address) {
 auto r=Lookup(1,h);r.address=address;
 if(!registry_lock.test_and_set(std::memory_order_acquire)) {
  auto start=((h>>3)^131)%RegistrySize;
  for(size_t p=0;p<64;++p){auto& v=registry[(start+p)%RegistrySize];if(v.handle==h && v.kind==1){v.address=address;break;}}
  registry_lock.clear(std::memory_order_release);
 } else ++registry_misses;
 EventFor(5,r);
}
inline void Life(uint64_t action,uint64_t kind,uint64_t h,uint64_t offset=0,uint64_t size=0,uint64_t tick=0,uint64_t done=0) {
 auto r=Lookup(kind,h);r.offset=offset;if(size)r.size=size;EventFor(action,r,tick,done);
}
inline Resource Use(uint64_t kind,uint64_t h,uint64_t tick,uint64_t& flags) {
 auto r=Lookup(kind,h);if(h && !r.generation)flags|=UnknownResource;
 if(h && !registry_lock.test_and_set(std::memory_order_acquire)) {
  auto start=((h>>3)^(kind*131))%RegistrySize;
  for(size_t p=0;p<64;++p) {auto& v=registry[(start+p)%RegistrySize];if(v.handle==h && v.kind==kind){v.last=tick;r.last=tick;break;}}
  registry_lock.clear(std::memory_order_release);
 } else if(h) flags|=RegistryBusy;
 if(r.parent) {auto parent=Use(3,r.parent,tick,flags);if(parent.generation!=r.parent_generation)flags|=UnknownResource;}
 return r;
}
// Dump only complete slots under the slot lock. Busy slots are counted in footer.
// Binary records preserve every binding by value without formatting allocations.
template<class T> void DumpRing(int fd,Ring<T>& ring,uint64_t kind) {
 uint64_t header[]={kind,sizeof(T),ring.next.load(),ring.dropped.load()};Journal115::Write(fd,(char*)header,sizeof(header));
 T row{};uint64_t busy=0;
 for(size_t i=0;i<Capacity;++i) {
  if(!ring.Read(i,row)){++busy;continue;} if(!row.serial)continue;
  uint64_t tag[]={kind,sizeof(T)};Journal115::Write(fd,(char*)tag,sizeof(tag));Journal115::Write(fd,(char*)&row,sizeof(row));
 }
 uint64_t footer[]={kind|0x80000000,0,busy,ring.dropped.load()};Journal115::Write(fd,(char*)footer,sizeof(footer));
}
inline int fd=-1;
inline void Start(const char* path) {fd=::open(path,O_WRONLY|O_CREAT|O_APPEND,0666);}
inline void Dump(const char* hook) {
 VA1354::lost=true;VA1354::Dump(hook);
 if(dump_lock.test_and_set(std::memory_order_acquire)){++dump_busy;return;}
 char line[384];auto n=std::snprintf(line,sizeof(line),"116 dump hook=%s ms=%llu misses=%llu busy=%llu dispatch_bytes=%zu event_bytes=%zu cpu_ns=%llu command_bytes=%zu observation_bytes=%zu\n",hook,
 (unsigned long long)Journal115::Millis(),(unsigned long long)registry_misses.load(),(unsigned long long)dump_busy.load(),sizeof(Dispatch),sizeof(Event),(unsigned long long)ClockNs(),sizeof(CommandRow),sizeof(Observation));
 Journal115::Write(fd,line,size_t(n));DumpRing(fd,dispatches,1);DumpRing(fd,events,2);
 DumpRing(fd,commands,3);DumpRing(fd,observations,4);
 if(fd>=0 && ::fsync(fd)!=0)++Journal115::io_errors;
 Journal115::Record(Journal115::fatal_fd,hook);
 if(Journal115::fatal_fd>=0 && ::fsync(Journal115::fatal_fd)!=0)++Journal115::io_errors;
 dump_lock.clear(std::memory_order_release);
}
}
