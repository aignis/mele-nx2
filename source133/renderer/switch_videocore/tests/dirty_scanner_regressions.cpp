// SPDX-License-Identifier: GPL-3.0-or-later
// Real-overlay regressions for DirtyScanner (B1, B2, R1, R2, R3a, R3b, R4,
// IsMapped=false, same-gen, unmap/remap, same-4KiB-page clobber parity).
#include <atomic>
#include <bit>
#include <chrono>
#include <cstdio>
#include <cstring>
#include <memory>
#include <stdexcept>
#include <string>
#include <thread>
#include <vector>
#include <unistd.h>
#include <xxhash.h>

#include "common/elf_info.h"
#include "common/logging/log.h"
#include "core/emulator_settings.h"
#include "core/libraries/kernel/time.h"
#include "core/libraries/videoout/driver.h"
#include "core/loader/symbols_resolver.h"
#include "core/memory.h"
#include "input/controller.h"
#include "sdl_window.h"
#include "shader_recompiler/info.h"
#include "t8_dirty_scanner.h"
#include "video_core/amdgpu/liverpool.h"
#include "video_core/amdgpu/pm4_cmds.h"
#include "video_core/amdgpu/resource.h"
#include "video_core/buffer_cache/buffer_cache.h"
#include "video_core/renderer_vulkan/vk_instance.h"
#include "video_core/renderer_vulkan/vk_rasterizer.h"
#include "video_core/renderer_vulkan/vk_scheduler.h"
#include "video_core/texture_cache/texture_cache.h"

extern Frontend::WindowSDL* g_window;

namespace {

void check(bool cond, const char* msg) {
    if (!cond) {
        std::fprintf(stderr, "FAIL: %s\n", msg);
        std::fflush(stderr);
        throw std::runtime_error(msg);
    }
}

struct Env {
    Frontend::WindowSDL* window{};
    Libraries::VideoOut::VideoOutPort port{};
    std::unique_ptr<AmdGpu::Liverpool> gpu;
    std::unique_ptr<Vulkan::Instance> instance;
    std::unique_ptr<Vulkan::Scheduler> scheduler;
    std::unique_ptr<Vulkan::Rasterizer> rasterizer;
    Core::MemoryManager* memory{};
    VAddr arena_base = 0x50000000ULL;
    u64 arena_size = 16ULL * 1024 * 1024; // 16 MiB

    Env() {
        Common::PSFAttributes attributes{};
        attributes.raw = 545259552;
        Common::ElfInfo::Instance().InitializeForReplay(0x08008011, 0x08008000, attributes,
                                                        "CUSA19500", "Mass Effect", "01.00");
        Common::Log::Setup("t8b-dirty-reg");
        Core::Loader::SymbolsResolver symbols;
        Libraries::Kernel::RegisterTime(&symbols);
        auto* controls = new Input::GameControllers;
        window = new Frontend::WindowSDL(1280, 720, controls, "T8b dirty scanner regressions");
        g_window = window;

        gpu = std::make_unique<AmdGpu::Liverpool>();
        gpu->ReserveCopyBufferSpace();
        gpu->SetVoPort(&port);
        instance = std::make_unique<Vulkan::Instance>(*window, 0, false, false);
        scheduler = std::make_unique<Vulkan::Scheduler>(*instance);
        rasterizer = std::make_unique<Vulkan::Rasterizer>(*instance, *scheduler, gpu.get());

        memory = Core::Memory::Instance();
        // Map first 14 MiB with CPU+GPU access (automatically calls rasterizer->MapMemory).
        const u64 gpu_mapped_size = 14ULL * 1024 * 1024;
        auto phys1 = memory->Allocate(0, memory->GetTotalDirectSize(), gpu_mapped_size, 0x10000, 0);
        check(phys1 != PAddr(-1), "physical allocation 1 failed");
        void* actual1 = nullptr;
        auto rc1 = memory->MapMemory(
            &actual1, arena_base, gpu_mapped_size,
            Core::MemoryProt::CpuReadWrite | Core::MemoryProt::GpuReadWrite,
            Core::MemoryMapFlags::Fixed | Core::MemoryMapFlags::NoOverwrite,
            Core::VMAType::Direct, "dirty-reg-gpu-mapped", false, phys1, 0x10000);
        check(rc1 == 0 && reinterpret_cast<VAddr>(actual1) == arena_base, "identity mapping 1 failed");

        // Map last 2 MiB with CPU-only access (NOT mapped in rasterizer, for IsMapped=false tests).
        const u64 cpu_only_size = 2ULL * 1024 * 1024;
        auto phys2 = memory->Allocate(0, memory->GetTotalDirectSize(), cpu_only_size, 0x10000, 0);
        check(phys2 != PAddr(-1), "physical allocation 2 failed");
        void* actual2 = nullptr;
        auto rc2 = memory->MapMemory(
            &actual2, arena_base + gpu_mapped_size, cpu_only_size,
            Core::MemoryProt::CpuReadWrite,
            Core::MemoryMapFlags::Fixed | Core::MemoryMapFlags::NoOverwrite,
            Core::VMAType::Direct, "dirty-reg-cpu-only", false, phys2, 0x10000);
        check(rc2 == 0 && reinterpret_cast<VAddr>(actual2) == arena_base + gpu_mapped_size, "identity mapping 2 failed");
    }

    template <class F>
    void on_gpu(F&& fn) {
        std::exception_ptr ep;
        gpu->SendCommand<true>([&] {
            try {
                fn();
            } catch (...) {
                ep = std::current_exception();
            }
        });
        if (ep) {
            std::rethrow_exception(ep);
        }
    }

    void drain() {
        gpu->SubmitDone();
        gpu->WaitGpuIdle();
        on_gpu([&] { rasterizer->Finish(); });
    }

    std::vector<u8> readback_buffer(VAddr addr, u32 size) {
        std::vector<u8> out(size);
        on_gpu([&] {
            auto& bc = rasterizer->GetBufferCache();
            auto [buf, off] = bc.ObtainBuffer(addr, size, false);
            VideoCore::Buffer dl(*instance, *scheduler, VideoCore::MemoryUsage::Download, 0,
                                 vk::BufferUsageFlagBits::eTransferDst, size);
            scheduler->EndRendering();
            auto cmd = scheduler->CommandBuffer();
            const vk::BufferMemoryBarrier2 pre{
                .srcStageMask = vk::PipelineStageFlagBits2::eAllCommands,
                .srcAccessMask = vk::AccessFlagBits2::eMemoryWrite | vk::AccessFlagBits2::eTransferWrite,
                .dstStageMask = vk::PipelineStageFlagBits2::eTransfer,
                .dstAccessMask = vk::AccessFlagBits2::eTransferRead,
                .buffer = buf->Handle(),
                .offset = off,
                .size = size,
            };
            cmd.pipelineBarrier2(vk::DependencyInfo{.bufferMemoryBarrierCount = 1, .pBufferMemoryBarriers = &pre});
            cmd.copyBuffer(buf->Handle(), dl.Handle(), vk::BufferCopy{off, 0, size});
            const vk::BufferMemoryBarrier2 post{
                .srcStageMask = vk::PipelineStageFlagBits2::eTransfer,
                .srcAccessMask = vk::AccessFlagBits2::eTransferWrite,
                .dstStageMask = vk::PipelineStageFlagBits2::eHost,
                .dstAccessMask = vk::AccessFlagBits2::eHostRead,
                .buffer = dl.Handle(),
                .offset = 0,
                .size = size,
            };
            cmd.pipelineBarrier2(vk::DependencyInfo{.bufferMemoryBarrierCount = 1, .pBufferMemoryBarriers = &post});
            scheduler->Flush();
            scheduler->Finish();
            std::memcpy(out.data(), dl.mapped_data.data(), size);
        });
        return out;
    }

    std::vector<u8> readback_image_r8(VideoCore::ImageId img_id, u32 w, u32 h) {
        const u32 size = w * h;
        std::vector<u8> out(size);
        on_gpu([&] {
            auto& tc = rasterizer->GetTextureCache();
            auto& image = tc.GetImage(img_id);
            VideoCore::Buffer dl(*instance, *scheduler, VideoCore::MemoryUsage::Download, 0,
                                 vk::BufferUsageFlagBits::eTransferDst, size);
            scheduler->EndRendering();
            auto cmd = scheduler->CommandBuffer();
            image.Transit(vk::ImageLayout::eTransferSrcOptimal, vk::AccessFlagBits2::eTransferRead, {}, cmd);
            vk::BufferImageCopy region{
                .bufferOffset = 0,
                .bufferRowLength = w,
                .bufferImageHeight = h,
                .imageSubresource = {vk::ImageAspectFlagBits::eColor, 0, 0, 1},
                .imageOffset = {0, 0, 0},
                .imageExtent = {w, h, 1},
            };
            cmd.copyImageToBuffer(image.GetImage(), vk::ImageLayout::eTransferSrcOptimal, dl.Handle(), region);
            const vk::BufferMemoryBarrier2 post{
                .srcStageMask = vk::PipelineStageFlagBits2::eTransfer,
                .srcAccessMask = vk::AccessFlagBits2::eTransferWrite,
                .dstStageMask = vk::PipelineStageFlagBits2::eHost,
                .dstAccessMask = vk::AccessFlagBits2::eHostRead,
                .buffer = dl.Handle(),
                .offset = 0,
                .size = size,
            };
            cmd.pipelineBarrier2(vk::DependencyInfo{.bufferMemoryBarrierCount = 1, .pBufferMemoryBarriers = &post});
            scheduler->Flush();
            scheduler->Finish();
            std::memcpy(out.data(), dl.mapped_data.data(), size);
        });
        return out;
    }

    static VideoCore::TextureCache::ImageDesc make_r8_desc(VAddr addr, u32 w, u32 h) {
        AmdGpu::Image img{};
        img.base_address = addr >> 8;
        img.data_format = u64(AmdGpu::DataFormat::Format8);
        img.num_format = u64(AmdGpu::NumberFormat::Unorm);
        img.width = w - 1;
        img.height = h - 1;
        img.pitch = w - 1;
        img.tiling_index = u64(AmdGpu::TileMode::DisplayLinearAligned);
        img.type = u64(AmdGpu::ImageType::Color2D);
        img.dst_sel_x = u64(AmdGpu::CompSwizzle::Red);
        img.dst_sel_y = u64(AmdGpu::CompSwizzle::Green);
        img.dst_sel_z = u64(AmdGpu::CompSwizzle::Blue);
        img.dst_sel_w = u64(AmdGpu::CompSwizzle::Alpha);
        Shader::ImageResource res{};
        res.is_written = false;
        return VideoCore::TextureCache::ImageDesc(img, res);
    }

    static std::vector<u32> make_dma_packet(VAddr src, VAddr dst, u32 num_bytes) {
        static_assert(sizeof(AmdGpu::PM4DmaData) == 28);
        const AmdGpu::PM4Type3Header hdr(AmdGpu::PM4ItOpcode::DmaData, 5);
        const u32 w1 = (u32(AmdGpu::DmaDataSrc::Memory) << 29) |
                       (u32(AmdGpu::DmaDataDst::Memory) << 20);
        return {
            std::bit_cast<u32>(hdr),
            w1,
            u32(src & 0xffffffffu),
            u32(src >> 32),
            u32(dst & 0xffffffffu),
            u32(dst >> 32),
            num_bytes & 0x1fffffu,
        };
    }

    static std::vector<u32> make_wait_reg_mem_packet(VAddr addr, u32 ref) {
        static_assert(sizeof(AmdGpu::PM4CmdWaitRegMem) == 28);
        const AmdGpu::PM4Type3Header hdr(AmdGpu::PM4ItOpcode::WaitRegMem, 5);
        const u32 w1 = u32(AmdGpu::PM4CmdWaitRegMem::Function::Equal) |
                       (u32(AmdGpu::PM4CmdWaitRegMem::MemSpace::Memory) << 4) |
                       (u32(AmdGpu::PM4CmdWaitRegMem::Engine::Me) << 8);
        return {
            std::bit_cast<u32>(hdr),
            w1,
            u32(addr & 0xfffffffcu),
            u32(addr >> 32),
            ref,
            0xffffffffu,
            1u,
        };
    }
};

void assert_zero_anomalies(Env& e, const char* tag) {
    VideoCore::DirtyScanner::Counters c{};
    e.on_gpu([&] { c = e.rasterizer->GetDirtyScanner().GetTotalCounters(); });
    if (c.t8_never_gpu_modified || c.t8_upload_unscanned || c.t8_scan_unmapped) {
        std::fprintf(stderr, "FAIL %s: anomalies unmapped=%llu never_gpu=%llu upload_unscanned=%llu\n",
                     tag, (unsigned long long)c.t8_scan_unmapped,
                     (unsigned long long)c.t8_never_gpu_modified,
                     (unsigned long long)c.t8_upload_unscanned);
        throw std::runtime_error("anomaly counter non-zero");
    }
}

void test_b1_case1(Env& e) {
    const VAddr addr = e.arena_base + 0x00100000;
    const u32 sz = 65536;
    std::memset(reinterpret_cast<void*>(addr), 0x11, sz);
    VideoCore::ImageId img_id{};
    e.on_gpu([&] {
        auto& bc = e.rasterizer->GetBufferCache();
        auto& tc = e.rasterizer->GetTextureCache();
        (void)bc.ObtainBuffer(addr, sz, false);
        auto desc = Env::make_r8_desc(addr, 256, 256);
        img_id = tc.FindImage(desc);
        tc.UpdateImage(img_id);
    });
    auto px0 = e.readback_image_r8(img_id, 256, 256);
    check(px0[32768] == 0x11, "B1c1 initial texel != 0x11");

    // Mutate directly on CPU without InvalidateMemory
    reinterpret_cast<u8*>(addr)[32768] = 0xAB;
    e.on_gpu([&] {
        e.rasterizer->GetDirtyScanner().AdvanceGen();
        e.rasterizer->GetTextureCache().UpdateImage(img_id);
    });
    auto px1 = e.readback_image_r8(img_id, 256, 256);
    check(px1[32768] == 0xAB, "B1c1 updated texel != 0xAB");

    // Next gen without further mutation must keep 0xAB and not invalidate
    u64 inv_before = 0, inv_after = 0;
    e.on_gpu([&] {
        auto& ds = e.rasterizer->GetDirtyScanner();
        inv_before = ds.GetTotalCounters().invalidations;
        ds.AdvanceGen();
        e.rasterizer->GetTextureCache().UpdateImage(img_id);
        inv_after = ds.GetTotalCounters().invalidations;
    });
    auto px2 = e.readback_image_r8(img_id, 256, 256);
    check(px2[32768] == 0xAB, "B1c1 repeat texel != 0xAB");
    check(inv_after == inv_before, "B1c1 unexpected invalidation on unchanged repeat");
    assert_zero_anomalies(e, "B1_case1");
    std::fprintf(stderr, "PASS B1_case1\n");
}

void test_b1_case2(Env& e) {
    const VAddr src = e.arena_base + 0x00200000;
    const VAddr dst = e.arena_base + 0x00240000;
    const u32 sz = 65536;
    std::memset(reinterpret_cast<void*>(src), 0x22, sz);
    std::memset(reinterpret_cast<void*>(dst), 0x00, sz);
    e.on_gpu([&] {
        auto& bc = e.rasterizer->GetBufferCache();
        (void)bc.ObtainBuffer(src, sz, false);
        (void)bc.ObtainBuffer(dst, sz, true);
        bc.FillBuffer(dst, sz, 0x33333333u, false);
    });
    // Mutate src directly on CPU
    reinterpret_cast<u8*>(src)[4096] = 0xCD;
    reinterpret_cast<u8*>(src)[32768] = 0xCE;
    bool dst_gpu_mod = false;
    e.on_gpu([&] {
        e.rasterizer->GetDirtyScanner().AdvanceGen();
        auto& bc = e.rasterizer->GetBufferCache();
        bc.CopyBuffer(dst, src, sz, false, false);
        dst_gpu_mod = bc.IsRegionGpuModified(dst, sz);
    });
    auto out = e.readback_buffer(dst, sz);
    check(out[4096] == 0xCD && out[32768] == 0xCE, "B1c2 CopyBuffer missed CPU mutation");
    check(dst_gpu_mod, "B1c2 dst lost GPU ownership");
    assert_zero_anomalies(e, "B1_case2");
    std::fprintf(stderr, "PASS B1_case2\n");
}

void test_b2_case1(Env& e) {
    const VAddr base = e.arena_base + 0x00300000; // 16 KiB aligned
    const VAddr resA = base + 0;    // 4 KiB page 0
    const VAddr resB = base + 8192; // 4 KiB page 2
    std::memset(reinterpret_cast<void*>(base), 0x11, 16384);
    e.on_gpu([&] {
        auto& bc = e.rasterizer->GetBufferCache();
        (void)bc.ObtainBuffer(resA, 256, true);
        bc.FillBuffer(resA, 256, 0x77777777u, false);
    });
    // CPU write ONLY B (page 2)
    std::memset(reinterpret_cast<void*>(resB), 0x99, 256);
    bool a_gpu_mod = false;
    e.on_gpu([&] {
        e.rasterizer->GetDirtyScanner().AdvanceGen();
        auto& bc = e.rasterizer->GetBufferCache();
        (void)bc.ObtainBuffer(resB, 256, false);
        (void)bc.ObtainBuffer(resA, 256, false);
        a_gpu_mod = bc.IsRegionGpuModified(resA, 256);
    });
    auto outA = e.readback_buffer(resA, 256);
    auto outB = e.readback_buffer(resB, 256);
    check(outA[0] == 0x77 && outA[255] == 0x77, "B2c1 GPU resource A clobbered by page 2 CPU write");
    check(outB[0] == 0x99 && outB[255] == 0x99, "B2c1 CPU resource B not uploaded");
    check(a_gpu_mod, "B2c1 resource A lost GPU ownership");
    assert_zero_anomalies(e, "B2_case1");
    std::fprintf(stderr, "PASS B2_case1\n");
}

void test_r1_reentrancy(Env& e) {
    const VAddr addr = e.arena_base + 0x00400000;
    const u32 sz = 65536;
    std::memset(reinterpret_cast<void*>(addr), 0x12, sz);
    VideoCore::ImageId img_id{};
    e.on_gpu([&] {
        auto& bc = e.rasterizer->GetBufferCache();
        auto& tc = e.rasterizer->GetTextureCache();
        (void)bc.ObtainBuffer(addr, sz, false);
        auto desc = Env::make_r8_desc(addr, 256, 256);
        img_id = tc.FindImage(desc);
        tc.UpdateImage(img_id);
    });
    reinterpret_cast<u8*>(addr)[0] = 0x5A;
    e.on_gpu([&] {
        e.rasterizer->GetDirtyScanner().AdvanceGen();
        // Locks TextureCache::mutex -> RefreshImage -> Scan -> Rasterizer::InvalidateMemory -> TextureCache::InvalidateMemory (recursive!)
        e.rasterizer->GetTextureCache().UpdateImage(img_id);
    });
    auto px = e.readback_image_r8(img_id, 256, 256);
    check(px[0] == 0x5A, "R1 UpdateImage over cached mutated buffer failed");
    assert_zero_anomalies(e, "R1");
    std::fprintf(stderr, "PASS R1_reentrancy\n");
}

void test_r2_clean_image_1texel(Env& e) {
    const VAddr addr = e.arena_base + 0x00500000;
    const u32 w = 128, h = 128, sz = w * h;
    std::memset(reinterpret_cast<void*>(addr), 0x10, sz);
    VideoCore::ImageId img_id{};
    e.on_gpu([&] {
        auto& tc = e.rasterizer->GetTextureCache();
        auto desc = Env::make_r8_desc(addr, w, h);
        img_id = tc.FindImage(desc);
        tc.UpdateImage(img_id);
        check(VideoCore::False(tc.GetImage(img_id).flags & VideoCore::ImageFlagBits::Dirty),
              "R2 image should be clean after initial UpdateImage");
    });
    reinterpret_cast<u8*>(addr)[64 * w + 64] = 0xEE;
    e.on_gpu([&] {
        e.rasterizer->GetDirtyScanner().AdvanceGen();
        e.rasterizer->GetTextureCache().UpdateImage(img_id);
    });
    auto px = e.readback_image_r8(img_id, w, h);
    check(px[64 * w + 64] == 0xEE, "R2 1-texel mutation on clean image missed");
    assert_zero_anomalies(e, "R2");
    std::fprintf(stderr, "PASS R2_clean_image_1texel\n");
}

void test_r3a_wait_reg_mem(Env& e) {
    // Variant 1: label NOT yet satisfied (CPU writes P and then label while GPU waits)
    const VAddr pageP = e.arena_base + 0x00600000;
    const VAddr dst1 = e.arena_base + 0x00610000;
    const VAddr dst2 = e.arena_base + 0x00620000;
    const VAddr label = e.arena_base + 0x00630000;
    std::memset(reinterpret_cast<void*>(pageP), 0x11, 4096);
    std::memset(reinterpret_cast<void*>(dst1), 0x00, 4096);
    std::memset(reinterpret_cast<void*>(dst2), 0x00, 4096);
    *reinterpret_cast<std::atomic<u32>*>(label) = 0;

    e.on_gpu([&] {
        auto& bc = e.rasterizer->GetBufferCache();
        (void)bc.ObtainBuffer(dst1, 4096, true);
        (void)bc.ObtainBuffer(dst2, 4096, true);
        bc.FillBuffer(dst1, 4096, 0x01010101u, false);
        bc.FillBuffer(dst2, 4096, 0x02020202u, false);
    });

    std::vector<u32> dcb;
    auto p1 = Env::make_dma_packet(pageP, dst1, 4096);
    auto pw = Env::make_wait_reg_mem_packet(label, 1);
    auto p2 = Env::make_dma_packet(pageP, dst2, 4096);
    dcb.insert(dcb.end(), p1.begin(), p1.end());
    dcb.insert(dcb.end(), pw.begin(), pw.end());
    dcb.insert(dcb.end(), p2.begin(), p2.end());

    std::jthread writer([&] {
        std::this_thread::sleep_for(std::chrono::milliseconds(15));
        std::memset(reinterpret_cast<void*>(pageP), 0x55, 4096);
        reinterpret_cast<std::atomic<u32>*>(label)->store(1, std::memory_order_release);
    });
    e.gpu->SubmitGfx(dcb, {});
    e.drain();
    writer.join();

    auto out1 = e.readback_buffer(dst1, 4096);
    auto out2 = e.readback_buffer(dst2, 4096);
    check(out1[0] == 0x11 && out1[4095] == 0x11, "R3a-wait dst1 != 0x11");
    check(out2[0] == 0x55 && out2[4095] == 0x55, "R3a-wait dst2 != 0x55 (missed write across WAIT_REG_MEM)");

    // Variant 2: label ALREADY satisfied on first check (0 yields) must STILL advance g_gen!
    const VAddr pageP2 = e.arena_base + 0x00640000;
    const VAddr dst3 = e.arena_base + 0x00650000;
    const VAddr dst4 = e.arena_base + 0x00660000;
    const VAddr label2 = e.arena_base + 0x00670000;
    std::memset(reinterpret_cast<void*>(pageP2), 0x22, 4096);
    *reinterpret_cast<std::atomic<u32>*>(label2) = 1; // already satisfied!
    e.on_gpu([&] {
        auto& bc = e.rasterizer->GetBufferCache();
        (void)bc.ObtainBuffer(dst3, 4096, true);
        (void)bc.ObtainBuffer(dst4, 4096, true);
        bc.FillBuffer(dst3, 4096, 0x03030303u, false);
        bc.FillBuffer(dst4, 4096, 0x04040404u, false);
        // Hook mutates pageP2 right after first DMA's CopySparseMemory, before WaitRegMem (already satisfied)
        e.rasterizer->GetDirtyScanner().after_copy_sparse_hook = [pageP2](VAddr addr, u64) {
            if (addr == pageP2) {
                std::memset(reinterpret_cast<void*>(pageP2), 0x66, 4096);
            }
        };
    });
    u64 gen_before = 0, gen_after = 0;
    e.on_gpu([&] { gen_before = e.rasterizer->GetDirtyScanner().CurrentGen(); });

    std::vector<u32> dcb2;
    auto q1 = Env::make_dma_packet(pageP2, dst3, 4096);
    auto qw = Env::make_wait_reg_mem_packet(label2, 1);
    auto q2 = Env::make_dma_packet(pageP2, dst4, 4096);
    dcb2.insert(dcb2.end(), q1.begin(), q1.end());
    dcb2.insert(dcb2.end(), qw.begin(), qw.end());
    dcb2.insert(dcb2.end(), q2.begin(), q2.end());

    e.gpu->SubmitGfx(dcb2, {});
    e.drain();
    e.on_gpu([&] {
        e.rasterizer->GetDirtyScanner().after_copy_sparse_hook = nullptr;
        gen_after = e.rasterizer->GetDirtyScanner().CurrentGen();
    });
    check(gen_after >= gen_before + 2, "R3a-immediate WaitRegMem did not advance g_gen");
    auto out3 = e.readback_buffer(dst3, 4096);
    auto out4 = e.readback_buffer(dst4, 4096);
    check(out3[0] == 0x22, "R3a-immediate dst3 != 0x22");
    check(out4[0] == 0x66, "R3a-immediate dst4 != 0x66 (WaitRegMem immediate pass did not advance gen)");
    assert_zero_anomalies(e, "R3a");
    std::fprintf(stderr, "PASS R3a_wait_reg_mem (wait + immediate)\n");
}

void test_r3b_staged_hash_toctou(Env& e) {
    const VAddr pageP = e.arena_base + 0x00700000;
    const u32 buf_sz = 65536; // >16 KiB so ObtainBuffer uses cached buffer + SynchronizeBuffer/UploadCopies
    std::vector<u8> bufA(4096, 0xAA);
    std::vector<u8> bufB(4096, 0xBB);
    const u64 hashA = XXH3_64bits(bufA.data(), 4096);
    const u64 hashB = XXH3_64bits(bufB.data(), 4096);
    check(hashA != hashB, "R3b hashA == hashB");

    std::memset(reinterpret_cast<void*>(pageP), 0x10, buf_sz);
    e.on_gpu([&] { (void)e.rasterizer->GetBufferCache().ObtainBuffer(pageP, buf_sz, false); });

    // Advance gen, write A to first 4 KiB page, install hook to write B immediately after CopySparseMemory(A)
    std::memcpy(reinterpret_cast<void*>(pageP), bufA.data(), 4096);
    u64 gen2 = 0, skips_before = 0, skips_after = 0;
    e.on_gpu([&] {
        auto& ds = e.rasterizer->GetDirtyScanner();
        ds.AdvanceGen();
        gen2 = ds.CurrentGen();
        ds.after_copy_sparse_hook = [pageP, &bufB](VAddr addr, u64 sz) {
            if (addr <= pageP && pageP < addr + sz) {
                std::memcpy(reinterpret_cast<void*>(pageP), bufB.data(), 4096);
            }
        };
        (void)e.rasterizer->GetBufferCache().ObtainBuffer(pageP, buf_sz, false);
        ds.after_copy_sparse_hook = nullptr;

        const auto* entry = ds.InspectEntryForTest(pageP);
        check(entry && entry->state == VideoCore::DirtyScanner::PageState::KNOWN, "R3b entry not KNOWN");
        check(entry->hash == hashA && entry->hash != hashB, "R3b shadow hash != hash(staging A)");
        check(entry->gen == gen2, "R3b OnUploadStaged modified gen");

        // Same gen: must skip (+1 for pageP, and 16 pages total for 64 KiB; test single 4 KiB Scan too!)
        skips_before = ds.GetTotalCounters().gen_skips;
        ds.Scan(pageP, 4096);
        skips_after = ds.GetTotalCounters().gen_skips;
    });
    check(skips_after == skips_before + 1, "R3b same-gen skip did not increment by 1");
    auto outA = e.readback_buffer(pageP, buf_sz);
    check(outA[0] == 0xAA && outA[4095] == 0xAA, "R3b GPU buffer before gen advance should still be A");

    // Advance gen: must detect guest B != shadow hashA and reupload B
    e.on_gpu([&] {
        e.rasterizer->GetDirtyScanner().AdvanceGen();
        (void)e.rasterizer->GetBufferCache().ObtainBuffer(pageP, buf_sz, false);
    });
    auto outB = e.readback_buffer(pageP, buf_sz);
    check(outB[0] == 0xBB && outB[4095] == 0xBB, "R3b GPU buffer after gen advance did not reupload B");
    assert_zero_anomalies(e, "R3b");
    std::fprintf(stderr, "PASS R3b_staged_hash_toctou\n");
}

void test_r4_buffer_marks_image_cpudirty(Env& e) {
    const VAddr addr = e.arena_base + 0x00800000;
    const u32 sz = 65536;
    std::memset(reinterpret_cast<void*>(addr), 0x31, sz);
    VideoCore::ImageId img_id{};
    e.on_gpu([&] {
        auto& bc = e.rasterizer->GetBufferCache();
        auto& tc = e.rasterizer->GetTextureCache();
        (void)bc.ObtainBuffer(addr, sz, false);
        auto desc = Env::make_r8_desc(addr, 256, 256);
        img_id = tc.FindImage(desc);
        tc.UpdateImage(img_id);
        check(VideoCore::False(tc.GetImage(img_id).flags & VideoCore::ImageFlagBits::CpuDirty),
              "R4 image not clean initially");
    });

    reinterpret_cast<u8*>(addr)[4096] = 0xDD;
    bool marked_cpu_dirty = false;
    e.on_gpu([&] {
        e.rasterizer->GetDirtyScanner().AdvanceGen();
        // Buffer path ONLY: must call full Rasterizer::InvalidateMemory -> marks image CpuDirty
        (void)e.rasterizer->GetBufferCache().ObtainBuffer(addr, sz, false);
        marked_cpu_dirty = VideoCore::True(
            e.rasterizer->GetTextureCache().GetImage(img_id).flags & VideoCore::ImageFlagBits::CpuDirty);
        // Even in the SAME gen (where Scan skips), UpdateImage must upload because CpuDirty is set!
        e.rasterizer->GetTextureCache().UpdateImage(img_id);
    });
    check(marked_cpu_dirty, "R4 buffer change did not mark overlapping image CpuDirty");
    auto px = e.readback_image_r8(img_id, 256, 256);
    check(px[4096] == 0xDD, "R4 overlapping image did not receive 0xDD");
    assert_zero_anomalies(e, "R4");
    std::fprintf(stderr, "PASS R4_buffer_marks_image_cpudirty\n");
}

void test_gpu_image_provenance(Env& e) {
    const VAddr addr = e.arena_base + 0x00c00000;
    const VAddr dst = e.arena_base + 0x00c20000;
    std::memset(reinterpret_cast<void*>(addr), 0x32, 65536);
    std::memset(reinterpret_cast<void*>(dst), 0x43, 65536);
    e.on_gpu([&] {
        auto& tc = e.rasterizer->GetTextureCache();
        for (int binding = 0; binding < 2; ++binding) {
            const VAddr fresh_addr = addr + 0x40000 + binding * 0x20000;
            std::memset(reinterpret_cast<void*>(fresh_addr), 0x44, 65536);
            auto fresh_desc = Env::make_r8_desc(fresh_addr, 256, 256);
            fresh_desc.type = binding == 0 ? VideoCore::TextureCache::BindingType::Storage : VideoCore::TextureCache::BindingType::RenderTarget;
            auto fresh_id = tc.FindImage(fresh_desc);
            VideoCore::t8_test_fresh_image_addr = fresh_addr;
            const auto before = VideoCore::t8_test_fresh_image_checks;
            if (binding == 0) (void)tc.FindTexture(fresh_id, fresh_desc);
            else (void)tc.FindRenderTarget(fresh_id, fresh_desc);
            check(VideoCore::t8_test_fresh_image_checks == before + 1, "fresh RT/storage hook not reached");
        }
        auto desc_a = Env::make_r8_desc(addr, 256, 256);
        auto desc_b = Env::make_r8_desc(dst, 256, 256);
        auto a = tc.FindImage(desc_a);
        auto b = tc.FindImage(desc_b);
        auto& img = tc.GetImage(a);
        img.flags |= VideoCore::ImageFlagBits::GpuModified;
        check(!tc.HasGpuModifiedImageInRegion(addr, 65536), "fresh pre-update image falsely GPU modified");
        tc.UpdateImage(a);
        tc.UpdateImage(b);
        vk::ClearValue clear{};
        VideoCore::SubresourceRange range{};
        range.extent.levels = 1; range.extent.layers = 1;
        img.Clear(clear, range);
        tc.InvalidateMemory(addr, 65536);
        check(VideoCore::True(img.flags & VideoCore::ImageFlagBits::CpuDirty), "invalidate lacks CpuDirty");
        check(VideoCore::True(img.flags & VideoCore::ImageFlagBits::GpuModified), "invalidate lost GpuModified");
        check(tc.HasGpuModifiedImageInRegion(addr, 65536), "GPU modified plus CPU dirty was hidden");
        check(!tc.HasGpuModifiedImageInRegion(addr + 0x10000, 4096), "non-overlap matched");
        auto& copy = tc.GetImage(b);
        copy.CopyImage(img);
        check(tc.HasGpuModifiedImageInRegion(dst, 65536), "GPU copy provenance lost");
        const auto expanded_info = img.info;
        const auto expanded = tc.TestExpandImage(expanded_info, a);
        check(VideoCore::True(tc.GetImage(expanded).flags & VideoCore::ImageFlagBits::GpuContentWritten), "expansion lost GPU content provenance");
        check(tc.HasGpuModifiedImageInRegion(addr, 65536), "expansion lost modified GPU contents");
    });
    assert_zero_anomalies(e, "GPU image provenance");
    std::fprintf(stderr, "PASS gpu_image_provenance\n");
}

void test_same_gen_single_hash(Env& e) {
    const VAddr pageP = e.arena_base + 0x00900000;
    std::memset(reinterpret_cast<void*>(pageP), 0x44, 4096);
    e.on_gpu([&] {
        auto& ds = e.rasterizer->GetDirtyScanner();
        ds.Scan(pageP, 4096);
        ds.AdvanceGen();
        const auto c0 = ds.GetTotalCounters();
        ds.Scan(pageP, 4096);
        const auto c1 = ds.GetTotalCounters();
        ds.Scan(pageP, 4096);
        const auto c2 = ds.GetTotalCounters();
        check(c1.bytes_hashed == c0.bytes_hashed + 4096, "same-gen 1st scan did not hash 4096 B");
        check(c1.gen_skips == c0.gen_skips, "same-gen 1st scan unexpectedly skipped");
        check(c2.bytes_hashed == c1.bytes_hashed, "same-gen 2nd scan hashed again");
        check(c2.gen_skips == c1.gen_skips + 1, "same-gen 2nd scan did not increment gen_skips");
    });
    assert_zero_anomalies(e, "same_gen");
    std::fprintf(stderr, "PASS same_gen_single_hash\n");
}

void test_unmap_remap(Env& e) {
    const VAddr pageP = e.arena_base + 0x00A00000;
    std::memset(reinterpret_cast<void*>(pageP), 0x42, 4096);
    e.on_gpu([&] {
        auto& ds = e.rasterizer->GetDirtyScanner();
        ds.Scan(pageP, 4096);
        const auto* entry = ds.InspectEntryForTest(pageP);
        check(entry && entry->state == VideoCore::DirtyScanner::PageState::KNOWN, "unmap init not KNOWN");
    });

    // Unmap from a NON-GPU thread (main thread) -> must queue and drain at next Scan!
    e.rasterizer->UnmapMemory(pageP, 4096);
    e.rasterizer->MapMemory(pageP, 4096);

    // Keep identical bytes 0x42: because shadow was reset to NEVER, Scan MUST invalidate again!
    e.on_gpu([&] {
        auto& ds = e.rasterizer->GetDirtyScanner();
        const u64 inv0 = ds.GetTotalCounters().invalidations;
        ds.Scan(pageP, 4096);
        const u64 inv1 = ds.GetTotalCounters().invalidations;
        check(inv1 == inv0 + 1, "unmap/remap did not reset shadow to NEVER and re-invalidate");
    });
    assert_zero_anomalies(e, "unmap_remap");
    std::fprintf(stderr, "PASS unmap_remap\n");
}

void test_unmap_scope(Env& e) {
    const auto addr = e.arena_base + 0x00a10000;
    std::memset(reinterpret_cast<void*>(addr), 0x65, 4096);
    e.on_gpu([&] { e.rasterizer->GetDirtyScanner().ScanImage(0x469, addr, 4096); });
    e.rasterizer->GetDirtyScanner().OnUnmap(addr + 0x10000, 4096);
    e.on_gpu([&] {
        auto& ds = e.rasterizer->GetDirtyScanner();
        auto c = ds.GetTotalCounters();
        ds.ScanImage(0x469, addr, 4096);
        check(ds.GetTotalCounters().bytes_hashed == c.bytes_hashed, "unrelated unmap rehashed image");
        check(ds.GetTotalCounters().invalidations == c.invalidations, "unrelated unmap invalidated image");
    });
    e.rasterizer->GetDirtyScanner().OnUnmap(addr + 32, 16);
    e.on_gpu([&] {
        auto& ds = e.rasterizer->GetDirtyScanner();
        auto c = ds.GetTotalCounters();
        ds.ScanImage(0x469, addr, 4096);
        check(ds.GetTotalCounters().bytes_hashed == c.bytes_hashed + 4096, "overlap did not rehash");
        check(ds.GetTotalCounters().invalidations == c.invalidations + 1, "overlap did not invalidate identical bytes");
    });
    std::fprintf(stderr, "PASS unmap_scope\n");
}

void test_same_4k_page_clobber_parity(Env& e) {
    // Documented upstream ReadbacksMode::Disabled parity: two resources in SAME 4 KiB page.
    const VAddr pageP = e.arena_base + 0x00B00000;
    const VAddr resA = pageP + 0;    // GPU-owned
    const VAddr resB = pageP + 2048; // CPU-written in SAME 4 KiB page
    std::memset(reinterpret_cast<void*>(pageP), 0x11, 4096);
    e.on_gpu([&] {
        auto& bc = e.rasterizer->GetBufferCache();
        (void)bc.ObtainBuffer(resA, 256, true);
        bc.FillBuffer(resA, 256, 0x77777777u, false);
    });
    std::memset(reinterpret_cast<void*>(resB), 0x88, 256);
    e.on_gpu([&] {
        e.rasterizer->GetDirtyScanner().NotifyWrite(resB,256);
        e.rasterizer->GetDirtyScanner().AdvanceGen();
        (void)e.rasterizer->GetBufferCache().ObtainBuffer(resB, 256, false);
    });
    auto outA = e.readback_buffer(resA, 256);
    auto outB = e.readback_buffer(resB, 256);
    // Upstream Disabled parity: invalidating the 4 KiB page re-uploads whole page from guest (0x11 for A, 0x88 for B).
    check(outA[0] == 0x11 && outB[0] == 0x88, "same-4KiB-page clobber parity mismatch");
    assert_zero_anomalies(e, "same_4k_clobber");
    std::fprintf(stderr, "PASS same_4k_page_clobber_parity\n");
}

void test_is_mapped_false(Env& e) {
    // Keep page CPU-readable in Core::Memory, but explicitly unmapped in rasterizer->mapped_ranges!
    const VAddr unmappedP = e.arena_base + 14ULL * 1024 * 1024;
    std::memset(reinterpret_cast<void*>(unmappedP), 0x51, 4096);
    e.rasterizer->UnmapMemory(unmappedP, 4096);
    check(!e.rasterizer->IsMapped(unmappedP, 4096), "unmappedP unexpectedly still IsMapped");
    e.on_gpu([&] {
        auto& ds = e.rasterizer->GetDirtyScanner();
        const u64 u0 = ds.GetTotalCounters().t8_scan_unmapped;
        ds.Scan(unmappedP, 4096);
        const u64 u1 = ds.GetTotalCounters().t8_scan_unmapped;
        const auto* entry = ds.InspectEntryForTest(unmappedP);
        check(u1 == u0 + 1, "IsMapped=false NEVER did not increment t8_scan_unmapped");
        check(entry && entry->state == VideoCore::DirtyScanner::PageState::NEVER && entry->gen == 0,
              "IsMapped=false NEVER modified shadow entry");
    });

    // Now map it -> becomes KNOWN
    e.rasterizer->MapMemory(unmappedP, 4096);
    u64 saved_hash = 0, saved_gen = 0;
    e.on_gpu([&] {
        auto& ds = e.rasterizer->GetDirtyScanner();
        ds.AdvanceGen();
        ds.Scan(unmappedP, 4096);
        const auto* entry = ds.InspectEntryForTest(unmappedP);
        check(entry && entry->state == VideoCore::DirtyScanner::PageState::KNOWN, "mapped page did not become KNOWN");
        saved_hash = entry->hash;
        saved_gen = entry->gen;
        check(saved_gen > 0, "mapped page gen == 0");
    });
    std::fprintf(stderr, "PASS is_mapped_false (NEVER->unmapped->mapped->KNOWN)\n");
}

void test_gpu_image_no_cpu_reupload(Env& e) {
    const VAddr addr=e.arena_base+0x00d00000;
    std::memset(reinterpret_cast<void*>(addr),0x31,65536);
    VideoCore::ImageId id{};
    e.on_gpu([&] {
        auto& tc=e.rasterizer->GetTextureCache();
        auto desc=Env::make_r8_desc(addr,256,256);
        id=tc.FindImage(desc);tc.UpdateImage(id);
        auto& img=tc.GetImage(id);
        img.flags|=VideoCore::ImageFlagBits::GpuModified;
        vk::ClearValue clear{};VideoCore::SubresourceRange range{};
        range.extent.levels=1;range.extent.layers=1;img.Clear(clear,range);
        auto& ds=e.rasterizer->GetDirtyScanner();
        auto hashes=ds.GetTotalCounters().bytes_hashed;
        auto scans=T8::Profile::scan.load();auto uploads=T8::Profile::rt_reuploads.load();
        for(unsigned frame=0;frame<8;frame++) {
            // Imported GPU buffers may update host backing; this is NOT a CPU
            // ownership transfer. It must never invalidate the live GPU image.
            std::memset(reinterpret_cast<void*>(addr),0x40+frame,65536);
            ds.AdvanceFrame();ds.Scan(addr,65536);tc.UpdateImage(id);
        }
        std::fprintf(stderr,"T484_RT_BENCH frames=8 rt_reuploads=%llu bytes_hashed_f=%llu scan_ms_f=%.6f\n",
            (unsigned long long)(T8::Profile::rt_reuploads.load()-uploads),
            (unsigned long long)((ds.GetTotalCounters().bytes_hashed-hashes)/8),
            (T8::Profile::scan.load()-scans)/8e6);
        check(ds.GetTotalCounters().bytes_hashed==hashes,"GPU image was CPU hashed");
        check(T8::Profile::rt_reuploads.load()==uploads,"GPU image was CPU reuploaded");
    });
    auto gpu=e.readback_image_r8(id,256,256);check(gpu[0]==0,"GPU clear lost to stale guest data");
    e.on_gpu([&] {
        auto& bc=e.rasterizer->GetBufferCache();auto& tc=e.rasterizer->GetTextureCache();
        bc.FillBuffer(addr,65536,0x6a6a6a6a,false);
        tc.InvalidateMemoryFromGPU(addr,65536);
        tc.UpdateImage(id);
    });
    auto alias=e.readback_image_r8(id,256,256);check(alias[0]==0x6a && alias.back()==0x6a,"GPU buffer-image alias refresh lost");
    std::fprintf(stderr,"PASS gpu_image_no_cpu_reupload_and_gpu_alias\n");
}

void test_write_bitmap(Env& e) {
    const VAddr p=e.arena_base+0x00e10000;
    e.rasterizer->MapMemory(p,8192);
    std::memset(reinterpret_cast<void*>(p),0x51,8192);
    e.on_gpu([&]{
        auto& ds=e.rasterizer->GetDirtyScanner();
        T8::Diag::options[T8_DIAG_HASH]=T8_HASH_TRACKED;
        ds.Scan(p,8192);auto c=ds.GetTotalCounters();
        ds.AdvanceFrame();ds.Scan(p,8192);
        check(ds.GetTotalCounters().bytes_hashed==c.bytes_hashed,"clean bitmap rehashed");
        // Two pages of one word must survive independently, including an unaligned range.
        ds.NotifyWrite(p+4095,2);ds.Scan(p,4096);ds.Scan(p+4096,4096);
        check(ds.GetTotalCounters().bytes_hashed==c.bytes_hashed+8192,"dirty bits lost in shared word");
        c=ds.GetTotalCounters();
        std::thread writer([&]{reinterpret_cast<u8*>(p)[0]=0x67;ds.NotifyWrite(p,1);});writer.join();
        ds.ScanImage(998,p,4096);auto h=ds.InspectEntryForTest(p)->hash;
        check(ds.GetTotalCounters().bytes_hashed==c.bytes_hashed+4096,"cross-thread dirty bit lost");
        ds.NotifyWrite(p,1);ds.ScanImage(998,p,4096);
        check(ds.GetTotalCounters().bytes_hashed==c.bytes_hashed+8192,"same-image dirty notification deduplicated away");
        reinterpret_cast<u8*>(p)[0]=0x79; // no notification: safety revalidation must catch it
        for(unsigned n=0;n<VideoCore::DirtyScanner::SafetyFrames;n++) ds.AdvanceFrame();
        ds.Scan(p,4096);check(ds.InspectEntryForTest(p)->hash!=h,"periodic direct-write recheck missing");
        c=ds.GetTotalCounters();ds.NotifyExternalChange();ds.Scan(p,8192);
        check(ds.GetTotalCounters().bytes_hashed==c.bytes_hashed+8192,"broad invalidation ignored");
        ds.OnUnmap(p,4096);ds.Scan(p,4096);
        check(ds.InspectEntryForTest(p)->state==VideoCore::DirtyScanner::PageState::KNOWN,"tracked remap not initialized");
        // Restore baseline semantics for the existing full suite.
        T8::Diag::options[T8_DIAG_HASH]=T8_HASH_SCOPED;
    });
    std::fprintf(stderr,"PASS tracked_bitmap_clean_dirty_range_thread_periodic_unmap\n");
}

void test_general_shaderwrite_barriers(Env& e) {
    e.on_gpu([&] {
        const auto target_mask = Vulkan::SelectForceGeneralAccessMask(true);
        const auto general_mask = Vulkan::SelectForceGeneralAccessMask(false);
        const auto old_feedback_mask = vk::AccessFlagBits2::eShaderRead |
                                       vk::AccessFlagBits2::eColorAttachmentWrite |
                                       vk::AccessFlagBits2::eColorAttachmentRead;
        check(target_mask == old_feedback_mask, "target mask changed feedback access");
        check(static_cast<bool>(general_mask & vk::AccessFlagBits2::eShaderRead) &&
                  static_cast<bool>(general_mask & vk::AccessFlagBits2::eShaderWrite) &&
                  !static_cast<bool>(general_mask & vk::AccessFlagBits2::eColorAttachmentWrite),
              "non-target mask did not select ShaderWrite");

        auto& tc = e.rasterizer->GetTextureCache();
        const auto stage = vk::PipelineStageFlagBits2::eComputeShader;
        auto positive_desc = Env::make_r8_desc(0x50000000ULL, 256, 256);
        auto positive_id = tc.FindImage(positive_desc);
        auto& positive = tc.GetImage(positive_id);
        positive.binding.is_target = 1u;
        (void)positive.GetBarriers(vk::ImageLayout::eGeneral, target_mask, stage, std::nullopt);
        check(positive.GetBarriers(vk::ImageLayout::eGeneral, target_mask, stage, std::nullopt).empty(),
              "target feedback mask unexpectedly emitted barrier");
        check(positive.binding.is_target, "feedback render-target binding lost");

        auto general_desc = Env::make_r8_desc(0x51000000ULL, 256, 256);
        auto general_id = tc.FindImage(general_desc);
        auto& general = tc.GetImage(general_id);
        general.binding.is_target = 0u;
        (void)general.GetBarriers(vk::ImageLayout::eGeneral, vk::AccessFlagBits2::eShaderWrite,
                                  stage, std::nullopt);
        for (unsigned i = 0; i < 2; ++i) {
            const auto barriers = general.GetBarriers(vk::ImageLayout::eGeneral, general_mask,
                                                      stage, std::nullopt);
            check(barriers.size() == 1, "shaderwrite barrier missing");
            const auto& barrier = barriers.front();
            check(barrier.oldLayout == vk::ImageLayout::eGeneral &&
                      barrier.newLayout == vk::ImageLayout::eGeneral,
                  "shaderwrite barrier layout mismatch");
            check(static_cast<bool>(barrier.srcAccessMask & vk::AccessFlagBits2::eShaderWrite) &&
                      static_cast<bool>(barrier.dstAccessMask & vk::AccessFlagBits2::eShaderWrite),
                  "shaderwrite access missing in src/dst");
            check(barrier.srcStageMask == stage && barrier.dstStageMask == stage,
                  "shaderwrite stage mismatch");
            check(!general.binding.is_target, "non-target binding changed");
        }
    });
    std::fprintf(stderr, "PASS force_general_shaderwrite_barriers\n");
}

} // namespace

static void test_device_local_gds(Env& env) {
 env.on_gpu([&]{
  auto& bc=env.rasterizer->GetBufferCache();
  auto* src=reinterpret_cast<u32*>(env.arena_base+0x00c00000);
  *src=0x76543210;env.rasterizer->InvalidateMemory(reinterpret_cast<VAddr>(src),4);
  bc.CopyBuffer(48,reinterpret_cast<VAddr>(src),4,true,false);
  check(env.rasterizer->ReadDataFromGds(48)==0x76543210,"guest to GDS mismatch");
  bc.CopyBuffer(env.arena_base+0x00c01000,48,4,false,true);
  check(bc.GetGdsBuffer()->usage==VideoCore::MemoryUsage::DeviceLocal,"GDS is not device local");
  check(env.rasterizer->ReadDataFromGds(0)==0,"GDS init not zero");
  bc.FillBuffer(16,8,0x1234abcd,true);
  check(env.rasterizer->ReadDataFromGds(16)==0x1234abcd,"GDS fill/readback mismatch");
  check(env.rasterizer->ReadDataFromGds(17)==0xcd1234ab,"GDS unaligned readback mismatch");
  bc.CopyBuffer(32,16,4,true,true);
  check(env.rasterizer->ReadDataFromGds(32)==0x1234abcd,"GDS to GDS mismatch");
 });
 auto copied=env.readback_buffer(env.arena_base+0x00c01000,4);
 u32 value;std::memcpy(&value,copied.data(),4);check(value==0x76543210,"GDS to guest mismatch");
 puts("PASS device_local_gds_init_fill_copy_readback");
}

int main() {
    std::setvbuf(stdout, nullptr, _IONBF, 0);
    std::setvbuf(stderr, nullptr, _IONBF, 0);
    try {
        T8::Diag::options[T8_DIAG_HASH]=T8_HASH_SCOPED;
        Env env;
        test_device_local_gds(env);
        test_b1_case1(env);
        test_b1_case2(env);
        test_b2_case1(env);
        test_r1_reentrancy(env);
        test_r2_clean_image_1texel(env);
        test_r3a_wait_reg_mem(env);
        test_r3b_staged_hash_toctou(env);
        test_r4_buffer_marks_image_cpudirty(env);
        test_gpu_image_provenance(env);
        test_same_gen_single_hash(env);
        test_unmap_remap(env);
        test_unmap_scope(env);
        test_same_4k_page_clobber_parity(env);
        // Run the tracked parity assertion before the deliberate unmapped-page
        // negative fixture increments the lifetime anomaly counter.
        T8::Diag::options[T8_DIAG_HASH]=T8_HASH_TRACKED;
        test_same_4k_page_clobber_parity(env);
        T8::Diag::options[T8_DIAG_HASH]=T8_HASH_SCOPED;
        test_is_mapped_false(env);
        test_gpu_image_no_cpu_reupload(env);
        test_general_shaderwrite_barriers(env);
        test_write_bitmap(env);
        // Exercise the complete coherence suite again with tracking active.
        T8::Diag::options[T8_DIAG_HASH]=T8_HASH_TRACKED;
        test_gpu_image_no_cpu_reupload(env);
        T8::Diag::options[T8_DIAG_HASH]=T8_HASH_SCOPED;
        std::fprintf(stderr, "ALL_DIRTY_SCANNER_REGRESSIONS_PASS\n");
        Common::Log::Flush();
        std::fflush(nullptr);
        ::_exit(0);
    } catch (const std::exception& ex) {
        std::fprintf(stderr, "REGRESSION_FAILED: %s\n", ex.what());
        std::fflush(nullptr);
        ::_exit(1);
    }
}
