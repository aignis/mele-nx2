// Appended to the active vk_rasterizer.cpp branch only for this test.
// The generated class declares this function as a test-only friend.
namespace Vulkan {
void T8TestDispatchDma(Rasterizer& raster, const Pipeline* pipeline, u32 groups) {
    ScopedPrepareGuard guard;
    if (!raster.BindResources(pipeline)) std::abort();
    raster.scheduler.EndRendering();
    pipeline->BindResources(raster.set_writes, raster.buffer_barriers, raster.push_data);
    const auto command = raster.scheduler.CommandBuffer();
    command.bindPipeline(vk::PipelineBindPoint::eCompute, pipeline->Handle());
    command.dispatch(groups, 1, 1);
    raster.ResetBindings();
}
}
