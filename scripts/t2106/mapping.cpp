// T2102's real mapping contracts, with the established native renderer initialized first.
#include <cassert>
#include <cstdio>
#include <cstdint>
#include "core/memory.h"
#include "common/elf_info.h"
#include "common/logging/log.h"
#include "lift_videocore_abi.h"
#include "input/controller.h"
#include "sdl_window.h"
extern Frontend::WindowSDL* g_window;
int main(){
 Common::PSFAttributes attr{};attr.raw=545259552;Common::ElfInfo::Instance().InitializeForReplay(0x08008011,0x08008000,attr,"CUSA19500","Mass Effect","01.00");Common::Log::Setup("t2106-mapping");
 std::fprintf(stderr,"T2106_MEMORY_BEGIN\n");auto* controls=new Input::GameControllers;auto* window=new Frontend::WindowSDL(1920,1080,controls,"T2106 mapping contracts");g_window=window;auto* m=Core::Memory::Instance();assert(lift_vc_init(window,1920,1080,nullptr,0x100000000ULL)==0);std::fprintf(stderr,"T2106_BACKEND_READY_BEFORE_MAPPING\n");constexpr uint64_t a=0x6800000000,page=0x10000;
 assert(!m->IsMappedRange(a,1));assert(!m->IsMappedRange(0,1));assert(!m->IsMappedRange(UINT64_MAX-8,16));assert(!m->IsMappedRange(a,0));
 auto physical=m->Allocate(0,m->GetTotalDirectSize(),page*3,page,0);assert(physical!=PAddr(-1));
 auto map=[&](uint64_t va,uint64_t pa){void* out=nullptr;auto rc=m->MapMemory(&out,va,page,Core::MemoryProt::CpuReadWrite|Core::MemoryProt::GpuReadWrite,Core::MemoryMapFlags::Fixed|Core::MemoryMapFlags::NoOverwrite,Core::VMAType::Direct,"T2106 mapping",false,pa,page);assert(rc==0&&reinterpret_cast<uint64_t>(out)==va);};
 map(a,physical);map(a+2*page,physical+2*page);assert(m->IsMappedRange(a,page));assert(m->IsMappedRange(a+page-1,1));assert(!m->IsMappedRange(a+page-1,2));assert(!m->IsMappedRange(a,page*3));assert(!m->IsMappedRange(a+page,1));
 map(a+page,physical+page);assert(m->IsMappedRange(a,page*3));assert(m->UnmapMemory(a+page,page)==0);assert(!m->IsMappedRange(a,page*3));assert(!m->IsMappedRange(a+page,1));
 map(a+page,physical+page);assert(m->IsMappedRange(a,page*3));assert(m->UnmapMemory(a,page*3)==0);assert(!m->IsMappedRange(a,1));
 lift_vc_shutdown();std::puts("PASS_REAL_MEMORY_MAPPING_HOLES_BOUNDARIES_OVERFLOW_UNMAP_REMAP");
}
