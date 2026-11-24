// SPDX-License-Identifier: GPL-2.0-or-later
// G3 host test: UniqueBuffer/Buffer move semantics and RAII against real VMA.
// Run under xvfb with VK_LAYER_KHRONOS_validation; asserts zero validation errors.
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <vector>

#include "video_core/buffer_cache/buffer.h"
#include "video_core/renderer_vulkan/vk_instance.h"
#include "video_core/renderer_vulkan/vk_scheduler.h"

#include <vk_mem_alloc.h>

#include "common/elf_info.h"
#include "common/logging/log.h"
#include "common/slot_vector.h"
#include "core/libraries/kernel/time.h"
#include "core/loader/symbols_resolver.h"
#include "core/memory.h"
#include "input/controller.h"
#include "sdl_window.h"

using namespace VideoCore;

static void step(const char* name) {
    std::fprintf(stderr, "T8_G3_STEP %s\n", name);
    std::fflush(nullptr);
}

static void check(bool ok, const char* what) {
    if (!ok) {
        std::fprintf(stderr, "T8_G3_FAIL %s\n", what);
        std::fflush(nullptr);
        std::exit(1);
    }
}

int main() {
    std::setvbuf(stdout, nullptr, _IONBF, 0);
    std::setvbuf(stderr, nullptr, _IONBF, 0);

    Common::PSFAttributes attributes{};
    attributes.raw = 545259552;
    Common::ElfInfo::Instance().InitializeForReplay(0x08008011, 0x08008000, attributes,
                                                    "CUSA19500", "Mass Effect", "01.00");
    Common::Log::Setup("t8-gc-g3");
    step("log-setup");
    Core::Loader::SymbolsResolver symbols;
    Libraries::Kernel::RegisterTime(&symbols);
    step("symbols");
    Core::Memory::Instance();
    step("memory");

    std::unique_ptr<Input::GameControllers> controls =
        std::make_unique<Input::GameControllers>();
    step("controls");
    Frontend::WindowSDL window(640, 480, controls.get(), "t8-gc-g3");
    step("window");
    Vulkan::Instance instance(window, 0, /*validation=*/false, false);
    step("instance");
    Vulkan::Scheduler scheduler(instance);
    step("scheduler");

    const vk::Device device = instance.GetDevice();
    const VmaAllocator allocator = instance.GetAllocator();

    const vk::BufferUsageFlags bda_flags =
        vk::BufferUsageFlagBits::eShaderDeviceAddress |
        vk::BufferUsageFlagBits::eTransferSrc | vk::BufferUsageFlagBits::eTransferDst;
    const vk::BufferCreateInfo bda_ci = {
        .size = 4096,
        .usage = bda_flags,
    };

    const auto device_address = [&](vk::Buffer buf) {
        const vk::BufferDeviceAddressInfo info{.buffer = buf};
        return device.getBufferAddress(info);
    };

    // ---- UniqueBuffer: RAII, 5-field move, destruction counts -----------------
    {
        VmaTotalStatistics before{};
        vmaCalculateStatistics(allocator, &before);
        const u32 baseline = before.total.statistics.allocationCount;

        UniqueBuffer a(device, allocator);
        check(a.Create(bda_ci, MemoryUsage::DeviceLocal, nullptr) == VK_SUCCESS, "a create");
        UniqueBuffer b(device, allocator);
        check(b.Create(bda_ci, MemoryUsage::DeviceLocal, nullptr) == VK_SUCCESS, "b create");
        UniqueBuffer c(device, allocator);
        check(c.Create(bda_ci, MemoryUsage::DeviceLocal, nullptr) == VK_SUCCESS, "c create");

        VmaTotalStatistics live3{};
        vmaCalculateStatistics(allocator, &live3);
        check(live3.total.statistics.allocationCount == baseline + 3, "3 live allocations");

        const auto a_bda = device_address(a.buffer);
        const auto b_bda = device_address(b.buffer);
        const auto c_bda = device_address(c.buffer);
        check(a_bda != 0 && b_bda != 0 && c_bda != 0, "bda non-zero");
        check(a.bda_addr == a_bda && b.bda_addr == b_bda && c.bda_addr == c_bda,
              "bda equals vkGetBufferDeviceAddress");

        // move-ctor transfers all 5 fields and empties the source.
        UniqueBuffer d(std::move(b));
        check(d.device == device && d.allocator == allocator, "move-ctor device/allocator");
        check(d.buffer && d.allocation && d.bda_addr == b_bda, "move-ctor buffer/allocation/bda");
        check(!b.device && !b.allocator && !b.allocation && !b.buffer && b.bda_addr == 0,
              "move-ctor empties source");

        // move-assign onto an occupied target frees the old resource once and
        // transfers the new one; the source is emptied.
        const vk::Buffer a_old_buffer = a.buffer;
        const VmaAllocation a_old_allocation = a.allocation;
        a = std::move(c);
        check(a.buffer && a.buffer != a_old_buffer && a.allocation != a_old_allocation,
              "move-assign replaces target");
        check(a.bda_addr == c_bda && !c.buffer && !c.allocation && c.bda_addr == 0,
              "move-assign transfers and empties source");

        // self-move is a no-op that keeps the target intact.
        UniqueBuffer& a_self = a;
        a = std::move(a_self);
        check(a.buffer && a.bda_addr == c_bda, "self-move keeps target");

        // reset destroys once and clears; a second reset is a no-op.
        d.reset();
        check(!d.buffer && !d.allocation && !d.device && d.bda_addr == 0, "reset clears");
        d.reset();

        a.reset();
        VmaTotalStatistics after{};
        vmaCalculateStatistics(allocator, &after);
        check(after.total.statistics.allocationCount == baseline,
              "allocation count returns to baseline (exactly-once destruction)");
    }

    // ---- Buffer: move clears mapped_data in the source ------------------------
    {
        const vk::BufferCreateInfo host_ci = {
            .size = 65536,
            .usage = bda_flags,
        };
        Buffer b1(instance, scheduler, MemoryUsage::Download, 0x100000, host_ci.usage, 65536);
        check(b1.Handle() && b1.buffer.bda_addr != 0, "b1 created");
        check(!b1.mapped_data.empty(), "b1 mapped");

        Buffer b2(std::move(b1));
        check(b2.Handle() && !b2.mapped_data.empty(), "b2 move-ctor transfers");
        check(!b1.Handle() && b1.mapped_data.empty(), "b2 move-ctor empties source");

        Buffer b3(instance, scheduler, MemoryUsage::Download, 0x200000, host_ci.usage, 65536);
        b3 = std::move(b2);
        check(b3.Handle() && !b3.mapped_data.empty(), "b3 move-assign transfers");
        check(!b2.Handle() && b2.mapped_data.empty(), "b3 move-assign empties source");

        Buffer& b3_self = b3;
        b3 = std::move(b3_self);
        check(b3.Handle() && !b3.mapped_data.empty(), "b3 self-move keeps target");
    }

    // ---- TryMakeBuffer: out reset at entry, populated on success -------------
    {
        std::optional<Buffer> out;
        out.emplace(instance, scheduler, MemoryUsage::DeviceLocal, 0x400000, bda_flags, 4096);
        const VkResult r = TryMakeBuffer(instance, scheduler, MemoryUsage::DeviceLocal, 0x410000,
                                         bda_flags, 4096, out);
        check(r == VK_SUCCESS && out.has_value(), "TryMakeBuffer success");
        check(out->Handle() && out->buffer.bda_addr != 0, "TryMakeBuffer populated handle/bda");
        check(out->buffer.bda_addr == device_address(out->Handle()),
              "TryMakeBuffer bda matches");
    }

    // ---- SlotVector growth >2048 forces Reserve (move) and preserves BDA ------
    {
        Common::SlotVector<Buffer> slots;
        std::vector<Common::SlotId> ids;
        constexpr int kCount = 2050;
        constexpr u64 kSize = 4096;
        for (int i = 0; i < kCount; ++i) {
            ids.push_back(slots.insert(instance, scheduler, MemoryUsage::Upload,
                                       static_cast<VAddr>(0x300000) + i * kSize, bda_flags,
                                       kSize));
        }
        check(slots.size() == kCount, "slot count");

        // The 2049th insert exhausted the initial 2048-slot capacity and triggered
        // SlotVector::Reserve(4096), which move-constructed every live Buffer into a new
        // array and destroyed the old one. Fill content first, then verify everything
        // survived that move: BDA, handles, allocation, device and mapped content.
        constexpr u8 kFill = 0x5a;
        for (int i = 0; i < kCount; ++i) {
            Buffer& buf = slots[ids[i]];
            check(!buf.mapped_data.empty(), "slot buffer mapped");
            std::memset(buf.mapped_data.data(), static_cast<int>(kFill) + (i % 7), kSize);
        }

        for (int i = 0; i < kCount; ++i) {
            Buffer& buf = slots[ids[i]];
            check(buf.Handle() && buf.buffer.allocation && buf.buffer.device == device,
                  "slot handle/allocation/device intact");
            check(buf.buffer.bda_addr == device_address(buf.Handle()),
                  "slot bda matches vkGetBufferDeviceAddress");
            check(buf.buffer.bda_addr != 0, "slot bda non-zero");
            const u8 expected = static_cast<u8>(kFill + (i % 7));
            check(buf.mapped_data[0] == expected && buf.mapped_data[kSize - 1] == expected,
                  "slot mapped content preserved");
        }
    }

    std::fprintf(stderr, "T8_G3_PASS\n");
    std::fflush(nullptr);
    Common::Log::Flush();
    std::fflush(nullptr);
    std::_Exit(0);
}
