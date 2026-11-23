// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include "video_core/renderer_vulkan/vk_scheduler.h"
#include "video_core/texture_cache/image.h"
#include <algorithm>
#include <span>
#include <limits>
#include <stdexcept>
#include <vector>

namespace E3 {
// A dedicated, already mapped HOST_VISIBLE|HOST_COHERENT buffer, bound at offset 0.
// The caller owns it and must retain it if Finish throws; abandon the scheduler on
// any submission/device error. This function does not own or write guest memory.
// No concurrent use of this image, scheduler or staging buffer is permitted.
struct LinearReadbackTarget {
    vk::Buffer buffer;
    std::span<u8> mapped;
    vk::MemoryPropertyFlags memory_properties;
};

inline std::vector<u8> ReadLinearRgba8(Vulkan::Scheduler& scheduler,
                                     VideoCore::Image& image,
                                     LinearReadbackTarget target) {
    const auto& info = image.info;
    if (image.scheduler != &scheduler || !image.backing || !image.GetImage() ||
        info.pixel_format != vk::Format::eR8G8B8A8Unorm || info.num_bits != 32 ||
        info.num_samples != 1 || image.backing->num_samples != 1 ||
        info.resources.layers != 1 || info.resources.levels != 1 ||
        info.size.depth != 1 || !info.size.width || !info.size.height ||
        info.props.is_depth || info.props.is_block ||
        !(image.usage_flags & vk::ImageUsageFlagBits::eTransferSrc)) {
        throw std::runtime_error("readback: unsupported image; inspect actual ImageInfo first");
    }
    if (info.size.width > std::numeric_limits<size_t>::max() / 4 / info.size.height) {
        throw std::runtime_error("readback: size overflow");
    }
    const size_t bytes = size_t(info.size.width) * info.size.height * 4;
    const auto required = vk::MemoryPropertyFlagBits::eHostVisible |
                          vk::MemoryPropertyFlagBits::eHostCoherent;
    if (!target.buffer || !target.mapped.data() || bytes > target.mapped.size() ||
        (target.memory_properties & required) != required) {
        throw std::runtime_error("readback: dedicated coherent staging buffer required");
    }
    std::vector<u8> result(bytes); // Allocate before recording commands.
    // Tightly packed host result: no guest pitch or guest tiling in the copy.
    const vk::BufferImageCopy copy{
        .bufferOffset = 0,
        .bufferRowLength = 0,
        .bufferImageHeight = 0,
        .imageSubresource = {vk::ImageAspectFlagBits::eColor, 0, 0, 1},
        .imageOffset = {0, 0, 0},
        .imageExtent = {info.size.width, info.size.height, 1},
    };
    scheduler.EndRendering();
    image.Transit(vk::ImageLayout::eTransferSrcOptimal,
                  vk::AccessFlagBits2::eTransferRead, {});
    const auto command = scheduler.CommandBuffer();
    command.copyImageToBuffer(image.GetImage(), vk::ImageLayout::eTransferSrcOptimal,
                              target.buffer, copy);
    const vk::BufferMemoryBarrier2 barrier{
        .srcStageMask = vk::PipelineStageFlagBits2::eTransfer,
        .srcAccessMask = vk::AccessFlagBits2::eTransferWrite,
        .dstStageMask = vk::PipelineStageFlagBits2::eHost,
        .dstAccessMask = vk::AccessFlagBits2::eHostRead,
        .srcQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED,
        .dstQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED,
        .buffer = target.buffer,
        .offset = 0,
        .size = bytes,
    };
    const vk::DependencyInfo dependency{
        .bufferMemoryBarrierCount = 1, .pBufferMemoryBarriers = &barrier};
    command.pipelineBarrier2(dependency);
    scheduler.Finish(); // f952 submits, then waits for presubmit_tick.
    std::copy_n(target.mapped.begin(), bytes, result.begin());
    return result;
}
} // namespace E3
