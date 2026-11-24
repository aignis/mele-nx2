#include <array>
#include <cassert>
#include <cstring>
#include <functional>
#include <vector>

#include "video_core/buffer_cache/t8_gc_readback_callback.h"

struct Copy { u64 srcOffset, dstOffset, size; };

static std::function<void()> BuildCallback(std::array<u8, 32>& guest,
                                           const std::array<u8, 32>& staging,
                                           bool& unmarked, u64& bytes, size_t& ranges) {
    std::vector<Copy> copies{{4, 64, 5}, {16, 72, 7}};
    return T8Gc::MakeDeferredReadback(
        std::move(copies), 0x1000, 64, staging.data(), 0x1004, 20,
        [&](VAddr address, const u8* source, u64 size) {
            std::memcpy(guest.data() + address - 0x1000, source, size);
        },
        [&](VAddr address, u64 size) {
            assert(address == 0x1004 && size == 20);
            unmarked = true;
        },
        [&](u64 copied, size_t count) { bytes = copied; ranges = count; });
}

int main() {
    std::array<u8, 32> guest{};
    std::array<u8, 32> staging{};
    for (u8 i = 0; i < staging.size(); ++i) staging[i] = static_cast<u8>(0xa0 + i);
    bool unmarked = false;
    u64 bytes = 0;
    size_t ranges = 0;
    auto callback = BuildCallback(guest, staging, unmarked, bytes, ranges);
    callback();
    assert(!std::memcmp(guest.data() + 4, staging.data(), 5));
    assert(!std::memcmp(guest.data() + 16, staging.data() + 8, 7));
    assert(unmarked && bytes == 12 && ranges == 2);
}
