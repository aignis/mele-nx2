// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <array>
#include "r3_metrics.h"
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
        R3::live_plans.fetch_add(1,std::memory_order_relaxed);
        R3::plan_bytes.fetch_add(sizeof(*this),std::memory_order_relaxed);
    }
    ResourceBindingPlan(const ResourceBindingPlan&)=delete;
    ResourceBindingPlan& operator=(const ResourceBindingPlan&)=delete;
    ~ResourceBindingPlan(){
        R3::live_plans.fetch_sub(1,std::memory_order_relaxed);
        R3::plan_bytes.fetch_sub(sizeof(*this),std::memory_order_relaxed);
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
