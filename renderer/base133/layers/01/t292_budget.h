#pragma once
#include <algorithm>
#include "t514_budget.h"
#include <array>
#include <cstdint>
#include <cstdio>
#include <functional>
#include <unordered_map>
#include <vk_mem_alloc.h>
#ifdef __SWITCH__
extern "C" size_t heapGetTotalSize(void);
#endif
#ifndef T292_BUFFER_GC
#define T292_BUFFER_GC 1
#endif
#ifndef T292_BUDGET_MIB
#define T292_BUDGET_MIB 0
#endif
extern "C" void t305_budget_register(uint64_t budget) __attribute__((weak));
extern "C" void t305_gc_record_evicted(uint64_t bytes) __attribute__((weak));
namespace T292 {
#ifdef T292_PC_BANK
inline std::function<void(bool)> bank;
inline bool bank_pending = false;
#endif
inline uint64_t Budget() {
    static const uint64_t result = [] {
#ifdef __SWITCH__
        const uint64_t heap = heapGetTotalSize();
#else
        const uint64_t heap = 8ull << 30;
#endif
        const uint64_t budget = T292_BUDGET_MIB ? uint64_t(T292_BUDGET_MIB) * 1024 * 1024
                                              : std::min<uint64_t>(heap / 4, 2ull << 30);
        std::fprintf(stderr, "T292_BUDGET heap=%llu soft=%llu vma_limit=%llu gc=%d\n",
                     (unsigned long long)heap, (unsigned long long)budget,
                     (unsigned long long)T514::Limit, T292_BUFFER_GC);
        if (t305_budget_register) t305_budget_register(budget);
        return budget;
    }();
    return result;
}
inline uint64_t BlockBytes(VmaAllocator allocator) {
    VmaTotalStatistics stats{};
    vmaCalculateStatistics(allocator, &stats);
    return stats.total.statistics.blockBytes;
}
// GPU thread only. Separate side table preserves the exact27 Buffer ABI.
inline std::unordered_map<const void*, uint64_t> last_use;
inline void Touch(const void* buffer, uint64_t tick) { last_use[buffer] = tick; }
inline bool Old(const void* buffer, uint64_t tick) {
    const auto it = last_use.find(buffer);
    return it != last_use.end() && it->second < tick;
}
inline void RecordEvicted(uint64_t bytes) {
    if (bytes && t305_gc_record_evicted) t305_gc_record_evicted(bytes);
}
}

// T4109 GC eviction telemetry (off by default; config.json enables it only for
// texture_cache.cpp.o in the VRAM candidate). The macro expands to nothing when
// T292_GC_TRACE is 0, so the default object keeps the exact fix-only code.
#ifndef T292_GC_TRACE
#define T292_GC_TRACE 0
#endif
#if T292_GC_TRACE
#define T292_GC_EVICT(id_, img_, dl_, lvl_, total_, host_, logical_, vma_) \
    ([&] { \
        std::fprintf(stderr, "T292_EVICT id=%u fmt=%s %ux%u bytes=%u dl=%d lvl=%s total=%llu host=%llu logical=%llu vma=%llu\n", \
                     (id_).index, vk::to_string((img_).info.pixel_format).c_str(), \
                     static_cast<unsigned>((img_).info.size.width), \
                     static_cast<unsigned>((img_).info.size.height), \
                     static_cast<unsigned>((img_).info.guest_size), \
                     (dl_) ? 1 : 0, (lvl_), \
                     static_cast<unsigned long long>(total_), \
                     static_cast<unsigned long long>(host_), \
                     static_cast<unsigned long long>(logical_), \
                     static_cast<unsigned long long>(vma_)); \
    }())
#else
#define T292_GC_EVICT(id_, img_, dl_, lvl_, total_, host_, logical_, vma_) ((void)0)
#endif
