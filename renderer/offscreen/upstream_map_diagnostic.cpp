// SPDX-License-Identifier: GPL-2.0-or-later
// Historical mapping diagnostic only; all submits disabled. Windows first-fault observer.
#include <algorithm>
#include <windows.h>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <iostream>
#include <limits>
#include <memory>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>
#include "common/elf_info.h"
#include "core/emulator_settings.h"
#include "core/memory.h"
#include "video_core/amdgpu/liverpool.h"
#include "video_core/renderer_vulkan/vk_instance.h"
#include "video_core/renderer_vulkan/vk_rasterizer.h"
#include "video_core/renderer_vulkan/vk_runtime.h"
#include "video_core/renderer_vulkan/vk_scheduler.h"
#include "../replay/pm4_alloc_probe.h"
namespace Me1 {
#include "../replay/capture.h"
// PC adapter explicitly requires upstream identity mappings; not portable guest memory.
void LoadCapture(Core::MemoryManager& memory,const Capture& cap) {
    constexpr uint64_t page=16384;
    for(const auto& range:cap.ranges) {
        if(!range.size)continue;
        if(range.guest%page||range.size>UINT64_MAX-(page-1))throw std::runtime_error("capture mapping alignment/overflow");
        const uint64_t size=(range.size+page-1)&~(page-1);void* mapped=nullptr;
        const char* override_address = getenv("ME1_DIAG_MAP_ADDRESS");
        const uint64_t address = override_address ? strtoull(override_address,nullptr,0) : range.guest;
        const uint64_t map_size = override_address ? 16384 : size;
        printf("BEFORE_MAP guest=0x%llx bytes=%llu\n",address,map_size);
        const auto rc=memory.MapMemory(&mapped,address,map_size,
            Core::MemoryProt::CpuReadWrite|Core::MemoryProt::GpuReadWrite,
            Core::MemoryMapFlags::Fixed,Core::VMAType::Flexible,"ME1 offscreen capture",false);
        if(override_address) {printf("MAP_PROBE rc=%d host=%p\n",rc,mapped);fflush(stdout);TerminateProcess(GetCurrentProcess(),rc ? 239 : 0);}
        printf("UPSTREAM_MAP guest=0x%llx bytes=%llu rc=%d host=%p\n",range.guest,size,rc,mapped);
        if(rc||reinterpret_cast<uint64_t>(mapped)!=range.guest)throw std::runtime_error("upstream address space cannot preserve capture address");
        constexpr uint64_t chunk=1ull<<20;
        for(uint64_t off=0;off<range.size;off+=chunk) {
            const auto bytes=cap.read(range.guest+off,std::min(chunk,range.size-off));
            memcpy(static_cast<uint8_t*>(mapped)+off,bytes.data(),bytes.size());
        }
    }
}
}
extern "C" uint64_t me1_upstream_draws,me1_upstream_dispatches;
static LONG WINAPI FirstFault(EXCEPTION_POINTERS* e) {
 if(e->ExceptionRecord->ExceptionCode==EXCEPTION_ACCESS_VIOLATION) {
   fprintf(stderr,"FIRST_FAULT rip=%p access=%llu address=%p rcx=%llx rdx=%llx r8=%llx r9=%llx\n",
    e->ExceptionRecord->ExceptionAddress,e->ExceptionRecord->ExceptionInformation[0],
    (void*)e->ExceptionRecord->ExceptionInformation[1],e->ContextRecord->Rcx,e->ContextRecord->Rdx,e->ContextRecord->R8,e->ContextRecord->R9);
   fprintf(stderr,"FIRST_FAULT_RVA=%llx\n",(unsigned long long)((uintptr_t)e->ExceptionRecord->ExceptionAddress-(uintptr_t)GetModuleHandle(nullptr)));
   fflush(stderr);
   TerminateProcess(GetCurrentProcess(),0xEE);
 }
 return EXCEPTION_CONTINUE_SEARCH;
}
int main(int argc,char** argv) {
    AddVectoredExceptionHandler(1,FirstFault);
    setvbuf(stdout,nullptr,_IONBF,0);
    try {
        if(argc!=3)throw std::runtime_error("usage: upstream-submit capture.me1cap submit_index");
        Me1::Capture cap(argv[1]);const size_t index=std::stoull(argv[2]);
        if(index>=cap.submits.size())throw std::runtime_error("submit index outside capture");
        Common::ElfInfo::Instance().InitializeForReplay("CUSA19500","ME1 upstream offscreen");
        EmulatorSettings.SetExtraFmemInMBytes(4096);auto* memory=Core::Memory::Instance();
        Vulkan::Instance instance(false,false);Vulkan::Scheduler scheduler(instance);Vulkan::Runtime runtime(instance,scheduler);
        AmdGpu::Liverpool liverpool;Vulkan::Rasterizer rasterizer(instance,scheduler,runtime,&liverpool);
        printf("UPSTREAM_BACKEND_LINKED Liverpool,Rasterizer,Scheduler,Runtime,BufferCache,TextureCache,PipelineCache\n");
        Me1::LoadCapture(*memory,cap);const auto& sub=cap.submits[index];
        if(!sub.dcb_bytes||(sub.dcb_bytes&3)||(sub.ccb_bytes&3))throw std::runtime_error("invalid submit size");
        const auto dcb=cap.dwords(sub.dcb,sub.dcb_bytes);
        const auto ccb=sub.ccb_bytes?cap.dwords(sub.ccb,sub.ccb_bytes):std::vector<uint32_t>{};
        printf("UPSTREAM_SUBMIT_BEGIN index=%zu dcb=0x%llx dwords=%zu ccb_dwords=%zu original_commands=1\n",index,sub.dcb,dcb.size(),ccb.size());
        throw std::runtime_error("diagnostic only; submits disabled");
        liverpool.SubmitGfx(dcb,ccb);liverpool.SubmitDone();liverpool.WaitGpuIdle();rasterizer.Finish();
        printf("UPSTREAM_SUBMIT_PASS index=%zu draws=%llu dispatches=%llu substitutions=0\n",index,me1_upstream_draws,me1_upstream_dispatches);return 0;
    }catch(const std::exception& e){printf("UPSTREAM_SUBMIT_FAIL %s\n",e.what());return 1;}
}
