// SPDX-License-Identifier: GPL-3.0-or-later
// Full capture adapter. No packet rewriting or renderer implementation changes.
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdio>
#include <dlfcn.h>
#include <signal.h>
#include <ucontext.h>
#include <unistd.h>
#include <cstring>
#include <filesystem>
#include <future>
#include <chrono>
#include <set>
#include <thread>
#include <fstream>
#include <limits>
#include <memory>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>
#include <nlohmann/json.hpp>
#include "common/elf_info.h"
#include "common/logging/log.h"
#include "common/path_util.h"
#include "imgui/renderer/texture_manager.h"
#include "imgui/imgui_texture.h"
#include "core/emulator_settings.h"
#include "core/memory.h"
#include "core/libraries/kernel/time.h"
#include "core/loader/symbols_resolver.h"
#include "input/controller.h"
#include "sdl_window.h"
#include "video_core/amdgpu/liverpool.h"
#include "video_core/renderdoc.h"
#include "video_core/renderer_vulkan/vk_presenter.h"
#include "video_core/renderer_vulkan/vk_rasterizer.h"
#include "../replay/pm4_alloc_probe.h"
namespace Me1 {
#include "../replay/capture.h"
}
namespace Core { s32 ReadCompiledSdkVersion(const std::string&); }
extern Frontend::WindowSDL* g_window;
static void require(bool ok, const char* why) { if (!ok) throw std::runtime_error(why); }
// Exit-only observer: write raw addresses without allocation, then let the
// original fault recur with the default disposition (SA_RESETHAND). Never mask it.
static void exit_fault(int, siginfo_t* info, void* raw) {
    const auto* context=static_cast<ucontext_t*>(raw);
    const uintptr_t values[]{uintptr_t(context->uc_mcontext.gregs[REG_RIP]),uintptr_t(info->si_addr)};
    char message[100]{};size_t used=0;
    const char* labels[]{"ADAPTER_EXIT_SIGSEGV rip=0x"," address=0x"};
    for(size_t n=0;n<2;++n) {
        for(const char* c=labels[n];*c;++c) message[used++]=*c;
        for(int shift=60;shift>=0;shift-=4) message[used++]="0123456789abcdef"[(values[n]>>shift)&15];
    }
    message[used++]='\n';
    (void)::write(STDERR_FILENO,message,used);
}

static void maps(const char* phase, bool empty) {
    std::ifstream in("/proc/self/maps"); require(bool(in), "cannot inspect process maps");
    for (std::string line; std::getline(in,line);) {
        unsigned long long lo{},hi{};
        require(std::sscanf(line.c_str(),"%llx-%llx",&lo,&hi)==2,"invalid process map");
        if(lo<0x550000000000ULL && hi>0x400000ULL) {
            std::printf("MAPS %s %s\n",phase,line.c_str());
            require(!empty,"guest reservation would overwrite existing mappings");
        }
    }
}
template<class T> static void metadata(T& info, u32 sdk, const nlohmann::json& fields) {
    Common::PSFAttributes attrs{}; attrs.raw=fields.value("ATTRIBUTE",u32{});
    const u32 firmware=fields.at("SYSTEM_VER").get<u32>();
    const std::string serial=fields.at("TITLE_ID").get<std::string>();
    const std::string title=fields.at("TITLE").get<std::string>();
    const std::string version=fields.at("APP_VER").get<std::string>();
    if constexpr(requires { info.InitializeForReplay(sdk,firmware,attrs,serial,title,version); }) {
        info.InitializeForReplay(sdk,firmware,attrs,serial,title,version);
    } else {
        throw std::runtime_error("REPLAY_METADATA_API_UNAVAILABLE: pristine ElfInfo has no standalone initialization API; proposed integration change is not applied");
    }
}
int main(int argc,char** argv) {
    std::setvbuf(stdout,nullptr,_IONBF,0);
    try {
        require(argc==3,"usage: t5_fullcap capture-manifest.json original-eboot.bin");
        Dl_info module{};
        require(dladdr(reinterpret_cast<void*>(&maps),&module)!=0,"cannot inspect replay module base");
        std::printf("REPLAY_MODULE base=%p file=%s\n",module.dli_fbase,module.dli_fname);
        std::ifstream manifest(argv[1]); require(bool(manifest),"missing manifest");
        nlohmann::json m; manifest>>m;
        Me1::Capture cap(m.at("capture").get<std::string>());
        std::printf("CAPTURE submits=%zu ranges=%zu bytes=%zu packets_unchanged=1\n",cap.submits.size(),cap.ranges.size(),cap.file_size);
        Common::Log::Setup("t5-fullcap");
        const u32 sdk=Core::ReadCompiledSdkVersion(argv[2]);
        std::printf("ELF_METADATA sdk=%08x source=%s\n",sdk,argv[2]);
        require(sdk!=0,"original ELF compiled SDK unavailable");
        metadata(Common::ElfInfo::Instance(),sdk,m.at("sfo").at("fields"));
        Core::Loader::SymbolsResolver time_symbols;
        Libraries::Kernel::RegisterTime(&time_symbols);
        std::printf("UPSTREAM_TIME_READY frequency=%llu\n",
            (unsigned long long)Libraries::Kernel::sceKernelGetTscFrequency());
        Input::GameControllers controllers;
        Frontend::WindowSDL window(1920,1080,&controllers,"ME1 T5 full capture");
        g_window=&window;
        maps("before_memory",true);
        auto* memory=Core::Memory::Instance();
        auto liverpool=std::make_unique<AmdGpu::Liverpool>();
        liverpool->ReserveCopyBufferSpace();
        Vulkan::Presenter presenter(window,liverpool.get());
        maps("after_renderer",false);
        struct Region {u64 lo,hi;}; std::vector<Region> regions;
        constexpr u64 page=0x10000,minimum=0x400000;
        for(const auto& r:cap.ranges) {
            require(r.size<=UINT64_MAX-r.guest-page,"range overflow");
            if(r.guest<minimum) {
                const auto prefix=cap.read(r.guest,std::min(r.size,minimum-r.guest));
                // Upstream's address-space contract starts at 4 MiB. Preserve the
                // complete capture on disk; never invent mappings below that minimum.
                // This is an explicit replay limitation, not proof of GPU non-use.
                const auto nonzero=std::count_if(prefix.begin(),prefix.end(),[](u8 v){return v!=0;});
                std::printf("UNMAPPED_CAPTURE_PREFIX guest=%llx bytes=%zu nonzero=%zu managed_min=%llx original_file_preserved=1 gpu_nonuse_unproven=1\n",
                    (unsigned long long)r.guest,prefix.size(),size_t(nonzero),(unsigned long long)minimum);
            }
            if(r.guest+r.size>minimum) regions.push_back({std::max(minimum,r.guest&~(page-1)),(r.guest+r.size+page-1)&~(page-1)});
        }
        std::sort(regions.begin(),regions.end(),[](auto a,auto b){return a.lo<b.lo;});
        std::vector<Region> merged;
        for(auto r:regions) {if(!merged.empty() && r.lo<=merged.back().hi) merged.back().hi=std::max(merged.back().hi,r.hi);else merged.push_back(r);}
        for(auto r:merged) {
            const auto size=r.hi-r.lo;
            const auto physical=memory->Allocate(0,memory->GetTotalDirectSize(),size,page,0);
            require(physical!=PAddr(-1),"direct backing allocation failed");
            void* actual=nullptr;
            auto rc=memory->MapMemory(&actual,r.lo,size,Core::MemoryProt::CpuReadWrite|Core::MemoryProt::GpuReadWrite,
                Core::MemoryMapFlags::Fixed|Core::MemoryMapFlags::NoOverwrite,Core::VMAType::Direct,"T5 captured guest",false,physical,page);
            std::printf("GUEST_MAP base=%llx size=%llx physical=%llx rc=%d host=%p\n",(unsigned long long)r.lo,(unsigned long long)size,(unsigned long long)physical,int(rc),actual);
            require(rc==0 && reinterpret_cast<u64>(actual)==r.lo,"guest map not exact");
        }
        for(const auto& r:cap.ranges) {
            const u64 begin=std::max(minimum,r.guest),end=r.guest+r.size;
            for(u64 a=begin;a<end;) {const auto count=std::min<u64>(8<<20,end-a);auto b=cap.read(a,count);std::memcpy(reinterpret_cast<void*>(a),b.data(),count);a+=count;}
        }
        maps("capture_loaded",false);
        Libraries::VideoOut::BufferAttributeGroup group{};group.is_occupied=true;
        group.attrib.pixel_format=Libraries::VideoOut::PixelFormat(m.at("presentation").at("pixel_format").get<u32>());
        group.attrib.tiling_mode=Libraries::VideoOut::TilingMode::Tile;
        group.attrib.width=m.at("presentation").at("width").get<u32>();group.attrib.height=m.at("presentation").at("height").get<u32>();
        group.attrib.pitch_in_pixel=m.at("presentation").at("pitch").get<u32>();
        const auto recorded_address=m.at("presentation").at("address").get<u64>();
        const u64 address=0x56420000;
        std::printf("PRESENT_SELECTION recorded_flip=%llx replay_draw_target=%llx\n",(unsigned long long)recorded_address,(unsigned long long)address);
        presenter.RegisterVideoOutSurface(group,address);
        size_t n=0;
        for(const auto& sub:cap.submits) {
            require(sub.dcb_bytes && !(sub.dcb_bytes&3) && !(sub.ccb_bytes&3),"invalid command span");
            const auto dcb=cap.dwords(sub.dcb,sub.dcb_bytes);
            const auto ccb=sub.ccb_bytes?cap.dwords(sub.ccb,sub.ccb_bytes):std::vector<u32>{};
            std::printf("SUBMIT_BEGIN index=%zu dcb_dw=%zu ccb_dw=%zu\n",n,dcb.size(),ccb.size());
            liverpool->SubmitGfx(dcb,ccb);liverpool->SubmitDone();liverpool->WaitGpuIdle();presenter.GetRasterizer().Finish();
            std::printf("SUBMIT_COMPLETE index=%zu\n",n++);
        }
        const auto screenshot_dir=Common::FS::GetUserPath(Common::FS::PathType::ScreenshotsDir);
        std::set<std::filesystem::path> previous_pngs;
        for(const auto& f:std::filesystem::directory_iterator(screenshot_dir))
            if(f.path().extension()==".png") previous_pngs.insert(f.path());
        VideoCore::RequestScreenshot(VideoCore::ScreenshotRequest::GameOnly);
        auto* frame=presenter.PrepareFrame(group,address);
        // Finish waits for GPU work, not the host priority callback that writes PNG
        // and enqueues its UI notification. Keep the presenter/context alive for both.
        auto completion=std::make_shared<std::promise<void>>();
        auto completed=completion->get_future();
        presenter.GetRasterizer().GetScheduler().DeferPriorityOperation([completion]{completion->set_value();});
        presenter.GetRasterizer().Finish();
        require(completed.wait_for(std::chrono::seconds(30))==std::future_status::ready,
            "upstream screenshot host callback did not complete");
        std::vector<std::filesystem::path> new_pngs;
        for(const auto& f:std::filesystem::directory_iterator(screenshot_dir))
            if(f.path().extension()==".png" && !previous_pngs.contains(f.path())) new_pngs.push_back(f.path());
        require(new_pngs.size()==1,"expected exactly one new upstream screenshot");
        presenter.Present(frame);
        presenter.GetRasterizer().Finish();
        // Queue the actual screenshot behind the screenshot notification's decode
        // job. Submit its uploads on the main thread; readiness drains earlier
        // decode jobs before the presenter destroys the shared ImGui context.
        auto ui_barrier=ImGui::RefCountedTexture::DecodePngFile(new_pngs.front());
        const auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(30);
        while(!ui_barrier && std::chrono::steady_clock::now()<deadline) {
            ImGui::Core::TextureManager::Submit();
            std::this_thread::sleep_for(std::chrono::milliseconds(1));
        }
        require(bool(ui_barrier),"screenshot UI decode/upload barrier timed out");
        Common::Log::Flush();
        std::printf("FULL_CAPTURE_SUBMITTED target=%llx png=%s host_callback_complete=1 ui_jobs_drained=1\n",
            (unsigned long long)address,new_pngs.front().string().c_str());
        ui_barrier = {};
        std::printf("TEARDOWN_LIVERPOOL_BEGIN\n");
        liverpool.reset();
        std::printf("TEARDOWN_LIVERPOOL_END\n");
        // Preserve module mappings before teardown in case a dependency faults.
        {std::ifstream in("/proc/self/maps");std::ofstream out("shutdown.maps");out<<in.rdbuf();}
        struct sigaction observer{};observer.sa_sigaction=exit_fault;
        observer.sa_flags=SA_SIGINFO|SA_RESETHAND;sigemptyset(&observer.sa_mask);
        require(sigaction(SIGSEGV,&observer,nullptr)==0,"cannot register exit observer");
        // The runner must hash and inspect the actual upstream PNG and exit status.
        return 0;
    } catch(const std::exception& e) {std::fprintf(stderr,"T5_FAIL %s\n",e.what());return 1;}
}
