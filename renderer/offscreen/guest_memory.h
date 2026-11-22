#pragma once
// Bounded range predicate reused from me1_replay Capture::read and shadPS4 framecap Capture::Read.
// shadPS4 Emulator Project, GPL-2.0-or-later, https://github.com/shadps4-emu/shadPS4 (local fork).
#include <cstdint>
#include <cstring>
#include <limits>
#include <memory>
#include <span>
#include <stdexcept>
#include <vector>
namespace Me1 {
class GuestMemory {
    struct Range {
        uint64_t guest;
        std::shared_ptr<std::vector<uint8_t>> backing;
    };
    std::vector<Range> ranges;

  public:
    void Map(uint64_t guest, std::shared_ptr<std::vector<uint8_t>> backing) {
        if (!backing || backing->empty() || backing->size() > UINT64_MAX - guest)
            throw std::runtime_error("invalid guest mapping");
        for (const auto &r : ranges)
            if (guest < r.guest + r.backing->size() && r.guest < guest + backing->size())
                throw std::runtime_error("overlapping guest mapping");
        ranges.push_back({guest, std::move(backing)});
    }
    std::span<uint8_t> Translate(uint64_t guest, uint64_t size) const {
        if (!size || size > SIZE_MAX || size > UINT64_MAX - guest)
            throw std::runtime_error("invalid guest range");
        for (const auto &r : ranges)
            if (guest >= r.guest && size <= r.backing->size() &&
                guest - r.guest <= r.backing->size() - size)
                return {r.backing->data() + size_t(guest - r.guest), size_t(size)};
        throw std::runtime_error("unmapped guest range");
    }
    bool Read(uint64_t guest, void *dst, uint64_t size) const {
        try {
            auto b = Translate(guest, size);
            std::memcpy(dst, b.data(), b.size());
            return true;
        } catch (const std::runtime_error &) {
            return false;
        }
    }
    bool Write(uint64_t guest, const void *src, uint64_t size) {
        try {
            auto b = Translate(guest, size);
            std::memcpy(b.data(), src, b.size());
            return true;
        } catch (const std::runtime_error &) {
            return false;
        }
    }
    static bool ReadGuest(void *context, uint64_t guest, void *dst, uint64_t size) {
        return static_cast<GuestMemory *>(context)->Read(guest, dst, size);
    }
};
} // namespace Me1
