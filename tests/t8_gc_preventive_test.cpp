// SPDX-License-Identifier: GPL-2.0-or-later
// Preventive GC (NRO 10 first cut) host test against real VMA (lavapipe under Xvfb).
//
// Cases (one forced GC over buffers created at gc_tick 0):
//   A. GPU-modified buffer (pending GPU write) is omitted and preserved;
//   B. clean buffer is evicted, then reconstructed byte-identically on reuse even
//      though the guest hash is unchanged;
//   C. DMA/BDA-exposed buffer is omitted and preserved;
//   D. a DMA-exposed buffer absorbed via JoinOverlap propagates dma_exposed to the
//      replacement, so the joined buffer is preserved (the f8588dd9 defect);
//   E. is_picked buffer is omitted and preserved;
//   F. CPU-dirty buffer is omitted and preserved;
//   G. 64 omitted victims do not consume the deletion quota: a clean buffer created
//      after them is still evicted.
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
    constexpr u64 kArenaSize = 0x2000000;  // 32 MiB
    constexpr u64 kPage = 0x10000;
    constexpr u64 kBuf = 0x10000;   // 64 KiB, above CACHING_PAGESIZE (16 KiB)
    constexpr u64 kQBuf = 0x8000;   // 32 KiB for the quota batch
    const VAddr addr_gpu = kArenaBase + 0x00000;
    const VAddr addr_clean = kArenaBase + 0x10000;
    const VAddr addr_dma = kArenaBase + 0x20000;
    const VAddr addr_picked = kArenaBase + 0x30000;
    const VAddr addr_cpudirty = kArenaBase + 0x40000;
    const VAddr addr_inner = kArenaBase + 0x50000;  // 64 KiB, absorbed by the 128 KiB join
    constexpr u64 kJoinSize = 0x20000;              // 128 KiB replacement covering addr_inner
    const VAddr quota_base = kArenaBase + 0x80000;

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
    auto& dirty_scanner = rasterizer.GetDirtyScanner();

    std::vector<u8> clean_pattern(kBuf);
    for (u64 i = 0; i < kBuf; ++i) {
        clean_pattern[i] = static_cast<u8>(0x20 + (i % 0x50));
    }

    liverpool.SendCommand<true>([&] {
        // Case C: DMA/BDA-exposed buffer (must be preserved).
        std::memset(reinterpret_cast<void*>(addr_dma), 0x44, kBuf);
        {
            auto [buf, off] = buffer_cache.ObtainBuffer(addr_dma, static_cast<u32>(kBuf), false);
            (void)buf;
            (void)off;
        }
        buffer_cache.SynchronizeBuffersInRange(addr_dma, kBuf);
        check(buffer_cache.IsRegionRegistered(addr_dma, kBuf), "dma buffer registered");

        // Case A: GPU-modified buffer (pending GPU write, must be preserved).
        std::memset(reinterpret_cast<void*>(addr_gpu), 0x41, kBuf);
        {
            auto [buf, off] = buffer_cache.ObtainBuffer(addr_gpu, static_cast<u32>(kBuf), true);
            (void)buf;
            (void)off;
        }
        check(buffer_cache.IsRegionGpuModified(addr_gpu, kBuf), "gpu buffer marked gpu-modified");

        // Case B: clean buffer (matches guest memory).
        std::memcpy(reinterpret_cast<void*>(addr_clean), clean_pattern.data(), kBuf);
        {
            auto [buf, off] = buffer_cache.ObtainBuffer(addr_clean, static_cast<u32>(kBuf), false);
            (void)buf;
            (void)off;
        }
        check(buffer_cache.IsRegionRegistered(addr_clean, kBuf), "clean buffer registered");
        check(!buffer_cache.IsRegionGpuModified(addr_clean, kBuf), "clean buffer not gpu-modified");
        check(!buffer_cache.IsRegionCpuModified(addr_clean, kBuf), "clean buffer not cpu-modified");

        // Case E: is_picked (live reference, must be preserved).
        std::memset(reinterpret_cast<void*>(addr_picked), 0x47, kBuf);
        {
            auto [buf, off] = buffer_cache.ObtainBuffer(addr_picked, static_cast<u32>(kBuf), false);
            (void)off;
            buf->is_picked = true;
        }
        check(buffer_cache.IsRegionRegistered(addr_picked, kBuf), "picked buffer registered");

        // Case F: CPU-dirty (guest wrote since build, must be preserved).
        std::memset(reinterpret_cast<void*>(addr_cpudirty), 0x48, kBuf);
        {
            auto [buf, off] = buffer_cache.ObtainBuffer(addr_cpudirty, static_cast<u32>(kBuf), false);
            (void)buf;
            (void)off;
        }
        check(rasterizer.InvalidateMemory(addr_cpudirty, kBuf), "cpu-dirty invalidation applied");
        check(buffer_cache.IsRegionCpuModified(addr_cpudirty, kBuf), "cpu-dirty buffer marked");

        // Case D: JoinOverlap must propagate dma_exposed to the replacement.
        std::memset(reinterpret_cast<void*>(addr_inner), 0x49, kBuf);
        {
            auto [buf, off] = buffer_cache.ObtainBuffer(addr_inner, static_cast<u32>(kBuf), false);
            (void)buf;
            (void)off;
        }
        buffer_cache.SynchronizeBuffersInRange(addr_inner, kBuf);  // inner dma_exposed = true
        {
            // A larger buffer covering addr_inner absorbs the dma-exposed inner buffer.
            auto [buf, off] = buffer_cache.ObtainBuffer(addr_inner, static_cast<u32>(kJoinSize), false);
            (void)buf;
            (void)off;
        }
        {
            const BufferId joined = buffer_cache.FindBuffer(addr_inner, static_cast<u32>(kJoinSize));
            check(joined && buffer_cache.GetBuffer(joined).dma_exposed,
                  "join propagates dma_exposed to replacement");
        }

        // Case G: 64 omitted victims must not consume the deletion quota.
        for (int i = 0; i < 64; ++i) {
            const VAddr a = quota_base + i * kQBuf;
            std::memset(reinterpret_cast<void*>(a), 0x45, kQBuf);
            auto [buf, off] = buffer_cache.ObtainBuffer(a, static_cast<u32>(kQBuf), true);
            (void)buf;
            (void)off;
        }
        const VAddr quota_clean = quota_base + 64 * kQBuf;
        std::memset(reinterpret_cast<void*>(quota_clean), 0x46, kQBuf);
        {
            auto [buf, off] = buffer_cache.ObtainBuffer(quota_clean, static_cast<u32>(kQBuf), false);
            (void)buf;
            (void)off;
        }
        check(buffer_cache.IsRegionRegistered(quota_clean, kQBuf), "quota clean buffer registered");

        // Case H: >512 eligible candidates must bound the LRU traversal. The 513
        // GPU-modified buffers are omitted, so without the cap the traversal would
        // walk them all; with the cap (512) the newest clean buffer is never reached.
        constexpr u64 k512Base = kArenaBase + 0x300000;
        constexpr int k512Count = 513;
        for (int i = 0; i < k512Count; ++i) {
            const VAddr a = k512Base + static_cast<u64>(i) * kQBuf;
            std::memset(reinterpret_cast<void*>(a), 0x45, kQBuf);
            auto [buf, off] = buffer_cache.ObtainBuffer(a, static_cast<u32>(kQBuf), true);
            (void)buf;
            (void)off;
        }
        const VAddr addr_512_clean = k512Base + static_cast<u64>(k512Count) * kQBuf;
        std::memset(reinterpret_cast<void*>(addr_512_clean), 0x46, kQBuf);
        {
            auto [buf, off] =
                buffer_cache.ObtainBuffer(addr_512_clean, static_cast<u32>(kQBuf), false);
            (void)buf;
            (void)off;
        }

        // Record the dirty-scanner guest hash before eviction (unchanged afterwards).
        const auto hash_before = dirty_scanner.InspectEntryForTest(addr_clean);
        check(hash_before != nullptr, "dirty-scanner entry present before eviction");

        // Run the preventive GC (T8_FORCE_BUFFER_GC forces it past the memory threshold).
        buffer_cache.RunGarbageCollector();

        // A, C, D, E, F must be preserved; B and the quota clean buffer must be evicted.
        check(buffer_cache.IsRegionRegistered(addr_gpu, kBuf), "gpu-modified victim preserved");
        check(buffer_cache.IsRegionRegistered(addr_dma, kBuf), "dma-exposed victim preserved");
        check(buffer_cache.IsRegionRegistered(addr_inner, kJoinSize), "joined dma-exposed victim preserved");
        check(buffer_cache.IsRegionRegistered(addr_picked, kBuf), "is_picked victim preserved");
        check(buffer_cache.IsRegionRegistered(addr_cpudirty, kBuf), "cpu-dirty victim preserved");
        check(!buffer_cache.IsRegionRegistered(addr_clean, kBuf), "clean victim evicted");
        check(!buffer_cache.IsRegionRegistered(quota_clean, kQBuf),
              "quota clean victim evicted (omissions did not consume quota)");
        check(buffer_cache.IsRegionRegistered(addr_512_clean, kQBuf),
              "512-cap clean buffer beyond traversal not visited");

        // Clean eviction must mark the range CPU-modified immediately (no callback here).
        check(buffer_cache.IsRegionCpuModified(addr_clean, kBuf),
              "evicted clean range marked cpu-modified");

        // Reconstruct: re-obtain uploads the exact guest bytes even though the guest
        // hash did not change (the CPU-modified mark, not the scanner, drives the upload).
        {
            auto [buf, off] = buffer_cache.ObtainBuffer(addr_clean, static_cast<u32>(kBuf), false);
            (void)buf;
            (void)off;
        }
        check(buffer_cache.IsRegionRegistered(addr_clean, kBuf), "clean victim reconstructed");
        check(!buffer_cache.IsRegionCpuModified(addr_clean, kBuf),
              "reconstruction consumed cpu-modified");

        const auto hash_after = dirty_scanner.InspectEntryForTest(addr_clean);
        check(hash_after != nullptr && hash_after->hash == hash_before->hash,
              "reconstruction guest hash unchanged");

        // Read the reconstructed GPU buffer back to guest memory and compare byte for byte.
        {
            auto [buf, off] = buffer_cache.ObtainBuffer(addr_clean, static_cast<u32>(kBuf), true);
            (void)buf;
            (void)off;
        }
        buffer_cache.ReadMemory(addr_clean, kBuf);
    });

    check(std::memcmp(reinterpret_cast<void*>(addr_clean), clean_pattern.data(), kBuf) == 0,
          "reconstructed bytes identical");
    std::fprintf(stderr, "T8_GC_PREVENTIVE_COMPARED bytes=%llu\n",
                 static_cast<unsigned long long>(kBuf));

    std::fprintf(stderr, "T8_GC_PREVENTIVE_PASS\n");
    std::fflush(nullptr);
    Common::Log::Flush();
    std::fflush(nullptr);
    std::_Exit(0);
}
