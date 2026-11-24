// SPDX-License-Identifier: GPL-2.0-or-later
// Real TextureCache render-target + clear and the real Switch prepare guard.
// No direct image flag writes, replacement cache, or copied guard implementation.
#include <array>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <memory>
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
#include "video_core/texture_cache/texture_cache.h"

using namespace VideoCore;
extern "C" void t8_test_real_prepare_scopes(Vulkan::Rasterizer*,
                                             void (*)(unsigned, void*), void*);
static void check(bool condition, const char* message) {
    if (!condition) {
        std::fprintf(stderr, "T8_FUNCTIONAL_FAIL %s\n", message);
        std::fflush(nullptr);
        std::_Exit(1);
    }
}
struct Probe {
    BufferCache* cache;
    VAddr address;
    unsigned calls{};
};
static void after_submit(unsigned depth, void* opaque) {
    auto& probe = *static_cast<Probe*>(opaque);
    static constexpr unsigned expected[] = {1, 2, 1, 0};
    check(probe.calls < 4 && depth == expected[probe.calls++], "real prepare depth sequence");
    const bool registered = probe.cache->IsRegionRegistered(probe.address, 65536);
    std::fprintf(stderr, "T8_PREPARE_OBS depth=%u registered=%u\n", depth, registered);
    check(registered == (depth != 0), "GC must skip nested preparation and execute at zero");
}
int main(int argc, char** argv) {
    check(argc == 2, "mode required");
    const bool texture = std::strcmp(argv[1], "texture") == 0;
    check(texture || std::strcmp(argv[1], "prepare") == 0, "unknown mode");
    std::setvbuf(stdout, nullptr, _IONBF, 0);
    std::setvbuf(stderr, nullptr, _IONBF, 0);
    Common::PSFAttributes attributes{};
    attributes.raw = 545259552;
    Common::ElfInfo::Instance().InitializeForReplay(0x08008011, 0x08008000, attributes,
                                                   "CUSA19500", "Mass Effect", "01.00");
    Common::Log::Setup("t8-gc-functional");
    Core::Loader::SymbolsResolver symbols;
    Libraries::Kernel::RegisterTime(&symbols);
    auto* memory = Core::Memory::Instance();
    auto controls = std::make_unique<Input::GameControllers>();
    Frontend::WindowSDL window(640, 480, controls.get(), "t8-gc-functional");
    AmdGpu::Liverpool liverpool;
    liverpool.ReserveCopyBufferSpace();
    Vulkan::Instance instance(window, 0, false, false);
    Vulkan::Scheduler scheduler(instance);
    Vulkan::Rasterizer rasterizer(instance, scheduler, &liverpool);
    constexpr VAddr base = 0x4000000;
    constexpr u64 arena_size = 0x800000;
    constexpr u32 bytes = 65536;
    const auto physical = memory->Allocate(0, memory->GetTotalDirectSize(), arena_size, bytes, 0);
    check(physical != PAddr(-1), "arena allocation");
    void* actual = nullptr;
    const s32 rc = memory->MapMemory(&actual, base, arena_size,
        Core::MemoryProt::CpuReadWrite | Core::MemoryProt::GpuReadWrite,
        Core::MemoryMapFlags::Fixed | Core::MemoryMapFlags::NoOverwrite,
        Core::VMAType::Direct, "t8 functional arena", false, physical, bytes);
    check(rc == 0 && reinterpret_cast<u64>(actual) == base, "identity map");
    rasterizer.MapMemory(base, arena_size);
    auto& buffers = rasterizer.GetBufferCache();
    auto& textures = rasterizer.GetTextureCache();
    liverpool.SendCommand<true>([&] {
        std::memset(reinterpret_cast<void*>(base), 0x45, bytes);
        auto [buffer, offset] = buffers.ObtainBuffer(base, bytes, false);
        (void)offset;
        check(buffers.IsRegionRegistered(base, bytes), "initial buffer live");
        check(!buffer->dma_exposed && !buffer->is_picked, "clean buffer has no DMA/picked exclusion");
        if (!texture) {
            Probe probe{&buffers, base};
            t8_test_real_prepare_scopes(&rasterizer, after_submit, &probe);
            check(probe.calls == 4, "all prepare observations reached");
            std::fprintf(stderr, "T8_PREPARE_FUNCTIONAL_PASS\n");
            return;
        }
        const VAddr clean = base + 2 * bytes;
        std::memset(reinterpret_cast<void*>(clean), 0x46, bytes);
        auto [other, other_offset] = buffers.ObtainBuffer(clean, bytes, false);
        (void)other; (void)other_offset;
        TextureCache::ImageDesc desc{};
        desc.type = TextureCache::BindingType::RenderTarget;
        desc.info.type = AmdGpu::ImageType::Color2D;
        desc.info.pixel_format = vk::Format::eR8G8B8A8Unorm;
        desc.info.size = {128, 128, 1};
        desc.info.pitch = 128;
        desc.info.num_bits = 32;
        desc.info.guest_address = base;
        desc.info.guest_size = bytes;
        desc.info.mips_layout[0] = {bytes, 128, 128, 0};
        const auto image_id = textures.FindImage(desc);
        (void)textures.FindRenderTarget(image_id, desc);
        check(!textures.HasGpuModifiedImageInRegion(base, bytes),
              "binding alone has not written GPU content");
        vk::ClearValue value{};
        value.color.float32 = std::array<float, 4>{0.25f, 0.5f, 0.75f, 1.0f};
        textures.GetImage(image_id).Clear(value, desc.view_info.range);
        scheduler.Finish();
        check(textures.HasGpuModifiedImageInRegion(base, bytes), "productive clear creates modified image");
        check(!textures.HasGpuModifiedImageInRegion(clean, bytes), "control has no image overlap");
        check(!buffers.IsRegionGpuModified(base, bytes), "overlap buffer itself GPU clean");
        check(!buffers.IsRegionCpuModified(base, bytes), "overlap buffer itself CPU clean");
        std::fprintf(stderr, "T8_IMAGE_PRECHECK overlap=1 buffer_gpu=0 buffer_cpu=0 dma=0 picked=0\n");
        buffers.RunGarbageCollector();
        const bool kept = buffers.IsRegionRegistered(base, bytes);
        const bool clean_evicted = !buffers.IsRegionRegistered(clean, bytes);
        std::fprintf(stderr, "T8_IMAGE_GC overlap_kept=%u clean_evicted=%u bytes=%u\n",
                     kept, clean_evicted, bytes);
        check(kept, "GPU-modified image must conserve overlapping buffer");
        check(clean_evicted, "nonoverlap clean control must be evicted");
        std::fprintf(stderr, "T8_TEXTURE_FUNCTIONAL_PASS\n");
    });
    Common::Log::Flush();
    std::fflush(nullptr);
    std::_Exit(0);
}
