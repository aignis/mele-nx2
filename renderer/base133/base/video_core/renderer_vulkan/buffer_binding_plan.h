// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <span>
#include <vector>
#include "shader_recompiler/resource.h"
namespace Vulkan {
// Pipeline-owned metadata only. Resource values and descriptor indices remain dynamic.
struct BufferBindingOperation {
    Shader::BufferType type;
    bool written;
    bool formatted;
};
template <class Info> class BufferBindingPlan {
public:
    explicit BufferBindingPlan(std::span<const Info* const> stages) {
        for (const auto* stage : stages) {
            if (!stage) continue;
            Entry entry{stage, {}};
            entry.operations.reserve(stage->buffers.size());
            for (const auto& desc : stage->buffers)
                entry.operations.push_back({desc.buffer_type, desc.is_written, desc.is_formatted});
            entries.push_back(std::move(entry));
        }
    }
    std::span<const BufferBindingOperation> Operations(const Info& stage) const {
        for (const auto& entry : entries)
            if (entry.stage == &stage) return entry.operations;
        return {};
    }
private:
    struct Entry { const Info* stage; std::vector<BufferBindingOperation> operations; };
    std::vector<Entry> entries;
};
} // namespace Vulkan
