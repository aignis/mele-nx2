// SPDX-License-Identifier: GPL-2.0-or-later
// CPU PM4 command ordering only. No Rasterizer or GPU operations in this probe.
#include "guest_memory.h"
#include "common/elf_info.h"
#include "core/memory.h"
#include "video_core/amdgpu/liverpool.h"
#include "video_core/amdgpu/pm4_cmds.h"
#include <array>
#include <chrono>
#include <condition_variable>
#include <cstdio>
#include <cstdlib>
#include <mutex>
#include <string>
#include <vector>
namespace {
constexpr uint64_t Label=0x20040, Inner=0x24040, Outer=0x24050, Ib=0x23ff0;
constexpr uint32_t Ref=0x14, Sentinel=0x5a5a5a5a;
struct Context {
 Me1::GuestMemory memory;
 std::mutex mutex;
 std::condition_variable cv;
 unsigned polls=0,writes=0;
 bool released=false;
 std::vector<uint64_t> write_order;
 void reject(const char* operation,uint64_t address,uint64_t bytes) {
  std::array<uint32_t,2> value{};
  uint32_t tail{},outer{};
  bool unchanged=memory.Read(Inner,value.data(),8)&&value[0]==Sentinel&&value[1]==Sentinel
      &&memory.Read(0x27ffc,&tail,4)&&tail==Sentinel&&memory.Read(Outer,&outer,4)&&outer==Sentinel;
  std::printf("ACCESS_REJECTED operation=%s guest=0x%llx bytes=%llu writes=%u destinations_unchanged=%u\n",
      operation,(unsigned long long)address,(unsigned long long)bytes,writes,unsigned(unchanged));
  std::fflush(stdout);
  // Explicit standalone fault policy; this is not recovery inside the game runtime.
  std::_Exit(unchanged && writes==0 ? 41 : 42);
 }
 static bool read(void* opaque,uint64_t address,void* out,uint64_t bytes) {
  auto& c=*static_cast<Context*>(opaque);std::lock_guard lock(c.mutex);
  if(!c.memory.Read(address,out,bytes))c.reject("read",address,bytes);
  if(address==Label&&bytes==4){++c.polls;c.cv.notify_all();}
  return true;
 }
 static bool write(void* opaque,uint64_t address,const void* data,uint64_t bytes) {
  auto& c=*static_cast<Context*>(opaque);std::lock_guard lock(c.mutex);
  if(!c.memory.Write(address,data,bytes))c.reject("write",address,bytes);
  uint32_t label{};c.memory.Read(Label,&label,4);
  if(!c.released||(label&0xff)!=Ref)throw std::runtime_error("write before WAIT satisfied");
  ++c.writes;c.write_order.push_back(address);return true;
 }
 bool untouched() {
  uint32_t inner{},outer{};
  return memory.Read(Inner,&inner,4)&&memory.Read(Outer,&outer,4)&&inner==Sentinel&&outer==Sentinel&&writes==0;
 }
};
std::vector<uint32_t> write(uint64_t address,uint32_t a,uint32_t b) {
 return {AmdGpu::PM4Type3Header(AmdGpu::PM4ItOpcode::WriteData,4).raw,5u<<8,
   uint32_t(address),uint32_t(address>>32),a,b};
}
}
int main(int argc,char** argv) {
 setvbuf(stdout,nullptr,_IONBF,0);
 try {
  const std::string mode=argc>1?argv[1]:"normal";
  const bool negative=mode.starts_with("invalid-");
  Common::ElfInfo::Instance().InitializeForReplay("CUSA19500","ME1 PM4 wait/indirect probe");
  Context c;
  auto a=std::make_shared<std::vector<uint8_t>>(16384,0xa5);
  auto b=std::make_shared<std::vector<uint8_t>>(16384,0x5a);
  c.memory.Map(0x20000,a);c.memory.Map(0x24000,b);
  if(reinterpret_cast<uintptr_t>(a->data())==0x20000)throw std::runtime_error("identity guest");
  uint32_t label=mode=="invalid-write"?Ref:0;c.memory.Write(Label,&label,4);
  AmdGpu::PM4CmdWaitRegMem wait{AmdGpu::PM4Type3Header(AmdGpu::PM4ItOpcode::WaitRegMem,5)};
  wait.function.Assign(AmdGpu::PM4CmdWaitRegMem::Function::Equal);
  wait.mem_space.Assign(AmdGpu::PM4CmdWaitRegMem::MemSpace::Memory);
  const uint64_t poll=mode=="invalid-wait"?0x28000:Label;
  wait.poll_addr_lo_raw=uint32_t(poll);wait.poll_addr_hi=uint32_t(poll>>32);
  wait.ref=Ref;wait.mask=0xff;wait.poll_interval=10;
  std::vector<uint32_t> indirect(sizeof(wait)/4);memcpy(indirect.data(),&wait,sizeof(wait));
  auto inner=write(mode=="invalid-write"?0x27ffc:Inner,0x11223344,0x55667788);
  indirect.insert(indirect.end(),inner.begin(),inner.end());
  if(!c.memory.Write(Ib,indirect.data(),indirect.size()*4))throw std::runtime_error("IB setup");
  AmdGpu::PM4CmdIndirectBuffer ib{AmdGpu::PM4Type3Header(AmdGpu::PM4ItOpcode::IndirectBuffer,2)};
  ib.ibase_lo=mode=="invalid-ib"?0x27ffc:uint32_t(Ib);ib.ibase_hi.Assign(0);
  ib.ib_size.Assign(uint32_t(indirect.size()));ib.chain.Assign(mode=="chain");
  std::vector<uint32_t> dcb(sizeof(ib)/4);memcpy(dcb.data(),&ib,sizeof(ib));
  auto outer=write(Outer,0x99aabbcc,0xddeeff00);dcb.insert(dcb.end(),outer.begin(),outer.end());
  auto* memory=Core::Memory::Instance();(void)memory;
  Core::SetGuestMemoryAccess({&c,Context::read,Context::write});
  std::printf("SEQUENCE_BEGIN mode=%s ib_guest=0x%llx nonidentity=1 rasterizer=0\n",mode.c_str(),(unsigned long long)Ib);
  {
   AmdGpu::Liverpool liverpool;
   if(mode=="invalid-write")c.released=true;
   liverpool.SubmitGfx(dcb,{});liverpool.SubmitDone();
   if(!negative) {
    std::unique_lock lock(c.mutex);
    const auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(10);
    if(!c.cv.wait_until(lock,deadline,[&]{return c.polls>=8;}))throw std::runtime_error("WAIT never polled");
    if(!c.untouched())throw std::runtime_error("write before initial WAIT");
    label=0x13;c.memory.Write(Label,&label,4);const unsigned target=c.polls+8;
    if(!c.cv.wait_until(lock,deadline,[&]{return c.polls>=target;}))throw std::runtime_error("WAIT mismatch not polled");
    if(!c.untouched())throw std::runtime_error("write after unsatisfied label");
    c.released=true;label=0x114;c.memory.Write(Label,&label,4);
    std::printf("WAIT_RELEASE mode=%s polls=%u prior_writes=%u value=0x%x mask=0xff ref=0x14\n",mode.c_str(),c.polls,c.writes,label);
   }
   liverpool.WaitGpuIdle();
  }
  Core::SetGuestMemoryAccess({});
  if(negative)throw std::runtime_error("invalid command completed without failure");
  std::array<uint32_t,2> got_inner{},got_outer{};
  c.memory.Read(Inner,got_inner.data(),8);c.memory.Read(Outer,got_outer.data(),8);
  if(got_inner!=std::array<uint32_t,2>{0x11223344,0x55667788})throw std::runtime_error("inner result");
  if(mode=="chain") {
   if(got_outer!=std::array<uint32_t,2>{Sentinel,Sentinel}||c.write_order!=std::vector<uint64_t>{Inner})throw std::runtime_error("chain returned to caller");
  }else {
   if(got_outer!=std::array<uint32_t,2>{0x99aabbcc,0xddeeff00}||c.write_order!=std::vector<uint64_t>{Inner,Outer})throw std::runtime_error("IB return order");
  }
  if((*a)[0]!=0xa5||(*b)[16383]!=0x5a)throw std::runtime_error("sentinel");
  std::printf("SEQUENCE_PASS mode=%s writes=%u blocked_initial=1 blocked_mismatch=1 order=1 gpu_draws=0 gpu_dispatches=0\n",mode.c_str(),c.writes);
  return 0;
 }catch(const std::exception& e){std::printf("SEQUENCE_FAIL %s\n",e.what());return 1;}
}
