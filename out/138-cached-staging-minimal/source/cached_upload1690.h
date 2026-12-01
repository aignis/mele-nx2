#pragma once
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <mutex>
#ifdef __SWITCH__
#include "lift_session.h"
#endif

// T1717 (138 minimal): cached staging upload enabled by default, no flag file read.
// Does not change A/B, snapshots, downloads, scanner, backend, overlay, runtime or driver internals.
namespace CachedUpload1690 {
inline std::once_flag freeze_once;
inline constexpr bool enabled = true;
inline FILE* journal{};
inline std::mutex log_mutex;

inline void Record(const char* event, uint32_t type, uint32_t flags, int result = 0) {
    std::lock_guard lock(log_mutex);
    std::fprintf(stderr, "CACHED_UPLOAD1690 enabled=%u event=%s memory_type=%u flags=0x%x result=%d\n",
                 static_cast<unsigned>(enabled), event, type, flags, result);
    if (journal) {
        std::fprintf(journal, "CACHED_UPLOAD1690 enabled=%u event=%s memory_type=%u flags=0x%x result=%d\n",
                     static_cast<unsigned>(enabled), event, type, flags, result);
        std::fflush(journal);
    }
}

inline void Freeze() {
    std::call_once(freeze_once, [&] {
#ifdef __SWITCH__
        char p[1024];
        if (lift_session_path(p, sizeof(p), "cached-upload1690.log")) journal = std::fopen(p, "wb");
#endif
        Record("frozen_on_default", UINT32_MAX, 0);
    });
}

// All Vulkan nonCoherentAtomSize/minAlignment values are powers of two.
inline uint64_t Alignment(uint64_t requested, uint64_t atom) { return std::max(requested, atom); }
inline uint64_t Padded(uint64_t size, uint64_t atom) { return (size + atom - 1) & ~(atom - 1); }
inline bool Use(bool has_scanner) { return enabled && has_scanner; }
inline constexpr uint64_t RingBytes = 16ull * 1024 * 1024;
}
