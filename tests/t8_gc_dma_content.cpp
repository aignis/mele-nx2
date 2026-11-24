// SPDX-License-Identifier: GPL-2.0-or-later
// DMA GPU content test with productive uses_dma, JoinOverlap and OnSubmit.
// Descriptor window is test-only; full production descriptor needs separate console verification.
#include <array>
#include "t8_gc_dma_window.h"
#include <vector>
#include "shader_recompiler/info.h"
#include "video_core/renderer_vulkan/vk_compute_pipeline.h"
#include "video_core/renderer_vulkan/vk_pipeline_cache.h"
#include "video_core/renderer_vulkan/vk_resource_pool.h"
#include "video_core/renderer_vulkan/vk_shader_util.h"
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
#include <vk_mem_alloc.h>

using namespace VideoCore;
namespace Vulkan { void T8TestDispatchDma(Rasterizer&, const Pipeline*, u32); }
static void check(bool condition, const char* message) {
    if (!condition) {
        std::fprintf(stderr, "T8_FUNCTIONAL_FAIL %s\n", message);
        std::fflush(nullptr);
        std::_Exit(1);
    }
}
static u8 guest_pattern(u32 offset) { return static_cast<u8>((offset * 13 + 17) & 255); }
static std::vector<u8> read_gpu(const Vulkan::Instance& instance, Vulkan::Scheduler& scheduler,
                               Buffer& source, u64 offset, u32 size) {
    Buffer host(instance, scheduler, MemoryUsage::Download, 0,
                vk::BufferUsageFlagBits::eTransferDst, size);
    scheduler.EndRendering();
    auto command = scheduler.CommandBuffer();
    const vk::MemoryBarrier2 ready{
        .srcStageMask=vk::PipelineStageFlagBits2::eAllCommands,
        .srcAccessMask=vk::AccessFlagBits2::eMemoryWrite,
        .dstStageMask=vk::PipelineStageFlagBits2::eTransfer,
        .dstAccessMask=vk::AccessFlagBits2::eTransferRead};
    command.pipelineBarrier2(vk::DependencyInfo{.memoryBarrierCount=1,.pMemoryBarriers=&ready});
    command.copyBuffer(source.Handle(), host.Handle(), vk::BufferCopy{offset,0,size});
    const vk::MemoryBarrier2 done{
        .srcStageMask=vk::PipelineStageFlagBits2::eTransfer,
        .srcAccessMask=vk::AccessFlagBits2::eTransferWrite,
        .dstStageMask=vk::PipelineStageFlagBits2::eHost,
        .dstAccessMask=vk::AccessFlagBits2::eHostRead};
    command.pipelineBarrier2(vk::DependencyInfo{.memoryBarrierCount=1,.pMemoryBarriers=&done});
    scheduler.Finish();
    check(vmaInvalidateAllocation(instance.GetAllocator(),host.buffer.allocation,0,size)==VK_SUCCESS,
          "download allocation invalidate");
    return {host.mapped_data.begin(),host.mapped_data.end()};
}
static size_t differences(const u8* actual, const u8* expected, size_t size) {
    size_t count=0;for(size_t i=0;i<size;i++)count+=actual[i]!=expected[i];return count;
}
int main(int argc, char** argv) {
    check(argc == 2, "mode required");
    check(std::strcmp(argv[1], "dma") == 0, "DMA mode required");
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
    constexpr VAddr base = T8DmaTest::GuestBase;
    constexpr u64 arena_size = T8DmaTest::ArenaBytes;
    constexpr u32 bytes = T8DmaTest::ControlBytes;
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
    constexpr u32 join_bytes = T8DmaTest::JoinBytes;
    constexpr u32 inner_offset = T8DmaTest::InnerOffset, inner_bytes = T8DmaTest::InnerBytes;
    const auto physical_device = instance.GetPhysicalDevice();
    const auto props = physical_device.getProperties();
    std::fprintf(stderr,"T8_DMA_DEVICE name=%s driver=%u api=%u maxStorageBufferRange=%u\n",
                 props.deviceName.data(),props.driverVersion,props.apiVersion,props.limits.maxStorageBufferRange);
    const auto features = physical_device.getFeatures();
    check(features.shaderInt64, "shaderInt64 required");
    check(props.limits.maxStorageBufferRange >= T8DmaTest::DescriptorBytes,
          "test BDA window exceeds maxStorageBufferRange");
    check(base + arena_size <= T8DmaTest::GuestCoverageEnd, "test BDA window covers entire arena");
    std::vector<u8> expected(join_bytes), initial(join_bytes);
    for (u32 i=0;i<join_bytes;i++)initial[i]=expected[i]=guest_pattern(i);
    for (u32 i=0;i<inner_bytes/4;i++) {
        const u32 word=0xa5c30000u ^ i;
        std::memcpy(expected.data()+inner_offset+i*4,&word,4);
    }
    liverpool.SendCommand<true>([&] {
        std::memcpy(reinterpret_cast<void*>(base),initial.data(),join_bytes);
        auto [inner,inner_off] = buffers.ObtainBuffer(base+inner_offset,inner_bytes,false);
        const BufferId before_id=buffers.FindBuffer(base+inner_offset,inner_bytes);
        const auto pre_gpu=read_gpu(instance,scheduler,*inner,inner_off,inner_bytes);
        check(differences(pre_gpu.data(),initial.data()+inner_offset,inner_bytes)==0,
              "initial GPU buffer equals guest pattern");
        // Real ComputePipeline and exact special resource descriptors of a uses_dma stage.
        // Synthetic shader metadata is explicit; this is not a GCN translation test.
        Shader::Info info{};
        info.stage=Shader::Stage::Compute;info.l_stage=Shader::LogicalStage::Compute;
        info.pgm_hash=0x5b646d61;info.uses_dma=true;
        info.flattened_ud_buf={static_cast<u32>(base+inner_offset),inner_bytes/4,0,0};
        info.buffers.push_back({.used_types=Shader::IR::Type::U32,
            .inline_cbuf=AmdGpu::Buffer::Placeholder(0xffffffffu),.buffer_type=Shader::BufferType::Flatbuf});
        info.buffers.push_back({.used_types=Shader::IR::Type::U64,
            .inline_cbuf=AmdGpu::Buffer::Placeholder(BufferCache::BDA_PAGETABLE_SIZE),
            .buffer_type=Shader::BufferType::BdaPagetable,.is_written=true});
        info.buffers.push_back({.used_types=Shader::IR::Type::U32,
            .inline_cbuf=AmdGpu::Buffer::Placeholder(0xffffffffu),
            .buffer_type=Shader::BufferType::FaultBuffer,.is_written=true});
        static constexpr const char* shader=
#include "t8_gc_dma_write_glsl.inc"
        ;
        const auto module=Vulkan::Compile(shader,vk::ShaderStageFlagBits::eCompute,instance.GetDevice());
        const std::array<vk::DescriptorPoolSize,1> pools{{{vk::DescriptorType::eStorageBuffer,32}}};
        Vulkan::DescriptorHeap heap(instance,scheduler.GetMasterSemaphore(),pools);
        Vulkan::ComputePipeline::SerializationSupport support{};
        Vulkan::ComputePipeline pipeline(instance,scheduler,heap,rasterizer.GetPipelineCache().GetProfile(),
            {},Vulkan::ComputePipelineKey{0x5b646d61},info,module,support,false);
        Vulkan::T8TestDispatchDma(rasterizer,&pipeline,inner_bytes/4/64);
        const auto written=read_gpu(instance,scheduler,*inner,inner_off,inner_bytes);
        const auto before_diff=differences(written.data(),expected.data()+inner_offset,inner_bytes);
        const auto changed=differences(written.data(),initial.data()+inner_offset,inner_bytes);
        std::fprintf(stderr,"T8_DMA_BEFORE_JOIN bytes=%u expected_diff=%zu guest_diff=%zu dma_exposed=%u\n",
                     inner_bytes,before_diff,changed,inner->dma_exposed);
        check(before_diff==0 && changed>0,"synchronized GPU write differs from guest before fusion");
        check(differences(reinterpret_cast<const u8*>(base),initial.data(),join_bytes)==0,
              "readback did not update stale guest memory");
        check(inner->dma_exposed,"uses_dma producer marked actual buffer");
        check(!buffers.IsRegionGpuModified(base+inner_offset,inner_bytes),"BDA write not tracker-marked");
        auto [replacement,replacement_offset]=buffers.ObtainBuffer(base,join_bytes,false);
        const BufferId joined_id=buffers.FindBuffer(base,join_bytes);
        check(joined_id!=before_id,"JoinOverlap produced a replacement ID");
        const bool inherited=replacement->dma_exposed;
        const auto after_join=read_gpu(instance,scheduler,*replacement,replacement_offset,join_bytes);
        check(differences(after_join.data(),expected.data(),join_bytes)==0,"JoinOverlap preserved all ranges before GC");
        // Create a clean non-DMA control only AFTER the producer synchronized existing ranges.
        const VAddr clean=base+T8DmaTest::ControlOffset;
        std::memset(reinterpret_cast<void*>(clean),0x46,bytes);
        (void)buffers.ObtainBuffer(clean,bytes,false);
        rasterizer.OnSubmit();
        const bool survived=buffers.IsRegionRegistered(base,join_bytes);
        check(!buffers.IsRegionRegistered(clean,bytes),"OnSubmit really ran forced buffer GC");
        // Continue even after eviction in the negative: reconstruct from stale guest,
        // then compare actual bytes. Sensitivity cannot rely on the flag alone.
        auto [final_buffer,final_offset]=buffers.ObtainBuffer(base,join_bytes,false);
        const auto final=read_gpu(instance,scheduler,*final_buffer,final_offset,join_bytes);
        const size_t prefix=differences(final.data(),expected.data(),inner_offset);
        const size_t middle=differences(final.data()+inner_offset,expected.data()+inner_offset,inner_bytes);
        const size_t suffix=differences(final.data()+inner_offset+inner_bytes,
                         expected.data()+inner_offset+inner_bytes,join_bytes-inner_offset-inner_bytes);
        std::fprintf(stderr,"T8_DMA_AFTER_GC inherited=%u survived=%u prefix_bytes=%u prefix_diff=%zu "
            "dma_bytes=%u dma_diff=%zu suffix_bytes=%u suffix_diff=%zu\n",inherited,survived,
            inner_offset,prefix,inner_bytes,middle,join_bytes-inner_offset-inner_bytes,suffix);
        check(survived && inherited && prefix==0 && middle==0 && suffix==0,
              "DMA content and replacement must survive JoinOverlap plus OnSubmit GC");
        instance.GetDevice().destroyShaderModule(module);
        std::fprintf(stderr,"T8_DMA_CONTENT_PASS compared=%u\n",join_bytes);
    });
    Common::Log::Flush();std::fflush(nullptr);std::_Exit(0);
}
