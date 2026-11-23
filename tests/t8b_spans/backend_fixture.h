#pragma once
#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <functional>
#include <span>
#include <stdexcept>
#include <string>
#include <vector>
#include "lift_videocore_abi.h"
using u32=uint32_t;using u64=uint64_t;
struct Record {std::vector<u32> dcb,ccb;};
inline std::vector<Record> records;
inline std::vector<std::string> errors,events;
inline std::function<void()> during_submit;
inline bool fail_drain=false;
struct FakeGpu {
 std::span<const u32> pending_dcb,pending_ccb;
 void SubmitGfx(std::span<const u32> d,std::span<const u32> c){
  events.push_back("submit");pending_dcb=d;pending_ccb=c;if(during_submit)during_submit();
 }
};
struct Context {
 FakeGpu engine;FakeGpu* gpu=&engine;
 void drain(){events.push_back("drain");if(fail_drain)throw std::runtime_error("drain failure");records.push_back({{engine.pending_dcb.begin(),engine.pending_dcb.end()},{engine.pending_ccb.begin(),engine.pending_ccb.end()}});}
};
inline Context fixture;
inline Context& active(){return fixture;}
inline bool range(u64 addr,u64 n){return addr>=0x400000 && addr<=0x800000 && n<=0x800000-addr;}
inline void log_error(const char* op,const char* text){errors.push_back(std::string(op)+": "+text);std::fprintf(stderr,"T8B_ERROR %s: %s\n",op,text);}
template<class F>int invoke(const char* op,F&& f){try{f();return 0;}catch(const std::exception& e){log_error(op,e.what());return -EIO;}}
