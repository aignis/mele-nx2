#pragma once
#include "compute_case.h"
#include "video_core/texture_cache/image_info.h"
#include "video_core/texture_cache/tile_manager.h"
#include <filesystem>
#include <map>
#include <nlohmann/json.hpp>
using FixtureJson = nlohmann::json;
static std::vector<uint8_t> FixtureBytes(const std::filesystem::path &file, size_t expected = 0) {
    std::ifstream f(file, std::ios::binary | std::ios::ate);
    auto n = f.tellg();
    if (!f || n < 0 || n > 64 * 1024 * 1024 || (expected && size_t(n) != expected))
        throw std::runtime_error("fixture payload size: " + file.string());
    std::vector<uint8_t> v(size_t(n), 0);
    f.seekg(0);
    if (!f.read((char *)v.data(), v.size()))
        throw std::runtime_error("fixture read");
    return v;
}
static void SaveFixtureBytes(const char *name, std::span<const uint8_t> bytes) {
    std::ofstream f(name, std::ios::binary);
    if (!f.write((const char *)bytes.data(), bytes.size()))
        throw std::runtime_error("fixture write");
}
void RunFixture(const Vulkan::Instance &instance, Vulkan::Scheduler &scheduler,
                Vulkan::Runtime &runtime, const char *filename) {
    std::ifstream in(filename);
    FixtureJson fixture;
    in >> fixture;
    auto root = std::filesystem::path(filename).parent_path();
    Me1::GuestMemory guest;
    struct Slot {
        std::shared_ptr<std::vector<uint8_t>> bytes;
        std::shared_ptr<VideoCore::Buffer> gpu;
    };
    std::map<uint64_t, Slot> slots;
    std::vector<std::shared_ptr<VideoCore::Buffer>> private_buffers;
    std::vector<std::unique_ptr<CompiledCs>> programs;
    VideoCore::StreamBuffer stream(instance, scheduler, VideoCore::MemoryType::Stream, 1024 * 1024);
    VideoCore::TileManager tiles(instance, scheduler, runtime, stream);
    struct FinishGuard {
        Vulkan::Scheduler &scheduler;
        ~FinishGuard() { scheduler.Finish(); }
    } finish{scheduler};
    auto upload = [&](uint64_t address, const std::vector<uint8_t> &data) {
        auto b = std::make_shared<VideoCore::Buffer>(instance, address, data.size(),
                                                     VideoCore::MemoryType::HostCached,
                                                     "F32 fixture backing");
        memcpy(b->mapped_data.data(), data.data(), data.size());
        b->Flush(0, data.size());
        return b;
    };
    for (const auto &r : fixture["resources"]) {
        uint64_t a = r["guest"];
        size_t n = r["bytes"];
        if (!n || n > 16 * 1024 * 1024)
            throw std::runtime_error("fixture extent");
        auto data = std::make_shared<std::vector<uint8_t>>(n, r.value("fill", 205));
        if (r.contains("file"))
            *data = FixtureBytes(root / r["file"].get<std::string>(), n);
        guest.Map(a, data);
        slots.emplace(a, Slot{data, upload(a, *data)});
    }
    for (const auto &step : fixture["steps"])
        programs.push_back(std::make_unique<CompiledCs>(
            (root / step["request"].get<std::string>()).string().c_str(), instance, scheduler));
    const auto expected = FixtureBytes(root / fixture["expected"].get<std::string>());
    uint64_t output = fixture["output_guest"];
    if (slots.at(output).bytes->size() != expected.size())
        throw std::runtime_error("output/expected extent mismatch");
    VideoCore::ImageInfo image{};
    std::shared_ptr<VideoCore::Buffer> expected_tiled;
    if (fixture.contains("layout")) {
        const auto &l = fixture["layout"];
        image.size = {l["width"], l["height"], 1};
        if (uint64_t(image.size.width) * image.size.height * 4 != expected.size() ||
            l["pitch"] != l["width"])
            throw std::runtime_error("unsupported image extent/pitch");
        image.pitch = l["pitch"];
        image.tile_mode = AmdGpu::TileMode(l["tile_mode"].get<uint32_t>());
        image.array_mode = AmdGpu::GetArrayMode(image.tile_mode);
        image.num_bits = 32;
        image.num_samples = 1;
        image.resources = {1, 1};
        image.guest_size = l["bytes"];
        image.bank_swizzle = 0;
        image.props.is_tiled = true;
        image.mips_layout[0] =
            VideoCore::MipInfo(image.guest_size, image.pitch, image.size.height, 0);
        image.pixel_format = vk::Format(l["vk_format"].get<uint32_t>());
        image.type = AmdGpu::ImageType::Color2D;
        uint64_t source = l["source_guest"];
        auto linear = upload(0, *slots.at(source).bytes);
        private_buffers.push_back(linear);
        tiles.TileLinearBuffer(linear.get(), slots.at(source).gpu.get(), image);
        auto reference = upload(0, expected);
        private_buffers.push_back(reference);
        expected_tiled = upload(0, std::vector<uint8_t>(expected.size(), 0));
        private_buffers.push_back(expected_tiled);
        tiles.TileLinearBuffer(reference.get(), expected_tiled.get(), image);
    }
    std::vector<size_t> order;
    for (size_t i = 0; i < programs.size(); ++i)
        order.push_back(i);
    if (std::getenv("ME1_F32_REVERSE"))
        std::reverse(order.begin(), order.end());
    for (size_t stage : order) {
        auto &cs = *programs[stage];
        auto &info = cs.info;
        std::vector<vk::DescriptorBufferInfo> descriptors;
        descriptors.reserve(info.buffers.size());
        std::vector<std::shared_ptr<VideoCore::Buffer>> bound;
        for (const auto &resource : info.buffers) {
            std::shared_ptr<VideoCore::Buffer> buffer;
            if (resource.buffer_type == Shader::BufferType::Flatbuf) {
                std::vector<uint8_t> bytes(info.flattened_ud_buf.size() * 4);
                memcpy(bytes.data(), info.flattened_ud_buf.data(), bytes.size());
                buffer = upload(0, bytes);
                private_buffers.push_back(buffer);
            } else if (!resource.IsSpecial()) {
                auto sharp = resource.GetSharp(info);
                auto it = slots.find(sharp.base_address);
                if (it == slots.end() || it->second.bytes->size() != sharp.GetSize())
                    throw std::runtime_error("descriptor has no exact fixture backing");
                guest.Translate(sharp.base_address, sharp.GetSize());
                buffer = it->second.gpu;
            } else
                throw std::runtime_error("dummy/special resource forbidden");
            if (runtime.IsBufferAccessed(buffer.get(), 0, buffer->size_bytes, true))
                runtime.FlushBarriers();
            descriptors.push_back({buffer->Handle(), 0, buffer->size_bytes});
            bound.push_back(buffer);
        }
        Vulkan::Pipeline::DescriptorWrites writes;
        for (size_t i = 0; i < bound.size(); ++i)
            writes.push_back({.dstBinding = uint32_t(i),
                              .descriptorCount = 1,
                              .descriptorType = vk::DescriptorType::eStorageBuffer,
                              .pBufferInfo = &descriptors[i]});
        const vk::MemoryBarrier2 host{.srcStageMask = vk::PipelineStageFlagBits2::eHost,
                                      .srcAccessMask = vk::AccessFlagBits2::eHostWrite,
                                      .dstStageMask = vk::PipelineStageFlagBits2::eComputeShader,
                                      .dstAccessMask = vk::AccessFlagBits2::eShaderRead |
                                                       vk::AccessFlagBits2::eShaderWrite};
        scheduler.CommandBuffer().pipelineBarrier2(
            vk::DependencyInfo{.memoryBarrierCount = 1, .pMemoryBarriers = &host});
        scheduler.EndRendering();
        Shader::PushData push{};
        cs.pipeline->BindResources(writes, push);
        auto cmd = scheduler.CommandBuffer();
        cmd.bindPipeline(vk::PipelineBindPoint::eCompute, cs.pipeline->Handle());
        bool skip = std::getenv("ME1_F32_SKIP_STAGE") &&
                    std::strtoul(std::getenv("ME1_F32_SKIP_STAGE"), nullptr, 0) == stage;
        auto dims = fixture["steps"][stage]["dims"];
        if (!skip)
            cmd.dispatch(dims[0], dims[1], dims[2]);
        for (size_t i = 0; i < bound.size(); ++i)
            runtime.AccessBuffer(bound[i].get(), 0, bound[i]->size_bytes,
                                 vk::PipelineStageFlagBits2::eComputeShader,
                                 info.buffers[i].is_written ? vk::AccessFlagBits2::eShaderWrite
                                                            : vk::AccessFlagBits2::eShaderRead);
        printf("FIXTURE_DISPATCH stage=%zu HLE=0 executed=%d buffers=%zu key=%s\n", stage,
               int(!skip), bound.size(), cs.key.c_str());
    }
    runtime.FlushBarriers();
    std::shared_ptr<VideoCore::Buffer> linear_output;
    if (fixture.contains("layout")) {
        auto [detiled, offset] = tiles.DetileImage(slots.at(output).gpu.get(), 0, image);
        linear_output = upload(0, std::vector<uint8_t>(expected.size(), 0));
        private_buffers.push_back(linear_output);
        vk::BufferCopy copy{offset, 0, expected.size()};
        runtime.CopyBuffer(detiled, linear_output.get(), std::span(&copy, 1));
    }
    runtime.FlushBarriers();
    const vk::MemoryBarrier2 host_read{.srcStageMask = vk::PipelineStageFlagBits2::eAllCommands,
                                       .srcAccessMask = vk::AccessFlagBits2::eMemoryWrite,
                                       .dstStageMask = vk::PipelineStageFlagBits2::eHost,
                                       .dstAccessMask = vk::AccessFlagBits2::eHostRead};
    scheduler.CommandBuffer().pipelineBarrier2(
        vk::DependencyInfo{.memoryBarrierCount = 1, .pMemoryBarriers = &host_read});
    scheduler.Finish();
    auto actual = slots.at(output).gpu;
    actual->Invalidate(0, expected.size());
    SaveFixtureBytes("fixture-output-raw.bin", actual->mapped_data);
    if (expected_tiled) {
        expected_tiled->Invalidate(0, expected.size());
        if (memcmp(actual->mapped_data.data(), expected_tiled->mapped_data.data(), expected.size()))
            throw std::runtime_error("tiled reference byte mismatch");
    }
    auto linear = linear_output ? linear_output : actual;
    linear->Invalidate(0, expected.size());
    SaveFixtureBytes("fixture-output-linear.bin", linear->mapped_data);
    if (memcmp(linear->mapped_data.data(), expected.data(), expected.size()))
        throw std::runtime_error("fixture complete byte comparison failed");
    for (auto &[address, slot] : slots) {
        slot.gpu->Invalidate(0, slot.bytes->size());
        if (!guest.Write(address, slot.gpu->mapped_data.data(), slot.bytes->size()))
            throw std::runtime_error("fixture guest writeback");
        if (memcmp(guest.Translate(address, slot.bytes->size()).data(),
                   slot.gpu->mapped_data.data(), slot.bytes->size()))
            throw std::runtime_error("fixture guest writeback mismatch");
    }
    size_t contour = 0;
    if (fixture.contains("contour")) {
        auto rect = fixture["contour"];
        uint64_t x0 = rect[0], y0 = rect[1], width = rect[2], height = rect[3];
        if (!fixture.contains("layout") || !width || !height || x0 > image.size.width ||
            width > image.size.width - x0 || y0 > image.size.height ||
            height > image.size.height - y0)
            throw std::runtime_error("invalid contour range");
        for (size_t y = y0; y < y0 + height; ++y)
            for (size_t x = x0; x < x0 + width; ++x) {
                size_t p = (y * image.size.width + x) * 4;
                if (memcmp(linear->mapped_data.data() + p, expected.data() + p, 4))
                    throw std::runtime_error("Shepard contour mismatch");
                contour += 4;
            }
    }
    printf("FIXTURE_PASS bytes_compared=%zu raw_tiled_compared=%zu contour_bytes=%zu stages=%zu "
           "no_interstage_wait=1\n",
           expected.size(), expected_tiled ? expected.size() : 0, contour, programs.size());
}
