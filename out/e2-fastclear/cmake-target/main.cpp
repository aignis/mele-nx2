#include "core/memory.h"
#include "core/emulator_settings.h"
#include "video_core/amdgpu/liverpool.h"
#include "video_core/renderer_vulkan/vk_instance.h"
#include "video_core/renderer_vulkan/vk_scheduler.h"
#include "video_core/renderer_vulkan/vk_rasterizer.h"
#include <array>
#include <cstdio>
#include <cstring>
#include <exception>
#include <stdexcept>
#include <memory>
#include <windows.h>
#include <cstdlib>
struct FixtureRange { const char* name; VAddr base; u64 size; PAddr phys; };
static void check(bool condition, const char* msg) { if (!condition) { std::fprintf(stderr,"FAIL: %s\n",msg); std::_Exit(1); } }
int main() {
 try {
  std::setvbuf(stdout,nullptr,_IONBF,0);
  std::puts("ENV sdk=FW_450 source=declared_shim address_spaces=1");
  auto* memory=Core::Memory::Instance();
  check(!EmulatorSettings.IsNullGPU(), "NullGPU enabled");
  Vulkan::Instance instance(false,false);
  Vulkan::Scheduler scheduler(instance);
  auto liverpool=std::make_unique<AmdGpu::Liverpool>();
  liverpool->ReserveCopyBufferSpace();
  {
   Vulkan::Rasterizer raster(instance,scheduler,liverpool.get());
   std::array<FixtureRange,4> ranges{{{"rt",0x7fd50000,0x7f8000,0},{"cmask",0x80548000,0x5000,0},{"eop",0x40d50000,0x10000,0},{"decoy",0x90000000,0x10000,0}}};
   for (auto& r:ranges) {
    MEMORY_BASIC_INFORMATION mbi{}; auto got=VirtualQuery(reinterpret_cast<void*>(r.base),&mbi,sizeof(mbi));
    std::printf("BEFORE name=%s valid=%d base=%p region=%p size=%llx state=%lx type=%lx query=%llu\n",r.name,int(memory->IsValidMapping(r.base,r.size)),reinterpret_cast<void*>(r.base),mbi.BaseAddress,(unsigned long long)mbi.RegionSize,(unsigned long)mbi.State,(unsigned long)mbi.Type,(unsigned long long)got);
    r.phys=memory->Allocate(0,memory->GetTotalDirectSize(),r.size,0x4000,0);
    check(r.phys != PAddr(-1),"Allocate failed");
    void* out=nullptr;
    const auto rc=memory->MapMemory(&out,r.base,r.size,Core::MemoryProt::CpuReadWrite | Core::MemoryProt::GpuReadWrite,Core::MemoryMapFlags::Fixed | Core::MemoryMapFlags::NoOverwrite,Core::VMAType::Direct,r.name,false,r.phys,0x4000);
    std::printf("MAP name=%s guest=%llx size=%llx phys=%llx status=%d out=%p alignment=4000\n",r.name,(unsigned long long)r.base,(unsigned long long)r.size,(unsigned long long)r.phys,int(rc),out);
    check(rc==0 && reinterpret_cast<VAddr>(out)==r.base && memory->IsValidMapping(r.base,r.size),"MapMemory failed or address mismatch");
    auto* guest=reinterpret_cast<u8*>(r.base); auto* backing=memory->GetAddressSpace().BackingBase()+r.phys;
    std::memset(guest,0,r.size); guest[0]=0x31; check(backing[0]==0x31,"guest to backing mismatch"); backing[1]=0x72; check(guest[1]==0x72,"backing to guest mismatch");
    u8 copy[2]{}; memory->CopySparseMemory(r.base,copy,2); check(copy[0]==0x31 && copy[1]==0x72,"CopySparseMemory mismatch");
    const u8 byte=0x57; check(memory->TryWriteBacking(guest+2,&byte,1) && guest[2]==byte,"TryWriteBacking mismatch");
    std::memset(guest,0,r.size);
    std::printf("ALIAS_PASS name=%s\n",r.name);
   }
   auto& cmask=ranges[1]; auto* guest=reinterpret_cast<u8*>(cmask.base); auto& address=memory->GetAddressSpace();
   address.Protect(cmask.base,0x1000,Core::MemoryPermission::Read);
   const u8 value=0x4a; check(memory->TryWriteBacking(guest,&value,1),"protected TryWriteBacking failed"); check(guest[0]==value,"protected backing mismatch");
   address.Protect(cmask.base,0x1000,Core::MemoryPermission::ReadWrite); guest[0]=0;
   std::puts("PROTECTED_BACKING_PASS");
   std::puts("MEMORY_MAPPING_PASS padding_eop=0x10000 label_offset=0xc258 decoy=0x10000 cmask=0x5000");
   liverpool->BindRasterizer(nullptr); memory->SetRasterizer(nullptr);
  }
  scheduler.Finish();
  std::fputs("FAIL: visual bank P0/N1/P1 is not implemented\n",stderr); return 1;
 } catch (const std::exception& e) { std::fprintf(stderr,"FAIL: %s\n",e.what()); return 1; }
}
