// SPDX-License-Identifier: GPL-2.0-or-later
// Preventive GC (NRO 10 first cut) host test against real VMA (lavapipe under Xvfb).
//
// Cases:
//   A. a GPU-modified buffer (pending GPU write) is omitted and preserved;
//   B. a clean buffer is evicted and reconstructed byte-identically on reuse,
//      even though the guest hash is unchanged;
//   C. a DMA/BDA-exposed buffer is omitted and preserved.
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <memory>
#include <vector>

#include "common/elf_info.h"
#include "common/logging/log.h"
#include "core/libraries/kernel/time.h"
#include "core/loader/symbols_resolver.h"
#include "core/memory.h"
#include "input/controller.h"
#include "sdl_window.h"
#include "video_core/amdgpu/liverpool.h"
#include "video_core/renderer_vulkan/vk_instance.h"
#include "video_core/renderer_vulkan/vk_rasterizer.h"
#include "video_core/renderer_vulkan/vk_scheduler.h"

using namespace VideoCore;

static void step(const char* name) {
    std::fprintf(stderr, "T8_PREV_STEP %s\n", name);
    std::fflush(nullptr);
}

static void check(bool ok, const char* what) {
    if (!ok) {
        std::fprintf(stderr, "T8_PREV_FAIL %s\n", what);
        std::fflush(nullptr);
        std::exit(1);
    }
}

int main() {
    std::setvbuf(stdout, nullptr, _IONBF, 0);
    std::setvbuf(stderr, nullptr, _IONBF, 0);

    Common::PSFAttributes attributes{};
    attributes.raw = 545259552;
    Common::ElfInfo::Instance().InitializeForReplay(0x08008011, 0x08008000, attributes,
                                                    "CUSA19500", "Mass Effect", "01.00");
    Common::Log::Setup("t8-gc-preventive");
    step("log-setup");
    Core::Loader::SymbolsResolver symbols;
    Libraries::Kernel::RegisterTime(&symbols);
    step("symbols");
    auto* memory = Core::Memory::Instance();
    step("memory");

    constexpr u64 kArenaBase = 0x4000000;  // 64 MiB guest arena
    constexpr u64 kArenaSize = 0x800000;   // 8 MiB
    constexpr u64 kPage = 0x10000;
    constexpr u64 kBufSize = 0x10000;  // 64 KiB, above CACHING_PAGESIZE (16 KiB)
    const VAddr addr_gpu = kArenaBase + 0x00000;
    const VAddr addr_clean = kArenaBase + 0x20000;
    const VAddr addr_dma = kArenaBase + 0x40000;

    std::unique_ptr<Input::GameControllers> controls =
        std::make_unique<Input::GameControllers>();
    step("controls");
    Frontend::WindowSDL window(640, 480, controls.get(), "t8-gc-preventive");
    step("window");

    AmdGpu::Liverpool liverpool;
    liverpool.ReserveCopyBufferSpace();
    step("liverpool");
    Vulkan::Instance instance(window, 0, /*validation=*/false, false);
    step("instance");
    Vulkan::Scheduler scheduler(instance);
    step("scheduler");
    Vulkan::Rasterizer rasterizer(instance, scheduler, &liverpool);
    step("rasterizer");

    // Identity-map the guest arena after the Rasterizer exists: MapMemory performs an
    // early GPU unmap through MemoryManager::rasterizer, which must be non-null.
    {
        const auto physical =
            memory->Allocate(0, memory->GetTotalDirectSize(), kArenaSize, kPage, 0);
        check(physical != PAddr(-1), "arena physical allocation");
        void* actual = nullptr;
        const s32 rc = memory->MapMemory(
            &actual, kArenaBase, kArenaSize,
            Core::MemoryProt::CpuReadWrite | Core::MemoryProt::GpuReadWrite,
            Core::MemoryMapFlags::Fixed | Core::MemoryMapFlags::NoOverwrite,
            Core::VMAType::Direct, "t8-prev arena", false, physical, kPage);
        check(rc == 0 && reinterpret_cast<u64>(actual) == kArenaBase, "identity guest mapping");
    }
    step("arena-map");

    rasterizer.MapMemory(kArenaBase, kArenaSize);
    step("map-memory");

    auto& buffer_cache = rasterizer.GetBufferCache();

    std::vector<u8> clean_pattern(kBufSize);
    for (u64 i = 0; i < kBufSize; ++i) {
        clean_pattern[i] = static_cast<u8>(0x20 + (i % 0x50));
    }

    liverpool.SendCommand<true>([&] {
        // Case C: DMA/BDA-exposed buffer (must be preserved).
        std::memset(reinterpret_cast<void*>(addr_dma), 0x44, kBufSize);
        {
            auto [buf, off] = buffer_cache.ObtainBuffer(addr_dma, static_cast<u32>(kBufSize), false);
            (void)buf;
            (void)off;
        }
        buffer_cache.SynchronizeBuffersInRange(addr_dma, kBufSize);
        check(buffer_cache.IsRegionRegistered(addr_dma, kBufSize), "dma buffer registered");

        // Case A: GPU-modified buffer (pending GPU write, must be preserved).
        std::memset(reinterpret_cast<void*>(addr_gpu), 0x41, kBufSize);
        {
            auto [buf, off] = buffer_cache.ObtainBuffer(addr_gpu, static_cast<u32>(kBufSize), true);
            (void)buf;
            (void)off;
        }
        check(buffer_cache.IsRegionGpuModified(addr_gpu, kBufSize), "gpu buffer marked gpu-modified");

        // Case B: clean buffer (matches guest memory).
        std::memcpy(reinterpret_cast<void*>(addr_clean), clean_pattern.data(), kBufSize);
        {
            auto [buf, off] = buffer_cache.ObtainBuffer(addr_clean, static_cast<u32>(kBufSize), false);
            (void)buf;
            (void)off;
        }
        check(buffer_cache.IsRegionRegistered(addr_clean, kBufSize), "clean buffer registered");
        check(!buffer_cache.IsRegionGpuModified(addr_clean, kBufSize), "clean buffer not gpu-modified");
        check(!buffer_cache.IsRegionCpuModified(addr_clean, kBufSize), "clean buffer not cpu-modified");

        // Run the preventive GC (T8_FORCE_BUFFER_GC forces it past the memory threshold).
        buffer_cache.RunGarbageCollector();

        // A and C must be preserved; B must be evicted.
        check(buffer_cache.IsRegionRegistered(addr_gpu, kBufSize), "gpu-modified victim preserved");
        check(buffer_cache.IsRegionRegistered(addr_dma, kBufSize), "dma-exposed victim preserved");
        check(!buffer_cache.IsRegionRegistered(addr_clean, kBufSize), "clean victim evicted");

        // Clean eviction must mark the range CPU-modified immediately (no callback in this path).
        check(buffer_cache.IsRegionCpuModified(addr_clean, kBufSize),
              "evicted clean range marked cpu-modified");

        // Reconstruct: re-obtain uploads the exact guest bytes.
        {
            auto [buf, off] = buffer_cache.ObtainBuffer(addr_clean, static_cast<u32>(kBufSize), false);
            (void)buf;
            (void)off;
        }
        check(buffer_cache.IsRegionRegistered(addr_clean, kBufSize), "clean victim reconstructed");
        check(!buffer_cache.IsRegionCpuModified(addr_clean, kBufSize),
              "reconstruction consumed cpu-modified");

        // Read the reconstructed GPU buffer back to guest memory and compare byte for byte.
        // ObtainBuffer(is_written=true) marks GPU-modified without re-uploading (clean).
        {
            auto [buf, off] = buffer_cache.ObtainBuffer(addr_clean, static_cast<u32>(kBufSize), true);
            (void)buf;
            (void)off;
        }
        buffer_cache.ReadMemory(addr_clean, kBufSize);
    });

    check(std::memcmp(reinterpret_cast<void*>(addr_clean), clean_pattern.data(), kBufSize) == 0,
          "reconstructed bytes identical");
    std::fprintf(stderr, "T8_GC_PREVENTIVE_COMPARED bytes=%llu\n",
                 static_cast<unsigned long long>(kBufSize));

    std::fprintf(stderr, "T8_GC_PREVENTIVE_PASS\n");
    std::fflush(nullptr);
    Common::Log::Flush();
    std::fflush(nullptr);
    std::_Exit(0);
}
