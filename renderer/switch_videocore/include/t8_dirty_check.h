// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <algorithm>
#include <array>
#include <atomic>
#include <cstddef>
#include <cstdint>
#include <memory>
#include <mutex>
#include <unordered_map>
#include <utility>
#ifndef XXH_INLINE_ALL
#define XXH_INLINE_ALL
#endif
#include <xxhash.h>

namespace T8 {

// Monotonic per-submit epoch (starts at 1, skips 0 on wraparound).
inline std::atomic<std::uint32_t> g_vc_epoch{1};

inline std::uint32_t SubmitEpoch() noexcept {
    return g_vc_epoch.load(std::memory_order_acquire);
}

inline std::uint32_t NextSubmitEpoch() noexcept {
    std::uint32_t cur = g_vc_epoch.load(std::memory_order_relaxed);
    std::uint32_t next;
    do {
        next = (cur == 0xffffffffu) ? 1u : (cur + 1u);
    } while (!g_vc_epoch.compare_exchange_weak(cur, next, std::memory_order_release,
                                                std::memory_order_relaxed));
    return next;
}

// Per-16 KiB page XXH3 dirty tracker for guest CPU writes without page-fault watchers.
class BufferDirtyTracker {
public:
    static constexpr std::uint64_t PAGE_BITS = 14;
    static constexpr std::uint64_t PAGE_SIZE = 1ULL << PAGE_BITS;
    static constexpr std::uint64_t CHUNK_BITS = 10;
    static constexpr std::size_t CHUNK_PAGES = 1ULL << CHUNK_BITS;
    static constexpr std::size_t MAX_CHUNKS = 256; // 256 * 1024 * 16 KiB = 4 GiB

    struct PageEntry {
        std::uint64_t hash = 0;
        std::uint32_t last_epoch = 0;
    };

    template <class IsGpuModFn, class MarkCpuDirtyFn, class UnmarkGpuModFn, class GuestSpanFn>
    void CheckRange(std::uint64_t addr, std::uint64_t size, std::uint32_t epoch,
                    IsGpuModFn&& is_gpu_modified, MarkCpuDirtyFn&& mark_cpu_dirty,
                    UnmarkGpuModFn&& unmark_gpu_modified, GuestSpanFn&& get_guest_span) {
        if (!size || !epoch) {
            return;
        }
        const std::uint64_t end = (addr <= UINT64_MAX - size) ? (addr + size) : UINT64_MAX;
        const std::uint64_t first_page = addr >> PAGE_BITS;
        const std::uint64_t last_page = (end - 1) >> PAGE_BITS;
        std::scoped_lock lock(mutex_);
        for (std::uint64_t page = first_page; page <= last_page; ++page) {
            PageEntry* entry = GetOrCreate(page);
            if (!entry || entry->last_epoch == epoch) {
                continue;
            }
            const std::uint64_t page_addr = page << PAGE_BITS;
            const auto [ptr, len] = get_guest_span(page_addr, PAGE_SIZE);
            if (!ptr || !len) {
                continue;
            }
            const std::uint64_t h = XXH3_64bits(ptr, len);
            const bool had_snapshot = (entry->last_epoch != 0);
            const bool changed = had_snapshot && (h != entry->hash);
            entry->hash = h;
            entry->last_epoch = epoch;
            if (changed) {
                if (is_gpu_modified(page_addr, len)) {
                    // Guest mutated CPU memory in a later epoch after GPU write snapshot.
                    unmark_gpu_modified(page_addr, len);
                }
                mark_cpu_dirty(page_addr, len);
            }
        }
    }

    template <class GuestSpanFn>
    void SnapshotGpuModified(std::uint64_t addr, std::uint64_t size, std::uint32_t epoch,
                             GuestSpanFn&& get_guest_span) {
        if (!size || !epoch) {
            return;
        }
        const std::uint64_t end = (addr <= UINT64_MAX - size) ? (addr + size) : UINT64_MAX;
        const std::uint64_t first_page = addr >> PAGE_BITS;
        const std::uint64_t last_page = (end - 1) >> PAGE_BITS;
        std::scoped_lock lock(mutex_);
        for (std::uint64_t page = first_page; page <= last_page; ++page) {
            PageEntry* entry = GetOrCreate(page);
            if (!entry) {
                continue;
            }
            const std::uint64_t page_addr = page << PAGE_BITS;
            const auto [ptr, len] = get_guest_span(page_addr, PAGE_SIZE);
            if (!ptr || !len) {
                continue;
            }
            entry->hash = XXH3_64bits(ptr, len);
            entry->last_epoch = epoch;
        }
    }

    void Reset() {
        std::scoped_lock lock(mutex_);
        for (auto& chunk : chunks_) {
            chunk.reset();
        }
    }

private:
    PageEntry* GetOrCreate(std::uint64_t page) {
        const std::size_t chunk_idx = static_cast<std::size_t>(page >> CHUNK_BITS);
        if (chunk_idx >= MAX_CHUNKS) {
            return nullptr;
        }
        auto& chunk = chunks_[chunk_idx];
        if (!chunk) {
            chunk = std::make_unique<std::array<PageEntry, CHUNK_PAGES>>();
        }
        return &(*chunk)[static_cast<std::size_t>(page & (CHUNK_PAGES - 1))];
    }

    std::mutex mutex_;
    std::array<std::unique_ptr<std::array<PageEntry, CHUNK_PAGES>>, MAX_CHUNKS> chunks_{};
};

class ImageDirtyTracker {
public:
    static constexpr std::uint64_t MAX_CHECK_BYTES = 1ULL << 20; // 1 MiB

    bool ShouldRecheck(std::uint64_t image_uid, std::uint32_t epoch) {
        if (!epoch) {
            return false;
        }
        auto& last = epochs_[image_uid];
        if (last == epoch) {
            return false;
        }
        last = epoch;
        return true;
    }

    void MarkChecked(std::uint64_t image_uid, std::uint32_t epoch) {
        if (epoch) {
            epochs_[image_uid] = epoch;
        }
    }

    void Erase(std::uint64_t image_uid) {
        epochs_.erase(image_uid);
    }

    void Reset() {
        epochs_.clear();
    }

private:
    std::unordered_map<std::uint64_t, std::uint32_t> epochs_;
};

} // namespace T8
