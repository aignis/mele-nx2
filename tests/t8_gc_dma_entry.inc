// Appended to the active vk_rasterizer.cpp branch only for this test.
// No edits to productive BindResources, BindBuffers, JoinOverlap or OnSubmit.
#include "t8_gc_dma_window.h"
namespace Vulkan {
void T8TestDispatchDma(Rasterizer& raster, const Pipeline* pipeline, u32 groups) {
    ScopedPrepareGuard guard;
    if (!raster.BindResources(pipeline)) std::abort();
    // The real producer has now executed uses_dma and synchronized/marked cached
    // buffers. Adjust only the submitted descriptor's unreferenced tail for this
    // bank: the full 512 MiB backing allocation and productive code stay intact.
    static_assert(VideoCore::BufferCache::CACHING_PAGEBITS == T8DmaTest::PageBits);
    static_assert(sizeof(vk::DeviceAddress) == T8DmaTest::EntryBytes);
    if (!pipeline->IsCompute()) std::abort();
    const auto& stage = pipeline->GetStage(Shader::LogicalStage::Compute);
    if (!stage.uses_dma || stage.buffers.size() != 3 || !stage.images.empty() || !stage.samplers.empty())
        std::abort();
    unsigned adjusted = 0;
    for (unsigned i = 0; i < stage.buffers.size(); ++i) {
        if (stage.buffers[i].buffer_type != Shader::BufferType::BdaPagetable) continue;
        auto& info = raster.buffer_infos[i];
        const auto* table = raster.buffer_cache.GetBdaPageTableBuffer();
        if (raster.set_writes[i].pBufferInfo != &info || info.buffer != table->Handle() ||
            info.offset != 0 || info.range != table->SizeBytes()) std::abort();
        const auto limit = raster.instance.GetPhysicalDevice().getProperties().limits.maxStorageBufferRange;
        if (T8DmaTest::DescriptorBytes > limit || T8DmaTest::DescriptorBytes > info.range ||
            T8DmaTest::GuestBase + T8DmaTest::ArenaBytes > T8DmaTest::GuestCoverageEnd)
            std::abort();
        info.range = T8DmaTest::DescriptorBytes;
        ++adjusted;
        std::fprintf(stderr, "T8_DMA_WINDOW descriptor_offset=%llu descriptor_bytes=%llu "
            "backing_bytes=%llu guest_begin=0 guest_end=%llu arena_begin=%llu arena_end=%llu "
            "shader_begin=%llu shader_end=%llu max_storage=%u\n",
            (unsigned long long)T8DmaTest::DescriptorOffset,
            (unsigned long long)info.range, (unsigned long long)table->SizeBytes(),
            (unsigned long long)T8DmaTest::GuestCoverageEnd,
            (unsigned long long)T8DmaTest::GuestBase,
            (unsigned long long)(T8DmaTest::GuestBase + T8DmaTest::ArenaBytes),
            (unsigned long long)(T8DmaTest::GuestBase + T8DmaTest::InnerOffset),
            (unsigned long long)(T8DmaTest::GuestBase + T8DmaTest::InnerOffset + T8DmaTest::InnerBytes), limit);
    }
    if (adjusted != 1) std::abort();
    raster.scheduler.EndRendering();
    pipeline->BindResources(raster.set_writes, raster.buffer_barriers, raster.push_data);
    const auto command = raster.scheduler.CommandBuffer();
    command.bindPipeline(vk::PipelineBindPoint::eCompute, pipeline->Handle());
    command.dispatch(groups, 1, 1);
    raster.ResetBindings();
}
}
