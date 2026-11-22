// SPDX-License-Identifier: GPL-2.0-or-later
// First command only: upstream Liverpool + Core::Memory. No Vulkan submission claimed.
#include "guest_memory.h"
#include "common/elf_info.h"
#include "core/memory.h"
#include "video_core/amdgpu/liverpool.h"
#include "video_core/amdgpu/pm4_cmds.h"
#include <array>
#include <cstdio>
#include <stdexcept>
int main() {
 setvbuf(stdout,nullptr,_IONBF,0);
 try {
  Common::ElfInfo::Instance().InitializeForReplay("CUSA19500","ME1 external guest command probe");
  Me1::GuestMemory guest;
  auto a=std::make_shared<std::vector<uint8_t>>(16384,0xa5);
  auto b=std::make_shared<std::vector<uint8_t>>(16384,0x5a);
  guest.Map(0x10000,a);guest.Map(0x14000,b);
  if(reinterpret_cast<uintptr_t>(a->data())==0x10000)throw std::runtime_error("identity mapping");
  auto* memory=Core::Memory::Instance();
  Core::SetGuestMemoryAccess({&guest,Me1::GuestMemory::ReadGuest,
    [](void* c,uint64_t p,const void* d,uint64_t n){return static_cast<Me1::GuestMemory*>(c)->Write(p,d,n);}});
  std::array<uint32_t,2> words{0x12345678,0x90abcdef},observed{};
  if(memory->TryWriteBacking(reinterpret_cast<void*>(0x17ffc),words.data(),8))throw std::runtime_error("invalid write accepted");
  if((*b)[16383]!=0x5a)throw std::runtime_error("partial write");
  bool rejected=false;try{memory->CopySparseMemory(0x17ffc,reinterpret_cast<uint8_t*>(observed.data()),8);}catch(const std::runtime_error&){rejected=true;}
  if(!rejected||observed!=std::array<uint32_t,2>{})throw std::runtime_error("invalid read contract");
  // Header/payload generated from upstream packet definitions, no custom parser.
  std::array<uint32_t,6> dcb{AmdGpu::PM4Type3Header(AmdGpu::PM4ItOpcode::WriteData,4).raw,
     5u<<8,0x13ffc,0,words[0],words[1]};
  printf("UPSTREAM_COMMAND_BEGIN opcode=WRITE_DATA dwords=%zu nonidentity=1 split_backing=1\n",dcb.size());
  {
   AmdGpu::Liverpool liverpool;
   liverpool.SubmitGfx(dcb,{});liverpool.SubmitDone();liverpool.WaitGpuIdle();
   memory->CopySparseMemory(0x13ffc,reinterpret_cast<uint8_t*>(observed.data()),8);
   if(observed!=words||(*a)[0]!=0xa5||(*b)[16383]!=0x5a)throw std::runtime_error("command result or sentinel");

  }
  Core::SetGuestMemoryAccess({});
  puts("UPSTREAM_COMMAND_PASS opcode=WRITE_DATA original_parser=1 queues=GFX guest_bytes=8 readback_equal=1 negative_controls=2 gpu_draws=0 gpu_dispatches=0");
  return 0;
 }catch(const std::exception& e){printf("UPSTREAM_COMMAND_FAIL %s\n",e.what());return 1;}
}
