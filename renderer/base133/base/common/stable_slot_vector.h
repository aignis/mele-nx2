// SPDX-FileCopyrightText: Copyright 2026 shadPS4 Emulator Project
// SPDX-License-Identifier: GPL-2.0-or-later

#pragma once

#include <algorithm>
#include <cstddef>
#include <cstdlib>
#include <limits>
#include <numeric>
#include <utility>
#include <vector>

#include "common/slot_vector.h"
#include <memory>
#include <new>
#include "common/assert.h"
#include "common/types.h"

namespace Common {

template <class T>
class StableSlotVector {
    static constexpr std::size_t CHUNK_SIZE = 2 * 1024 * 1024;
    static_assert(sizeof(T) <= CHUNK_SIZE);

public:
    StableSlotVector() = delete;
    explicit StableSlotVector(u32 max_entries) {
        Create(max_entries);
    }

    ~StableSlotVector() noexcept {
        Destroy();
    }

    StableSlotVector(const StableSlotVector&) = delete;
    StableSlotVector& operator=(const StableSlotVector&) = delete;
    StableSlotVector(StableSlotVector&&) = delete;
    StableSlotVector& operator=(StableSlotVector&&) = delete;

    [[nodiscard]] T& operator[](SlotId id) noexcept {
        ValidateIndex(id);
        return values[id.index];
    }

    [[nodiscard]] const T& operator[](SlotId id) const noexcept {
        ValidateIndex(id);
        return values[id.index];
    }

    void ResizeDestructive(u32 max_entries) {
        Destroy();
        Create(max_entries);
    }

    bool IsAllocated(SlotId id) const noexcept {
        return id.index < capacity && ReadStorageBit(id.index);
    }

    template <typename... Args>
    SlotId Insert(Args&&... args) noexcept {
        const u32 index = FreeValueIndex();
        new (&values[index]) T(std::forward<Args>(args)...);
        SetStorageBit(index);
        high_water = std::max(high_water, static_cast<u32>(Size()));
        return SlotId{index};
    }

    void Erase(SlotId id) noexcept {
        ValidateIndex(id);
        values[id.index].~T();
        free_list.push_back(id.index);
        ResetStorageBit(id.index);
    }

    SlotId GetSlotId(const T& value) {
        const u32 index = std::addressof(value) - values;
        return SlotId{index};
    }

    u32 HighWater() const noexcept { return high_water; }
    u32 Limit() const noexcept { return max_entries_limit; }

    std::size_t AllocatedBytes() const noexcept {
        return sizeof(*this) + (values ? (small_vector ? u64(max_entries_limit) * sizeof(T) : u64(max_chunks) * CHUNK_SIZE) : 0)
            + stored_bitset.capacity() * sizeof(u64) + free_list.capacity() * sizeof(u32);
    }

    std::size_t Size() const noexcept {
        return capacity - free_list.size();
    }

private:
    // Port of shadPS4 8e23388 SlotVector. Switch has no upstream host VM backend:
    // reserve the bounded backing from the existing heap once; chunks only expose
    // slots in that backing. No remap, relocation, SVC or guest VA reservation.
    // Maximum backing is 64 MiB per opted-in pool, plus bitset/free-list metadata.
    static void* ReserveMemoryPages(std::size_t size) noexcept {
        void* base = std::calloc(1, size);
        ASSERT_MSG(base, "Stable slot allocation failed");
        return base;
    }
    static void CommitMemoryPages(void*, std::size_t) noexcept {}
    static void ReleaseMemoryPages(void* base, std::size_t) noexcept { std::free(base); }

    void SetStorageBit(u32 index) noexcept {
        stored_bitset[index / 64] |= u64(1) << (index % 64);
    }

    void ResetStorageBit(u32 index) noexcept {
        stored_bitset[index / 64] &= ~(u64(1) << (index % 64));
    }

    bool ReadStorageBit(u32 index) const noexcept {
        return ((stored_bitset[index / 64] >> (index % 64)) & 1) != 0;
    }

    void ValidateIndex([[maybe_unused]] SlotId id) const noexcept {
        DEBUG_ASSERT(id);
        DEBUG_ASSERT(id.index < capacity);
        DEBUG_ASSERT(id.index / 64 < stored_bitset.size());
        DEBUG_ASSERT(((stored_bitset[id.index / 64] >> (id.index % 64)) & 1) != 0);
    }

    [[nodiscard]] u32 FreeValueIndex() noexcept {
        if (!values) {
            AllocateBacking();
        }
        if (free_list.empty()) {
            AddChunk();
        }
        const u32 free_index = free_list.back();
        free_list.pop_back();
        return free_index;
    }

    void AddChunk() noexcept {
        ASSERT_MSG(!small_vector && num_chunks < max_chunks, "Run out of space");
        auto* const chunk_address = reinterpret_cast<u8*>(values) + num_chunks * CHUNK_SIZE;
        CommitMemoryPages(chunk_address, CHUNK_SIZE);
        ++num_chunks;
        const u32 new_capacity = std::min(max_entries_limit, u32(num_chunks * CHUNK_SIZE / sizeof(T)));
        const u32 new_entries = new_capacity - capacity;
        stored_bitset.resize((new_capacity + 63) / 64);
        for (u32 i = new_entries; i-- > 0;) {
            free_list.push_back(capacity + i);
        }
        capacity = new_capacity;
    }

    void Create(u32 max_entries) {
        max_entries_limit = max_entries;
        const u64 max_bytes = u64(max_entries) * sizeof(T);
        const u64 reserved_bytes = ((max_bytes + CHUNK_SIZE - 1) / CHUNK_SIZE) * CHUNK_SIZE;
        ASSERT_MSG(max_entries && reserved_bytes <= 64 * 1024 * 1024, "Stable slot budget exceeded");
        max_chunks = reserved_bytes / CHUNK_SIZE;
        small_vector = max_bytes <= CHUNK_SIZE;
    }

    void AllocateBacking() {
        // First insertion pays the backing and bounded metadata costs. Never grow
        // these allocations: intrusive links require stable object addresses.
        free_list.reserve(max_entries_limit);
        stored_bitset.reserve((max_entries_limit + 63) / 64);
        const u32 max_entries = max_entries_limit;
        const u64 reserved_bytes = u64(max_chunks) * CHUNK_SIZE;
        if (small_vector) {
            capacity = max_entries;
            values = static_cast<T*>(std::calloc(capacity, sizeof(T)));
            ASSERT_MSG(values, "Stable slot allocation failed");
            stored_bitset.resize((capacity + 63) / 64);
            free_list.resize(capacity);
            std::iota(free_list.rbegin(), free_list.rend(), 0u);
        } else {
            values = static_cast<T*>(ReserveMemoryPages(reserved_bytes));
        }
    }

    void Destroy() {
        std::size_t index = 0;
        for (u64 bits : stored_bitset) {
            for (std::size_t bit = 0; bits; ++bit, bits >>= 1) {
                if ((bits & 1) != 0) {
                    values[index + bit].~T();
                }
            }
            index += 64;
        }
        if (values) {
            if (small_vector) {
                std::free(values);
            } else {
                ReleaseMemoryPages(values, max_chunks * CHUNK_SIZE);
            }
            values = nullptr;
        }

        stored_bitset.clear();
        free_list.clear();
        max_chunks = 0;
        num_chunks = 0;
        capacity = 0;
        small_vector = false;
    }

    T* values{};
    std::vector<u64> stored_bitset;
    std::vector<u32> free_list;
    u32 high_water{};
    u32 max_entries_limit{};
    u32 max_chunks{};
    u32 num_chunks{};
    u32 capacity{};
    bool small_vector{};
};

} // namespace Common
