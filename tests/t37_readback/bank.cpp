// SPDX-License-Identifier: GPL-3.0-or-later
#include "env_prefix.h"
#include "t8_guest_write_lease.h"
#include <sys/mman.h>
#include <sys/syscall.h>
#include <fstream>
#include <numeric>
extern "C" void t37_execute_guest_store(void*,uint64_t,const void*);
namespace {
struct State {
 std::string mode;
 VAddr begin{},store{};
 std::atomic<bool> entered{},attempted{},finished{};
 uint64_t late_token{};
 std::atomic<unsigned> calls{},copied{};
};
State state;
template<class Predicate>void await(Predicate predicate,const char* message){
 const auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(5);
 while(!predicate()){check(std::chrono::steady_clock::now()<deadline,message);std::this_thread::yield();}
}
}
extern "C" void t37_before_try_write(uint64_t address,const void* source,uint64_t size){
 if(address!=state.begin)return;
 ++state.calls;
 check(size>=0x64,"real copy does not cover the guest store");
 check(static_cast<const u8*>(source)[0]==0x22,"source is not the Vulkan-produced pattern");
 std::fprintf(stderr,"T37_TRY_WRITE entered address=%llx size=%llu source0=%x tid=%ld\n",(unsigned long long)address,(unsigned long long)size,unsigned(static_cast<const u8*>(source)[0]),syscall(SYS_gettid));
 state.entered.store(true,std::memory_order_release);
 await([]{return state.attempted.load(std::memory_order_acquire);},"writer did not attempt");
 if(state.mode=="fixed"){
  await([]{return T8::GuestWriteLeases().Waiting()!=0;},"guest writer did not block on the shared lease");
  check(!state.finished.load(std::memory_order_acquire),"guest escaped readback lease");
  // Nonoverlapping memory is not serialized by this interval lease.
  auto other=lift_vc_memory_write_acquire(state.begin+0x20000,16);check(other,"disjoint lease blocked");lift_vc_memory_write_release(other);
  std::fprintf(stderr,"T37_LEASE writer_blocked=1 disjoint_progress=1\n");
 }else{
  await([]{return state.finished.load(std::memory_order_acquire);},"unprotected writer did not finish");
  if(state.mode=="late")state.late_token=lift_vc_memory_write_acquire(state.begin,size);
  std::fprintf(stderr,"T37_CONTROL guest_store_completed_before_actual_memcpy=1 late_lease=%u\n",unsigned(state.mode=="late"));
 }
}
extern "C" void t37_after_try_write(uint64_t address){
 if(address!=state.begin)return;
 check(*reinterpret_cast<const u8*>(address)==0x22,"real memcpy did not copy the GPU bytes");
 ++state.copied;
 if(state.late_token){lift_vc_memory_write_release(state.late_token);state.late_token=0;}
 std::fprintf(stderr,"T37_TRY_WRITE copied=1\n");
}
int main(int argc,char** argv){
 std::setvbuf(stdout,nullptr,_IONBF,0);std::setvbuf(stderr,nullptr,_IONBF,0);
 try{
  check(argc==3,"usage bank fixed|raw|late sync|async");state.mode=argv[1];const bool async=std::string(argv[2])=="async";
  check(__builtin_cpu_supports("avx"),"AVX required for the actual guest instruction");
  auto* e=new Env;
  const std::array<u8,7> instruction{0xc5,0xf8,0x11,0x44,0x2f,0x14,0xc3};
  void* code=mmap(reinterpret_cast<void*>(0x110000),4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED_NOREPLACE,-1,0);
  check(code==reinterpret_cast<void*>(0x110000),"could not map the exact guest instruction PC");
  std::memcpy(static_cast<u8*>(code)+0x912,instruction.data(),instruction.size());
  check(mprotect(code,4096,PROT_READ|PROT_EXEC)==0,"RX guest instruction page");
  {std::ofstream out("guest-instruction.bin",std::ios::binary);out.write(reinterpret_cast<const char*>(instruction.data()),instruction.size());}
  state.begin=e->arena_base+0x00400000;state.store=state.begin+0x54;
  constexpr u32 bytes=4096;std::memset(reinterpret_cast<void*>(state.begin),0x11,bytes);
  e->on_gpu([&]{auto& bc=e->rasterizer->GetBufferCache();auto [buffer,offset]=bc.ObtainBuffer(state.begin,bytes,true);buffer->Fill(offset,bytes,0x22222222);check(bc.IsRegionGpuModified(state.begin,bytes),"buffer not GPU modified");});
  std::array<u8,16> guest{};for(unsigned i=0;i<16;i++)guest[i]=0xa0+i;
  std::jthread writer([&]{
   await([]{return state.entered.load(std::memory_order_acquire);},"TryWriteBacking was never reached");
   std::fprintf(stderr,"T37_GUEST attempt pc=110912 destination=%llx bytes=16 tid=%ld\n",(unsigned long long)state.store,syscall(SYS_gettid));
   state.attempted.store(true,std::memory_order_release);
   const bool participates=state.mode=="fixed" || state.mode=="late";
   uint64_t token=participates?lift_vc_memory_write_acquire(state.store,16):0;
   if(participates)check(token,"guest lease failure");
   t37_execute_guest_store(reinterpret_cast<void*>(state.begin),0x40,guest.data());
   if(token)lift_vc_memory_write_release(token);
   state.finished.store(true,std::memory_order_release);
   std::fprintf(stderr,"T37_GUEST executed pc=110912 leased=%u\n",unsigned(participates));
  });
  if(async)e->on_gpu([&]{e->rasterizer->GetBufferCache().T37Download(state.begin,bytes);});
  else e->rasterizer->GetBufferCache().ReadMemory(state.begin,bytes);
  writer.join();e->drain();
  check(state.calls==1 && state.copied==1,"copy did not pass through real TryWriteBacking exactly once");
  std::vector<u8> actual(bytes);std::memcpy(actual.data(),reinterpret_cast<const void*>(state.begin),bytes);
  std::vector<u8> expected(bytes,0x22);std::copy(guest.begin(),guest.end(),expected.begin()+0x54);
  {std::ofstream out("final.bin",std::ios::binary);out.write(reinterpret_cast<const char*>(actual.data()),actual.size());}
  {std::ofstream out("expected.bin",std::ios::binary);out.write(reinterpret_cast<const char*>(expected.data()),expected.size());}
  const bool correct=actual==expected;
  check(std::all_of(actual.begin(),actual.begin()+0x54,[](u8 x){return x==0x22;}) && std::all_of(actual.begin()+0x64,actual.end(),[](u8 x){return x==0x22;}),"nonoverlapping bytes differ from GPU data");
  std::fprintf(stderr,"T37_RESULT mode=%s path=%s final_guest_preserved=%u mismatching_bytes=%zu\n",state.mode.c_str(),async?"async-entry-synchronous-retirement":"sync",unsigned(correct),size_t(std::inner_product(actual.begin(),actual.end(),expected.begin(),0u,std::plus<>(),std::not_equal_to<>())));
  if(state.mode=="fixed")check(correct,"shared lease did not preserve the later guest store");else check(!correct,"negative control did not expose overwritten guest bytes");
  Common::Log::Flush();std::fflush(nullptr);::_exit(correct?0:42);
 }catch(const std::exception& error){std::fprintf(stderr,"T37_FAIL %s\n",error.what());std::fflush(nullptr);::_exit(1);}
}
