// SPDX-License-Identifier: GPL-3.0-or-later
// Full capture adapter. No packet rewriting or renderer implementation changes.
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdio>
#include <dlfcn.h>
#include <fcntl.h>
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
#include "video_core/renderer_vulkan/vk_instance.h"
#include <vk_mem_alloc.h>
#include "common/elf_info.h"
#include "common/logging/log.h"
#include "common/path_util.h"
#include "core/emulator_settings.h"
#include "core/memory.h"
#include "core/libraries/gnmdriver/gnmdriver_init.h"
#include "core/libraries/kernel/process.h"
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
static nlohmann::json describe(const VideoCore::ImageInfo& i) {
    return {{"address",i.guest_address},{"guest_size",i.guest_size},{"width",i.size.width},
        {"height",i.size.height},{"pitch",i.pitch},{"format",int(i.pixel_format)},
        {"tile_mode",int(i.tile_mode)},{"bits",i.num_bits},{"samples",i.num_samples}};
}
// Diagnostic readback of existing GPU image, without FindImage/UpdateImage or RAM upload.
static nlohmann::json inspect_image(VideoCore::ImageId id, VideoCore::Image& image, const char* phase) {
    auto j=describe(image.info);j["id"]=id.index;j["flags"]=u32(image.flags);j["phase"]=phase;
    if(image.info.num_bits!=32 || image.info.num_samples!=1 || image.aspect_mask!=vk::ImageAspectFlagBits::eColor) {
        j["readback_skipped"]="only single-sample 32-bit color";return j;
    }
    auto& scheduler=*image.scheduler; scheduler.EndRendering();
    const auto width=image.info.size.width,height=image.info.size.height;
    const size_t bytes=size_t(width)*height*4;
    const VkBufferCreateInfo bi{.sType=VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,.size=bytes,
        .usage=VK_BUFFER_USAGE_TRANSFER_DST_BIT,.sharingMode=VK_SHARING_MODE_EXCLUSIVE};
    const VmaAllocationCreateInfo ai{.flags=VMA_ALLOCATION_CREATE_HOST_ACCESS_RANDOM_BIT|VMA_ALLOCATION_CREATE_MAPPED_BIT,
        .usage=VMA_MEMORY_USAGE_AUTO_PREFER_HOST};
    VkBuffer buffer{};VmaAllocation allocation{};VmaAllocationInfo mapped{};
    const auto allocator=image.instance->GetAllocator();
    require(vmaCreateBuffer(allocator,&bi,&ai,&buffer,&allocation,&mapped)==VK_SUCCESS,"diagnostic readback allocation failed");
    auto cmd=scheduler.CommandBuffer();
    image.Transit(vk::ImageLayout::eTransferSrcOptimal,vk::AccessFlagBits2::eTransferRead,{},cmd);
    const vk::BufferImageCopy copy{.imageSubresource={vk::ImageAspectFlagBits::eColor,0,0,1},.imageExtent={width,height,1}};
    cmd.copyImageToBuffer(image.GetImage(),vk::ImageLayout::eTransferSrcOptimal,vk::Buffer(buffer),copy);
    const vk::BufferMemoryBarrier2 barrier{.srcStageMask=vk::PipelineStageFlagBits2::eTransfer,
        .srcAccessMask=vk::AccessFlagBits2::eTransferWrite,.dstStageMask=vk::PipelineStageFlagBits2::eHost,
        .dstAccessMask=vk::AccessFlagBits2::eHostRead,.buffer=vk::Buffer(buffer),.offset=0,.size=bytes};
    cmd.pipelineBarrier2(vk::DependencyInfo{.bufferMemoryBarrierCount=1,.pBufferMemoryBarriers=&barrier});
    scheduler.Finish();require(vmaInvalidateAllocation(allocator,allocation,0,bytes)==VK_SUCCESS,"readback invalidate failed");
    auto* data=static_cast<const u8*>(mapped.pMappedData);size_t nonzero=0,nonblack=0;
    for(size_t n=0;n<bytes;++n)nonzero+=data[n]!=0;
    for(size_t n=0;n<bytes;n+=4)nonblack+=(data[n]||data[n+1]||data[n+2]);
    j["nonzero_bytes"]=nonzero;j["nonblack_rgb_pixels"]=nonblack;
    const auto filename=std::string(phase)+"-image-"+std::to_string(id.index)+".rgba";
    {std::ofstream raw(filename,std::ios::binary);raw.write(reinterpret_cast<const char*>(data),bytes);}
    j["raw_file"]=filename;vmaDestroyBuffer(allocator,buffer,allocation);return j;
}
// Offline state walk over the exact DCB; original submission remains whole.
static std::span<const u32> replay_init_sequence() {
    using namespace Libraries::GnmDriver;
    if(Libraries::Kernel::sceKernelIsNeoMode())return InitSequence350Neo;
    return InitSequence350;
}
static nlohmann::json trace_draw_state(const std::vector<u32>& input, bool defaults) {
    auto words=input;
    if(defaults){const auto init=replay_init_sequence();words.insert(words.begin(),init.begin(),init.end());}
    AmdGpu::Regs regs{};if(defaults)regs.SetDefaults();
    nlohmann::json result;result["defaults"]=defaults;result["draws"]=nlohmann::json::array();
    for(size_t i=0;i<words.size();) {
        const u32 header=words[i];if((header>>30)==2){++i;continue;}
        require((header>>30)==3,"trace requires type3/type2 packets");
        const u32 count=((header>>16)&0x3fff)+1,op=(header>>8)&255;
        require(i+count<words.size(),"trace truncated packet");
        const auto* data=words.data()+i+1;
        if(op==0x12)regs.SetDefaults();
        u32 base=0;
        if(op==0x69)base=0xa000;
        if(op==0x68)base=0x2000;
        if(op==0x76)base=0x2c00;
        if(op==0x79)base=0xc000;
        if(base)for(u32 k=1;k<count;++k)regs.reg_array.at(base+(data[0]&0xffff)+k-1)=data[k];
        if(op==0x3f || op==0x33)throw std::runtime_error("trace indirect buffer requires expansion");
        if(op==0x24 || op==0x25 || op==0x27 || op==0x2c || op==0x2d || op==0x30 || op==0x35 || op==0x38 || op==0x9d) {
            nlohmann::json row{{"dword",i},{"target",regs.color_buffers[0].Address()}};
            for(auto [name,offset,n] : std::initializer_list<std::tuple<const char*,u32,u32>>{
                {"DB_RENDER_CONTROL",0xa000,1},{"PA_SC_SCREEN_SCISSOR",0xa00c,2},
                {"PA_SC_WINDOW_SCISSOR",0xa081,2},{"CB_TARGET_MASK",0xa08e,1},
                {"CB_SHADER_MASK",0xa08f,1},{"PA_SC_GENERIC_SCISSOR",0xa090,2},
                {"PA_SC_VPORT_SCISSOR",0xa094,2},{"PA_CL_CLIP_CNTL",0xa204,1},
                {"PA_SU_SC_MODE_CNTL",0xa205,1},{"PA_SC_MODE_CNTL_0",0xa292,1}}) {
                auto values=nlohmann::json::array();for(u32 k=0;k<n;++k)values.push_back(regs.reg_array[offset+k]);row[name]=values;
            }
            result["draws"].push_back(row);
        }
        i+=count+1;
    }
    return result;
}
int main(int argc,char** argv) {
    std::setvbuf(stdout,nullptr,_IONBF,0);
    try {
        require(argc==3 || argc==4,"usage: t5_fullcap capture-manifest.json original-eboot.bin [present-address]");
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
        size_t parsed=0;
        const u64 address=argc==4?std::stoull(argv[3],&parsed,0):recorded_address;
        require(argc!=4 || parsed==std::strlen(argv[3]),"invalid presentation address");
        std::printf("PRESENT_SELECTION recorded_flip=%llx replay_draw_target=%llx\n",(unsigned long long)recorded_address,(unsigned long long)address);
        presenter.RegisterVideoOutSurface(group,address);
        const auto init=replay_init_sequence();
        liverpool->SubmitGfx(init,{});liverpool->SubmitDone();liverpool->WaitGpuIdle();presenter.GetRasterizer().Finish();
        std::printf("UPSTREAM_FRAME_INIT sdk=%x neo=%d dwords=%zu\n",sdk,int(Libraries::Kernel::sceKernelIsNeoMode()),init.size());
        size_t n=0;
        for(const auto& sub:cap.submits) {
            require(sub.dcb_bytes && !(sub.dcb_bytes&3) && !(sub.ccb_bytes&3),"invalid command span");
            const auto dcb=cap.dwords(sub.dcb,sub.dcb_bytes);
            const auto ccb=sub.ccb_bytes?cap.dwords(sub.ccb,sub.ccb_bytes):std::vector<u32>{};
            std::printf("SUBMIT_BEGIN index=%zu dcb_dw=%zu ccb_dw=%zu\n",n,dcb.size(),ccb.size());
            {std::ofstream trace("draw-state-trace.json");trace<<nlohmann::json{{"zero_initial",trace_draw_state(dcb,false)},{"upstream_defaults",trace_draw_state(dcb,true)}}.dump(2);}
            liverpool->SubmitGfx(dcb,ccb);liverpool->SubmitDone();liverpool->WaitGpuIdle();presenter.GetRasterizer().Finish();
            std::printf("SUBMIT_COMPLETE index=%zu\n",n++);
        }
        auto& cache=presenter.GetRasterizer().GetTextureCache();
        nlohmann::json diagnosis;diagnosis["images_before_lookup"]=nlohmann::json::array();
        for(u64 base : {address})
            cache.ForEachImageInRegion(base,1,[&](VideoCore::ImageId id,VideoCore::Image& image){
                diagnosis["images_before_lookup"].push_back(inspect_image(id,image,"before_lookup"));
            });
        const auto& cb=liverpool->regs.color_buffers[0];
        diagnosis["final_cb"]=describe(VideoCore::ImageInfo(cb,liverpool->last_cb_extent[0]));
        auto probe_desc=VideoCore::TextureCache::ImageDesc(group,address);
        diagnosis["videoout_desc"]=describe(probe_desc.info);
        diagnosis["videoout_attribute"]={{"pixel_format",u32(group.attrib.pixel_format)},
            {"tiling_mode",u32(group.attrib.tiling_mode)},{"width",group.attrib.width},
            {"height",group.attrib.height},{"pitch",group.attrib.pitch_in_pixel}};
        const auto probe_id=cache.FindImage(probe_desc);
        diagnosis["selected_before_update"]=inspect_image(probe_id,cache.GetImage(probe_id),"selected_before_update");
        cache.UpdateImage(probe_id);
        diagnosis["selected_after_update"]=inspect_image(probe_id,cache.GetImage(probe_id),"selected_after_update");
        {std::ofstream log("texture-diagnosis.json");log<<diagnosis.dump(2);}
        const auto screenshot_dir=Common::FS::GetUserPath(Common::FS::PathType::ScreenshotsDir);
        std::set<std::filesystem::path> previous_pngs;
        for(const auto& f:std::filesystem::directory_iterator(screenshot_dir))
            if(f.path().extension()==".png") previous_pngs.insert(f.path());
        VideoCore::RequestScreenshot(VideoCore::ScreenshotRequest::GameOnly);
        presenter.PrepareFrame(group,address);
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
        // The upstream host callback has closed the completed PNG. Persist it
        // before the replay process exits without emulator UI/static teardown.
        const int png_fd=::open(new_pngs.front().c_str(),O_RDONLY);
        require(png_fd>=0,"cannot open completed screenshot for fsync");
        const int sync_result=::fsync(png_fd);
        const int close_result=::close(png_fd);
        require(sync_result==0 && close_result==0,"cannot persist completed screenshot");
        Common::Log::Flush();
        std::printf("FULL_CAPTURE_SUBMITTED target=%llx png=%s host_callback_complete=1 fsync_complete=1 exit_mode=explicit_process_exit\n",
            (unsigned long long)address,new_pngs.front().string().c_str());
        std::fflush(nullptr);
        // Standalone replay intentionally bypasses emulator UI/static destructors.
        // This is process completion, not validation of upstream C++ teardown.
        ::_exit(0);
    } catch(const std::exception& e) {std::fprintf(stderr,"T5_FAIL %s\n",e.what());return 1;}
}
