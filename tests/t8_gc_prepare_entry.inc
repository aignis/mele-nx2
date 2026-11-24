// Test-only entry appended INSIDE the active production vk_rasterizer.cpp branch.
// Uses its anonymous-namespace ScopedPrepareGuard and its actual OnSubmit.
extern "C" void t8_test_real_prepare_scopes(Vulkan::Rasterizer* rasterizer,
                                             void (*after)(unsigned, void*), void* context) {
    {
        Vulkan::ScopedPrepareGuard outer;
        rasterizer->OnSubmit(); after(Vulkan::prepare_depth, context);
        {
            Vulkan::ScopedPrepareGuard inner;
            rasterizer->OnSubmit(); after(Vulkan::prepare_depth, context);
        }
        rasterizer->OnSubmit(); after(Vulkan::prepare_depth, context);
    }
    rasterizer->OnSubmit(); after(Vulkan::prepare_depth, context);
}
