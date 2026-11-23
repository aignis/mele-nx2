// SPDX-License-Identifier: GPL-3.0-or-later
#include <algorithm>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <filesystem>
#include <vector>
#include <nlohmann/json.hpp>
#include <unistd.h>
#include "lift_videocore_abi.h"
#include "common/logging/log.h"
#include "common/elf_info.h"
#include "core/memory.h"
#include "core/loader/symbols_resolver.h"
#include "core/libraries/kernel/time.h"
#include "core/libraries/videoout/video_out.h"
#include "input/controller.h"
#include "sdl_window.h"
#include "renderer/replay/pm4_alloc_probe.h"
namespace Me1 {
#include "renderer/replay/capture.h"
}
extern Frontend::WindowSDL* g_window;
static void check(bool yes,const char* text){if(!yes)throw std::runtime_error(text);}
static void trace(const char* operation,int rc){std::fprintf(stderr,"T8B_ABI %s result=%d\n",operation,rc);std::fflush(nullptr);check(rc==0,operation);}
int main(int argc,char** argv){
 std::setvbuf(stdout,nullptr,_IONBF,0);std::setvbuf(stderr,nullptr,_IONBF,0);
 try{
  check(argc==3,"usage native-replay manifest.json target-address");std::ifstream file(argv[1]);nlohmann::json m;file>>m;Me1::Capture cap(m.at("capture"));
  Common::PSFAttributes attributes{};attributes.raw=545259552;Common::ElfInfo::Instance().InitializeForReplay(0x08008011,0x08008000,attributes,"CUSA19500","Mass Effect","01.00");
  Common::Log::Setup("t8b-native");Core::Loader::SymbolsResolver symbols;Libraries::Kernel::RegisterTime(&symbols);
  auto* controls=new Input::GameControllers;auto* window=new Frontend::WindowSDL(1920,1080,controls,"T8b real ABI replay");g_window=window;
  auto* memory=Core::Memory::Instance();trace("init",lift_vc_init(window,1920,1080,nullptr,0x100000000ULL));
  struct Region{u64 lo,hi;};std::vector<Region> regions,merged;constexpr u64 minimum=0x400000,page=0x10000;
  for(auto r:cap.ranges)if(r.guest+r.size>minimum)regions.push_back({std::max(minimum,r.guest&~(page-1)),(r.guest+r.size+page-1)&~(page-1)});
  std::sort(regions.begin(),regions.end(),[](auto a,auto b){return a.lo<b.lo;});for(auto r:regions){if(!merged.empty() && r.lo<=merged.back().hi)merged.back().hi=std::max(merged.back().hi,r.hi);else merged.push_back(r);}
  for(auto r:merged){auto n=r.hi-r.lo;auto physical=memory->Allocate(0,memory->GetTotalDirectSize(),n,page,0);check(physical!=PAddr(-1),"physical allocation");void* actual=nullptr;
   auto rc=memory->MapMemory(&actual,r.lo,n,Core::MemoryProt::CpuReadWrite|Core::MemoryProt::GpuReadWrite,Core::MemoryMapFlags::Fixed|Core::MemoryMapFlags::NoOverwrite,Core::VMAType::Direct,"T8b native capture",false,physical,page);check(rc==0 && reinterpret_cast<u64>(actual)==r.lo,"identity guest mapping");}
  for(auto r:cap.ranges)for(u64 a=std::max(minimum,r.guest);a<r.guest+r.size;){auto n=std::min<u64>(8<<20,r.guest+r.size-a);auto data=cap.read(a,n);memcpy(reinterpret_cast<void*>(a),data.data(),n);a+=n;}
  const auto& info=m.at("presentation");LiftVcBufferAttr attr{};attr.pixel_format=info.at("pixel_format");attr.tiling_mode=u32(Libraries::VideoOut::TilingMode::Tile);attr.width=info.at("width");attr.height=info.at("height");attr.pitch=info.at("pitch");uint64_t target=std::stoull(argv[2],nullptr,0);
  trace("register_buffers",lift_vc_register_buffers(0,1,&target,&attr));
  for(auto sub:cap.submits){auto dcb=cap.dwords(sub.dcb,sub.dcb_bytes);auto ccb=sub.ccb_bytes?cap.dwords(sub.ccb,sub.ccb_bytes):std::vector<u32>{};LiftVcSpan d{sub.dcb,dcb.data(),u32(dcb.size())};LiftVcSpan c=ccb.empty()?LiftVcSpan{0,nullptr,0}:LiftVcSpan{sub.ccb,ccb.data(),u32(ccb.size())};trace("submit_gfx",lift_vc_submit_gfx(&d,1,&c,1));
   // First operation after return: poison both caller snapshots and original guest commands.
   std::fill(dcb.begin(),dcb.end(),0xa5a5a5a5);std::fill(ccb.begin(),ccb.end(),0x5a5a5a5a);
   std::memset(reinterpret_cast<void*>(sub.dcb),0xa5,sub.dcb_bytes);if(sub.ccb_bytes)std::memset(reinterpret_cast<void*>(sub.ccb),0x5a,sub.ccb_bytes);
   std::fprintf(stderr,"T8B_POISON after_submit_before_first_present DCB=%u CCB=%u\n",sub.dcb_bytes,sub.ccb_bytes);
  }
  trace("present",lift_vc_present(0,1));
  // Alter real backing through its physical alias, bypassing Linux PageManager faults.
  // Thus no implicit mprotect invalidation can make the positive test pass accidentally.
  nlohmann::json image_info;for(const auto& f:std::filesystem::directory_iterator("."))if(f.path().filename().string().starts_with("present-") && f.path().extension()==".json"){std::ifstream in(f.path());in>>image_info;}
  auto bytes=image_info.at("guest_size").get<size_t>();check(bytes%4==0,"32bit target footprint");std::vector<u32> replacement(bytes/4,0xff404040);
  check(memory->TryWriteBacking(reinterpret_cast<void*>(target),replacement.data(),bytes),"controlled backing write failed");
  auto controlled=cap.submits.front().dcb;lift_vc_invalidate_memory(controlled,4);std::fprintf(stderr,"T8B_INVALIDATE negative unrelated=%llx target_unchanged_expected=1\n",(unsigned long long)controlled);
  trace("present",lift_vc_present(0,2));
  lift_vc_invalidate_memory(target,bytes);std::fprintf(stderr,"T8B_INVALIDATE positive target=%llx bytes=%zu expected_rgb=64,64,64\n",(unsigned long long)target,bytes);
  trace("present",lift_vc_present(0,3));
  lift_vc_shutdown();std::fprintf(stderr,"T8B_ABI shutdown returned\n");Common::Log::Flush();std::fflush(nullptr);::_exit(0);
 }catch(const std::exception& e){std::fprintf(stderr,"T8B_NATIVE_FAIL %s\n",e.what());std::fflush(nullptr);::_exit(1);}
}
