from pathlib import Path
r=Path('.')
p=r/'renderer/base133/base/video_core/renderer_vulkan/resource_binding_plan.h'
p.write_text('''// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <array>
#include <cassert>
#include <cstddef>
#include <span>

namespace Vulkan {
// Pipeline-owned metadata only. Never retain sharp bytes, handles or invocation state.
// Unified indices remain dynamic: null/invalid images consume one descriptor even
// when the shader's mip fallback would otherwise consume several.
template <class Info, std::size_t MaxStages>
class ResourceBindingPlan {
public:
    struct Entry { const Info* stage{}; std::size_t buffer_count{}; };
    explicit ResourceBindingPlan(std::span<const Info* const> stages) {
        for (const auto* stage : stages) {
            if (!stage) continue;
            assert(count < MaxStages);
            entries[count++] = {stage, stage->buffers.size()};
            descriptor_writes += stage->buffers.size() + stage->images.size() + stage->samplers.size();
            uses_dma |= stage->uses_dma;
        }
    }
    auto Stages() const { return std::span{entries.data(), count}; }
    std::size_t DescriptorWrites() const { return descriptor_writes; }
    bool UsesDma() const { return uses_dma; }
private:
    std::array<Entry, MaxStages> entries{};
    std::size_t count{}, descriptor_writes{};
    bool uses_dma{};
};
} // namespace Vulkan
''')
p=r/'renderer/base133/base/video_core/renderer_vulkan/vk_pipeline_common.h'
s=p.read_text().replace('#include "shader_recompiler/profile.h"','#include "shader_recompiler/profile.h"\n#include "video_core/renderer_vulkan/resource_binding_plan.h"')
s=s.replace('    using DescriptorWrites', '''    using BindingPlan = ResourceBindingPlan<Shader::Info, Shader::MaxStageTypes>;
    const BindingPlan& GetBindingPlan() const { return *binding_plan; }

    using DescriptorWrites''').replace('    bool uses_push_descriptors{};', '    std::optional<BindingPlan> binding_plan;\n    bool uses_push_descriptors{};')
p.write_text(s)
for name,anchor in [('vk_graphics_pipeline.cpp','    std::ranges::copy(infos, stages.begin());'),('vk_compute_pipeline.cpp','    info = &info_;')]:
 p=r/'renderer/base133/base/video_core/renderer_vulkan'/name
 s=p.read_text().replace(anchor,anchor+'\n    binding_plan.emplace(GetStages());')
 p.write_text(s)
p=r/'renderer/base133/layers/01/vk_rasterizer.cpp';s=p.read_text()
a=s.index('    bool uses_dma = false;',s.index('bool Rasterizer::BindResources'))
b=s.index('    if (uses_dma) {',a)
old=s[a:b]
new='''    const auto& plan = pipeline->GetBindingPlan();
    // Invocation-owned indices: textures may change array cardinality each call.
    std::array<Shader::Backend::Bindings, Shader::MaxStageTypes> buffer_stages{};
    Shader::Backend::Bindings binding{};
    set_writes.resize(plan.DescriptorWrites());
    push_data = MakeUserData(liverpool->regs);
    std::size_t stage_index = 0;
    for (const auto& entry : plan.Stages()) {
        const auto* stage = entry.stage;
        stage->PushUd(binding, push_data);
        buffer_stages[stage_index++] = binding;
        binding.unified += entry.buffer_count;
        binding.buffer += entry.buffer_count;
        BindTextures(*stage, binding);
    }
    stage_index = 0;
    for (const auto& entry : plan.Stages()) {
        T1285::consumer=snapshot_consumer;
        BindBuffers(*entry.stage, buffer_stages[stage_index++], push_data);
        T1285::consumer=false;
    }

'''
assert s.count(old)==2
s=s.replace(old,new).replace('    if (uses_dma) {','    if (plan.UsesDma()) {')
p.write_text(s)
