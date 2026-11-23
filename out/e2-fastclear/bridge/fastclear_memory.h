#pragma once
#include "guest_memory.h"
#include <mutex>
#include <atomic>
#include <array>
#include <memory>
#include <cstdint>
struct FastClearBridge {
 static constexpr uint64_t rt=0x7fd50000, rt_size=0x7f8000, cmask=0x80548000, cmask_size=0x5000, label=0x40d5c258, decoy=0x90000000;
 inline static std::atomic<uint64_t> cpu_fills{0}, obtains{0};
 enum class Operation { None, Fill, Eop };
 inline static FastClearBridge* active=nullptr;
 inline static thread_local Operation operation = Operation::None;
 struct Scope { Operation old; explicit Scope(Operation next):old(operation){ if(old!=Operation::None) throw std::runtime_error("nested guest write scope"); operation=next; } ~Scope(){operation=old;} };
 Me1::GuestMemory memory; std::mutex mutex; uint64_t reads=0,writes=0,rejected=0,protects=0;
 FastClearBridge() {
  memory.Map(rt,std::make_shared<std::vector<uint8_t>>(rt_size));
  memory.Map(cmask,std::make_shared<std::vector<uint8_t>>(cmask_size));
  memory.Map(label,std::make_shared<std::vector<uint8_t>>(4));
  memory.Map(decoy,std::make_shared<std::vector<uint8_t>>(cmask_size));
 }
 static bool inside(uint64_t a,uint64_t n,uint64_t base,uint64_t size) { return n && a>=base && n<=size && a-base<=size-n; }
 void protect(uint64_t a,uint64_t n) { std::lock_guard lock(mutex); if ((a & 4095) || (n & 4095) || !(inside(a,n,rt,rt_size) || inside(a,n,cmask,cmask_size) || inside(a,n,decoy,cmask_size) || (a==0x40d5c000 && n==4096))) throw std::runtime_error("protect outside declared ranges"); ++protects; }
 static bool valid(void* p,uint64_t a,uint64_t n) {auto& c=*static_cast<FastClearBridge*>(p);std::lock_guard lock(c.mutex); try {c.memory.Segments(a,n?n:1); return true;} catch(const std::runtime_error&) {return false;} }
 static bool read(void* p,uint64_t a,void* out,uint64_t n) {auto& c=*static_cast<FastClearBridge*>(p);std::lock_guard lock(c.mutex); if(!c.memory.Read(a,out,n)){++c.rejected;return false;}++c.reads;return true;}
 static bool write(void* p,uint64_t a,const void* in,uint64_t n) {auto& c=*static_cast<FastClearBridge*>(p);std::lock_guard lock(c.mutex); if(!((operation==Operation::Fill && (inside(a,n,cmask,cmask_size)||inside(a,n,decoy,cmask_size))) || (operation==Operation::Eop && a==label && n==4))||!c.memory.Write(a,in,n)){++c.rejected;return false;}++c.writes;return true;}
};
