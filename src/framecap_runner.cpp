// SPDX-FileCopyrightText: Copyright 2026 shadPS4 Emulator Project
// SPDX-License-Identifier: GPL-2.0-or-later

#include "framecap_runner.h"

#include <algorithm>
#include <chrono>
#include <cstring>
#include <fstream>
#include <limits>
#include <memory>
#include <span>
#include <stdexcept>
#include <string>
#include <vector>

#include "common/singleton.h"
#include "common/elf_info.h"
#include "core/emulator_settings.h"
#include "core/libraries/videoout/buffer.h"
#include "core/memory.h"
#include "input/controller.h"
#include "sdl_window.h"
#include "video_core/amdgpu/liverpool.h"
#include "video_core/renderer_vulkan/vk_presenter.h"

extern Frontend::WindowSDL* g_window;
extern std::unique_ptr<Vulkan::Presenter> presenter;
extern std::unique_ptr<AmdGpu::Liverpool> liverpool;

namespace Core {
namespace {

constexpr u32 kMagic0 = 0x4631454d;
constexpr u32 kMagic1 = 0x454d4152;
constexpr u32 kVersion = 1;
constexpr u64 kGuestPageSize = 1ULL << GUEST_PAGE_BITS;

struct Range {
    u64 guest;
    u64 size;
    size_t file_offset;
};

struct Submit {
    u64 dcb;
    u64 dcb_bytes;
    u64 ccb;
    u64 ccb_bytes;
};

struct Relocation {
    u64 guest;
    u64 size;
    u64 mapped;
};

struct Capture {
    std::vector<u8> bytes;
    std::vector<Submit> submits;
    std::vector<Range> ranges;

    u32 Read32(size_t offset) const {
        if (offset + sizeof(u32) > bytes.size())
            throw std::runtime_error("truncated ME1FRAME u32");
        u32 value;
        std::memcpy(&value, bytes.data() + offset, sizeof(value));
        return value;
    }

    u64 Read64(size_t offset) const {
        if (offset + sizeof(u64) > bytes.size())
            throw std::runtime_error("truncated ME1FRAME u64");
        u64 value;
        std::memcpy(&value, bytes.data() + offset, sizeof(value));
        return value;
    }

    explicit Capture(const std::filesystem::path& path) {
        std::ifstream file(path, std::ios::binary | std::ios::ate);
        if (!file)
            throw std::runtime_error("cannot open ME1FRAME: " + path.string());
        const auto length = file.tellg();
        if (length < 0)
            throw std::runtime_error("cannot stat ME1FRAME");
        bytes.resize(static_cast<size_t>(length));
        file.seekg(0);
        if (!bytes.empty() && !file.read(reinterpret_cast<char*>(bytes.data()), length))
            throw std::runtime_error("cannot read ME1FRAME");
        if (bytes.size() < 24 || Read32(0) != kMagic0 || Read32(4) != kMagic1 ||
            Read32(8) != kVersion || Read32(20) != 0)
            throw std::runtime_error("invalid ME1FRAME v1 header");

        const u32 submit_count = Read32(12);
        const u32 range_count = Read32(16);
        size_t offset = 24;
        if (submit_count > (bytes.size() - offset) / 32)
            throw std::runtime_error("invalid ME1FRAME submit table");
        submits.reserve(submit_count);
        for (u32 i = 0; i < submit_count; ++i) {
            submits.push_back({Read64(offset), Read64(offset + 8), Read64(offset + 16),
                               Read64(offset + 24)});
            offset += 32;
        }
        ranges.reserve(range_count);
        for (u32 i = 0; i < range_count; ++i) {
            if (offset + 16 > bytes.size())
                throw std::runtime_error("truncated ME1FRAME range table");
            const u64 guest = Read64(offset);
            const u64 size = Read64(offset + 8);
            offset += 16;
            if (size > bytes.size() - offset)
                throw std::runtime_error("truncated ME1FRAME range data");
            ranges.push_back({guest, size, offset});
            offset += static_cast<size_t>(size);
        }
        if (offset != bytes.size())
            throw std::runtime_error("trailing ME1FRAME data");
    }

    std::span<const u8> Read(u64 guest, u64 size) const {
        for (const auto& range : ranges) {
            if (guest >= range.guest && size <= range.size && guest - range.guest <= range.size - size)
                return {bytes.data() + range.file_offset + static_cast<size_t>(guest - range.guest),
                        static_cast<size_t>(size)};
        }
        throw std::runtime_error("ME1FRAME guest address is outside captured ranges");
    }
};

u64 AlignUpGuest(u64 value) {
    return (value + kGuestPageSize - 1) & ~(kGuestPageSize - 1);
}

u64 TranslateGuest(u64 guest, const std::vector<Relocation>& relocations) {
    for (const auto& relocation : relocations) {
        if (guest >= relocation.guest && guest - relocation.guest < relocation.size)
            return relocation.mapped + (guest - relocation.guest);
    }
    return guest;
}

u32 TranslateRawWord(u32 word, const std::vector<Relocation>& relocations) {
    const u64 translated = TranslateGuest(word, relocations);
    if (translated != word && translated <= std::numeric_limits<u32>::max())
        return static_cast<u32>(translated);
    return word;
}

u32 TranslatePackedWord(u32 word, const std::vector<Relocation>& relocations) {
    const u64 guest = static_cast<u64>(word) << 8;
    const u64 translated = TranslateGuest(guest, relocations);
    if (translated != guest && (translated & 0xff) == 0)
        return static_cast<u32>(translated >> 8);
    return word;
}

void PatchPointerWord(u32& word, const std::vector<Relocation>& relocations) {
    const u32 raw = TranslateRawWord(word, relocations);
    if (raw != word) {
        word = raw;
        return;
    }
    word = TranslatePackedWord(word, relocations);
}

void PatchCapturedPointers(u8* mapped, u64 size, const std::vector<Relocation>& relocations) {
    // Resource descriptors and user-data blocks commonly contain full 64-bit
    // guest pointers. Do not scan arbitrary 32-bit words here: shader code is
    // also in the capture and may contain values that look like addresses.
    for (u64 offset = 0; offset + sizeof(u64) <= size; offset += sizeof(u32)) {
        u64 value = 0;
        std::memcpy(&value, mapped + offset, sizeof(value));
        const u64 translated = TranslateGuest(value, relocations);
        if (translated != value)
            std::memcpy(mapped + offset, &translated, sizeof(translated));
    }
}

void PatchDcb(u32* words, size_t dwords, const std::vector<Relocation>& relocations,
              u64 safe_wait_address) {
    size_t offset = 0;
    while (offset < dwords) {
        const u32 header = words[offset];
        if ((header >> 30) != 3)
            break;
        const u32 count = ((header >> 16) & 0x3fff) + 1;
        if (offset + count + 1 > dwords)
            break;
        const u32 opcode = (header >> 8) & 0xff;
        const size_t body = offset + 1;

        if (opcode == 0x3c && count >= 3 && words[body + 1] == 0 && words[body + 2] == 0) {
            // The capture contains initialization waits with a null memory
            // address. Give Liverpool a zeroed replay-local label so these
            // already-satisfied waits do not dereference address zero.
            words[body + 1] = static_cast<u32>(safe_wait_address);
            words[body + 2] = static_cast<u32>(safe_wait_address >> 32);
        }

        if (opcode == 0x76 || opcode == 0x69 || opcode == 0x79 || opcode == 0x68) {
            // Register writes carry both raw user-data pointers and AMD's
            // 256-byte address units (shader/color base registers).
            for (u32 i = 1; i < count; ++i)
                PatchPointerWord(words[body + i], relocations);
        } else {
            // These packet layouts carry raw 32-bit address halves. Applying
            // the exact-address transform is safe for their non-address data.
            switch (opcode) {
            case 0x15: // DISPATCH_DIRECT has no address; leave dimensions intact.
            case 0x2a:
            case 0x2d:
            case 0x2f:
                break;
            default:
                for (u32 i = 0; i < count; ++i) {
                    const u32 translated = TranslateRawWord(words[body + i], relocations);
                    words[body + i] = translated;
                }
                break;
            }
        }
        offset += count + 1;
    }
}

std::vector<Relocation> MapCapture(const Capture& capture) {
    // The capture contains image, heap and direct ranges totalling more than
    // the stock 512 MiB flexible pool. The runner is offline-only, so reserve
    // a larger flexible backing before the first mapping.
    auto* memory = Memory::Instance();
    std::vector<Relocation> relocations;
    relocations.reserve(capture.ranges.size());
    // The Windows host may reserve the low PS4 system-managed range before the
    // emulator starts. Keep all replay mappings in a free, sub-4 GiB window so
    // the captured PM4 address halves remain easy to relocate.
    u64 next_mapping = 0x28000000;
    for (const auto& range : capture.ranges) {
        const u64 mapped_size = AlignUpGuest(range.size);
        LOG_INFO(Core, "ME1FRAME map guest={:#x}+{:#x} request={:#x}", range.guest, range.size,
                 next_mapping);
        void* mapped = nullptr;
        const auto result = memory->MapMemory(
            &mapped, next_mapping, mapped_size,
            MemoryProt::CpuReadWrite | MemoryProt::GpuReadWrite,
            MemoryMapFlags::NoFlags, VMAType::Flexible,
            "ME1FRAME", false);
        const u64 mapped_guest = reinterpret_cast<u64>(mapped);
        LOG_INFO(Core, "ME1FRAME map result={:#x} host={}", result, fmt::ptr(mapped));
        if (result != 0 || mapped == nullptr || mapped_guest >= 0x100000000ULL)
            throw std::runtime_error("failed to map ME1FRAME guest range");
        std::memcpy(mapped, capture.bytes.data() + range.file_offset,
                    static_cast<size_t>(range.size));
        if (mapped_size > range.size)
            std::memset(static_cast<u8*>(mapped) + range.size, 0,
                        static_cast<size_t>(mapped_size - range.size));
        relocations.push_back({range.guest, range.size, mapped_guest});
        next_mapping = AlignUpGuest(mapped_guest + mapped_size + 0x100000);
    }

    for (const auto& relocation : relocations) {
        const auto& range = *std::find_if(capture.ranges.begin(), capture.ranges.end(),
                                          [&](const Range& candidate) {
                                              return candidate.guest == relocation.guest;
                                          });
        PatchCapturedPointers(reinterpret_cast<u8*>(relocation.mapped), range.size,
                              relocations);
    }
    return relocations;
}

void SubmitCapture(const Capture& capture, const std::vector<Relocation>& relocations) {
    for (const auto& submit : capture.submits) {
        if (submit.dcb == 0 || submit.dcb_bytes == 0)
            continue;
        if ((submit.dcb_bytes & 3) != 0 || submit.dcb_bytes > std::numeric_limits<size_t>::max())
            throw std::runtime_error("invalid ME1FRAME DCB size");
        const u64 mapped_dcb = TranslateGuest(submit.dcb, relocations);
        auto* dcb = reinterpret_cast<u32*>(mapped_dcb);
        const size_t dwords = static_cast<size_t>(submit.dcb_bytes / sizeof(u32));
        const u64 safe_wait_address = mapped_dcb + AlignUpGuest(submit.dcb_bytes) + 0x100;
        *reinterpret_cast<u64*>(safe_wait_address) = 0;
        PatchDcb(dcb, dwords, relocations, safe_wait_address);
        size_t packet_offset = 0;
        size_t packet_index = 0;
        while (packet_offset < dwords) {
            size_t packet_words = 1;
            u32 opcode = 0xff;
            const u32 header = dcb[packet_offset];
            if ((header >> 30) == 3) {
                opcode = (header >> 8) & 0xff;
                packet_words = ((header >> 16) & 0x3fff) + 2;
            }
            if (packet_offset + packet_words > dwords)
                throw std::runtime_error("truncated relocated PM4 packet");
            LOG_INFO(Core, "ME1FRAME submit packet={} offset={:#x} words={} op={:#x}",
                     packet_index, packet_offset * sizeof(u32), packet_words, opcode);
            liverpool->SubmitGfx({dcb + packet_offset, packet_words}, {});
            liverpool->WaitGpuIdle();
            packet_offset += packet_words;
            ++packet_index;
        }
    }
    liverpool->WaitGpuIdle();
}

} // namespace

int RunMe1FrameCapture(const std::filesystem::path& path) {
    try {
        Capture capture(path);
        if (capture.submits.empty())
            throw std::runtime_error("ME1FRAME contains no submits");

        // Must be set before Presenter constructs the MemoryManager.
        EmulatorSettings.SetExtraFmemInMBytes(1024);
        Common::ElfInfo::Instance().InitializeForReplay("CUSA19500", "Mass Effect 1 - ME1FRAME");
        // Reserve the PS4 virtual address space before SDL/Vulkan load their
        // drivers; otherwise Windows may consume the low 0x400000 region.
        Memory::Instance();

        auto* controllers = Common::Singleton<Input::GameControllers>::Instance();
        auto window = std::make_unique<Frontend::WindowSDL>(1920, 1080, controllers,
                                                            "Mass Effect 1 - ME1FRAME replay");
        g_window = window.get();
        liverpool = std::make_unique<AmdGpu::Liverpool>();
        presenter = std::make_unique<Vulkan::Presenter>(*g_window, liverpool.get());
        const auto relocations = MapCapture(capture);

        LOG_INFO(Core, "ME1FRAME replay: ranges={}, submits={}", capture.ranges.size(),
                 capture.submits.size());
        SubmitCapture(capture, relocations);

        using namespace Libraries::VideoOut;
        BufferAttributeGroup group{
            .is_occupied = true,
            .attrib = {
                .pixel_format = PixelFormat::A2R10G10B10Bt2020Pq,
                .tiling_mode = TilingMode::Tile,
                .aspect_ratio = 0,
                .width = 1920,
                .height = 1080,
                .pitch_in_pixel = 1920,
                .option = 0,
                .reserved0 = 0,
                .reserved1 = 0,
            },
        };
        constexpr VAddr captured_color_buffer = 0xa520000;
        const VAddr color_buffer = TranslateGuest(captured_color_buffer, relocations);
        presenter->RegisterVideoOutSurface(group, color_buffer);
        if (auto* frame = presenter->PrepareFrame(group, color_buffer)) {
            presenter->Present(frame);
            LOG_INFO(Core, "ME1FRAME replay presented color buffer at {:#x}", color_buffer);
        } else {
            LOG_ERROR(Core, "ME1FRAME replay could not prepare a presenter frame");
        }

        // Keep the SDL/Vulkan presenter alive long enough for the first
        // present to reach the window. Close the window or wait five seconds.
        window->InitTimers();
        const auto deadline = std::chrono::steady_clock::now() + std::chrono::seconds(5);
        while (window->IsOpen() && std::chrono::steady_clock::now() < deadline)
            window->WaitEvent();

        presenter.reset();
        liverpool.reset();
        g_window = nullptr;
        window.reset();
        return 0;
    } catch (const std::exception& e) {
        LOG_ERROR(Core, "ME1FRAME replay failed: {}", e.what());
        presenter.reset();
        liverpool.reset();
        g_window = nullptr;
        return 1;
    }
}

} // namespace Core
