#include "core/memory.h"
#include "core/emulator_settings.h"
#include "video_core/amdgpu/liverpool.h"
#include "video_core/renderer_vulkan/vk_instance.h"
#include "video_core/renderer_vulkan/vk_scheduler.h"
#include "video_core/renderer_vulkan/vk_rasterizer.h"
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <windows.h>
static void hostmap(const char* phase) {
 const unsigned long long points[]={0x40d50000,0x7fd50000,0x7fffffff,0x80000000,0x80548000,0x8054ffff,0x90000000};
 for(auto a:points) { MEMORY_BASIC_INFORMATION m{}; SetLastError(0); const auto n=VirtualQuery((void*)a,&m,sizeof(m)); auto e=GetLastError(); std::printf("QUERY phase=%s address=%llx size=%llu error=%lu base=%p allocation=%p region=%llx state=%lx type=%lx protect=%lx allocation_protect=%lx\n",phase,a,(unsigned long long)n,e,m.BaseAddress,m.AllocationBase,(unsigned long long)m.RegionSize,(unsigned long)m.State,(unsigned long)m.Type,(unsigned long)m.Protect,(unsigned long)m.AllocationProtect); }
 unsigned long long pos=0x7ed50000,end=0x81550000;
 while(pos<end) { MEMORY_BASIC_INFORMATION m{}; auto n=VirtualQuery((void*)pos,&m,sizeof(m)); if(!n||!m.RegionSize) {std::printf("WALK_FAIL phase=%s at=%llx error=%lu\n",phase,pos,GetLastError());break;} auto next=(unsigned long long)m.BaseAddress+m.RegionSize; std::printf("WALK phase=%s from=%p to=%llx allocation=%p state=%lx type=%lx protect=%lx\n",phase,m.BaseAddress,next,m.AllocationBase,(unsigned long)m.State,(unsigned long)m.Type,(unsigned long)m.Protect); if(next<=pos)break;pos=next; }
}
static void regions(const char* phase,Core::MemoryManager* memory) {
 auto r=memory->GetAddressSpace().GetUsableRegions();
 for(const auto& v:r) std::printf("USABLE phase=%s from=%llx to=%llx\n",phase,(unsigned long long)v.lower(),(unsigned long long)v.upper());
 const auto valid=memory->IsValidMapping(0x7fd50000,0x800000);
 std::printf("VALID phase=%s combined=%d rt=%d cmask=%d\n",phase,int(valid),int(memory->IsValidMapping(0x7fd50000,0x7f8000)),int(memory->IsValidMapping(0x80548000,0x5000)));
}
int main(){
 std::setvbuf(stdout,nullptr,_IONBF,0); std::puts("DIAGNOSTIC_ONLY sdk=FW_450 no_mapping=1 no_cleanup_assessed=1");
 hostmap("before_memory"); auto* memory=Core::Memory::Instance(); hostmap("after_memory"); regions("after_memory",memory);
 if(EmulatorSettings.IsNullGPU()){std::fputs("FAIL NullGPU enabled\n",stderr);std::_Exit(1);}
 Vulkan::Instance instance(false,false); Vulkan::Scheduler scheduler(instance); auto liverpool=std::make_unique<AmdGpu::Liverpool>(); liverpool->ReserveCopyBufferSpace(); Vulkan::Rasterizer raster(instance,scheduler,liverpool.get());
 hostmap("after_renderer_before_map"); regions("after_renderer_before_map",memory); std::puts("DIAGNOSTIC_CAPTURED no_map_attempted=1"); std::_Exit(0);
}
