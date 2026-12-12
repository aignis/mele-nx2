// SPDX-FileCopyrightText: Copyright 2026 shadPS4 Emulator Project
// SPDX-License-Identifier: GPL-2.0-or-later
// Attribution: ported from shadPS4 PR #5582 (src/video_core/renderer_vulkan/vk_occlusion.cpp).

#if defined(T8_OCCL_UPSTREAM) && T8_OCCL_UPSTREAM
#include <algorithm>
#include <functional>

#include "common/logging/log.h"
#include "common/thread.h"
#include "video_core/renderer_vulkan/vk_instance.h"
#include "video_core/renderer_vulkan/vk_occlusion.h"
#include "video_core/renderer_vulkan/vk_scheduler.h"

namespace Vulkan {

namespace {

constexpr u32 NumQueries = 16384;
constexpr u64 WaitSliceNs = 5'000'000;
constexpr u64 ValidBit = 1ULL << 63;
constexpr u32 DumpStride = 16;
constexpr u32 ZpassIncrementDisable = 1;

} // namespace

OcclusionCounter::OcclusionCounter(const Instance& instance_, Scheduler& scheduler_, u32 num_dbs_)
    : instance{instance_}, scheduler{scheduler_}, num_dbs{num_dbs_} {
    if (!instance.IsHostQueryResetSupported() ||
        VULKAN_HPP_DEFAULT_DISPATCHER.vkResetQueryPool == nullptr) {
        std::fprintf(
            stderr,
            "[T8_OCCL_UPSTREAM] occlusion disabled (hostQueryReset=%d, vkResetQueryPool=%p)\n",
            static_cast<int>(instance.IsHostQueryResetSupported()),
            reinterpret_cast<const void*>(VULKAN_HPP_DEFAULT_DISPATCHER.vkResetQueryPool));
        return;
    }
    const vk::Device device = instance.GetDevice();
    auto [result, query_pool] = device.createQueryPoolUnique({
        .queryType = vk::QueryType::eOcclusion,
        .queryCount = NumQueries,
    });
    if (result != vk::Result::eSuccess) {
        std::fprintf(stderr, "[T8_OCCL_UPSTREAM] createQueryPoolUnique failed: %d\n",
                     static_cast<int>(result));
        return;
    }
    pool = std::move(query_pool);
    query_flags = {};
    device.resetQueryPool(*pool, 0, NumQueries);
    results.resize(NumQueries * 2);
    resolver = std::jthread(std::bind_front(&OcclusionCounter::ResolverThread, this));
}

OcclusionCounter::~OcclusionCounter() {
    if (resolver.joinable()) {
        resolver.request_stop();
        records_cv.notify_all();
        resolver.join();
    }
}

OcclusionCounter::DumpSlot& OcclusionCounter::SlotFor(VAddr address) {
    auto& slot = dump_slots[address];
    slot.address = address;
    return slot;
}

bool OcclusionCounter::Dump(VAddr address, u32 dbs, u32 stride) {
    if (!pool) {
        return false;
    }
    End();
    const auto now = std::chrono::steady_clock::now();
    const u64 cur_frame = frame_index.load(std::memory_order_acquire);
    stat_issued.fetch_add(1, std::memory_order_relaxed);
    {
        std::scoped_lock lk{mutex};
        if (auto it = dump_slots.find(address); it != dump_slots.end() && !it->second.resolved) {
            stat_reissued_unpublished.fetch_add(1, std::memory_order_relaxed);
        }
        const u64 id = next_dump_id++;
        pending_records.push_back({
            .address = address,
            .id = id,
            .query_end = query_write,
            .tick = 0,
            .num_dbs = dbs ? dbs : num_dbs,
            .stride = stride ? stride : DumpStride,
            .end_frame = cur_frame,
            .end_time = now,
        });
        SlotFor(address) = {
            .address = address,
            .id = id,
            .query_end = query_write,
        };

        if (dump_slots.size() > 8192) {
            std::erase_if(dump_slots, [&](const auto& pair) {
                return pair.second.resolved && (id - pair.second.id > 4096);
            });
        }
    }
    return true;
}

void OcclusionCounter::OnSubmit(u64 tick) {
    {
        std::scoped_lock lk{mutex};
        static u64 s_last_submit_tick = 0;
        if (tick < s_last_submit_tick) {
            tick = s_last_submit_tick;
        } else {
            s_last_submit_tick = tick;
        }
        if (pending_records.empty()) {
            return;
        }
        for (auto& record : pending_records) {
            record.tick = tick;
            records.push_back(record);
        }
        pending_records.clear();
    }
    records_cv.notify_one();
}

void OcclusionCounter::BeforeDraw(u32 db_count_control) {
    if (!pool) {
        return;
    }
    if (db_count_control & ZpassIncrementDisable) {
        End();
        return;
    }
    if (active) {
        return;
    }
    if (query_write - query_read.load(std::memory_order_acquire) >= NumQueries) {
        LOG_TRACE(Render_Vulkan, "Occlusion query pool exhausted ({}/{}), skipping query",
                  NumQueries, NumQueries);
        return;
    }
    scheduler.CommandBuffer().beginQuery(*pool, query_write % NumQueries, query_flags);
    active = true;
}

void OcclusionCounter::OnEndRendering() {
    End();
}

void OcclusionCounter::End() {
    if (!active) {
        return;
    }
    scheduler.CommandBuffer().endQuery(*pool, query_write % NumQueries);
    ++query_write;
    active = false;
}

u64* OcclusionCounter::Word(VAddr address, u32 db, u32 stride) const {
    if (address == 0) {
        return nullptr;
    }
    const VAddr word = address + static_cast<VAddr>(db) * stride;
    return reinterpret_cast<u64*>(word);
}

void OcclusionCounter::ResolverThread(std::stop_token stoken) {
    Common::SetCurrentThreadName("shadPS4:OcclusionResolver");
    std::vector<Record> batch;
    while (!stoken.stop_requested()) {
        {
            std::unique_lock lk{mutex};
            if (!records_cv.wait(lk, stoken, [this] { return !records.empty(); })) {
                return;
            }
            batch.swap(records);
            is_resolving = true;
        }
        for (const Record& record : batch) {
            if (!WaitTick(record.tick, stoken) || !Resolve(record, stoken)) {
                return;
            }
        }
        batch.clear();
        {
            std::unique_lock lk{mutex};
            is_resolving = false;
        }
    }
}

bool OcclusionCounter::WaitTick(u64 tick, std::stop_token stoken) {
    auto* sem = scheduler.GetMasterSemaphore();
    while (sem->Wait(tick, WaitSliceNs) == vk::Result::eTimeout) {
        if (stoken.stop_requested()) {
            return false;
        }
    }
    return true;
}

bool OcclusionCounter::Resolve(const Record& record, std::stop_token /*stoken*/) {
    const vk::Device device = instance.GetDevice();
    const u64 first = query_read.load(std::memory_order_relaxed);
    bool complete = true;
    for (u64 query = first; query < record.query_end;) {
        const u32 slot = static_cast<u32>(query % NumQueries);
        const u32 count =
            static_cast<u32>(std::min<u64>(record.query_end - query, NumQueries - slot));
        const vk::Result result = device.getQueryPoolResults(
            *pool, slot, count, count * 2 * sizeof(u64), results.data(), 2 * sizeof(u64),
            vk::QueryResultFlagBits::e64 | vk::QueryResultFlagBits::eWithAvailability |
                vk::QueryResultFlagBits::eWait);
        const bool read = result == vk::Result::eSuccess || result == vk::Result::eNotReady;
        for (u32 i = 0; i < count; ++i) {
            if (read && results[2 * i + 1] != 0) {
                total += results[2 * i];
            } else {
                complete = false;
                ++lost;
                stat_lost.fetch_add(1, std::memory_order_relaxed);
            }
        }
        query += count;
    }

    {
        std::scoped_lock lk{mutex};
        if (VULKAN_HPP_DEFAULT_DISPATCHER.vkResetQueryPool != nullptr) {
            for (u64 query = first; query < record.query_end;) {
                const u32 slot = static_cast<u32>(query % NumQueries);
                const u32 count =
                    static_cast<u32>(std::min<u64>(record.query_end - query, NumQueries - slot));
                device.resetQueryPool(*pool, slot, count);
                query += count;
            }
        }
        query_read.store(record.query_end, std::memory_order_release);
        DumpSlot& slot = SlotFor(record.address);
        if (slot.address == record.address && slot.id == record.id) {
            slot.total = total;
            slot.lost = lost;
            slot.resolved = true;
        }
    }

    if (!complete) {
        return true;
    }
    for (u32 db = 0; db < record.num_dbs; ++db) {
        if (u64* word = Word(record.address, db, record.stride)) {
            std::atomic_ref<u64>{*word}.store(ValidBit | (total + db) / record.num_dbs,
                                              std::memory_order_release);
        }
    }

    const u64 pub_frame = frame_index.load(std::memory_order_acquire);
    const u64 df = pub_frame >= record.end_frame ? (pub_frame - record.end_frame) : 0;
    if (df == 0) {
        stat_lat_f0.fetch_add(1, std::memory_order_relaxed);
    } else if (df == 1) {
        stat_lat_f1.fetch_add(1, std::memory_order_relaxed);
    } else if (df == 2) {
        stat_lat_f2.fetch_add(1, std::memory_order_relaxed);
    } else {
        stat_lat_f3p.fetch_add(1, std::memory_order_relaxed);
    }

    const auto elapsed = std::chrono::steady_clock::now() - record.end_time;
    const u64 ns = static_cast<u64>(
        std::max<s64>(0, std::chrono::duration_cast<std::chrono::nanoseconds>(elapsed).count()));
    stat_ns_sum.fetch_add(ns, std::memory_order_relaxed);
    u64 prev_max = stat_ns_max.load(std::memory_order_relaxed);
    while (ns > prev_max &&
           !stat_ns_max.compare_exchange_weak(prev_max, ns, std::memory_order_relaxed)) {}
    stat_published.fetch_add(1, std::memory_order_relaxed);
    return true;
}

void OcclusionCounter::OnFence() {
    if (!pool) {
        return;
    }
    End();
    {
        std::scoped_lock lk{mutex};
        if (pending_records.empty() && records.empty() && !is_resolving) {
            return;
        }
    }
    scheduler.Flush();
}

void OcclusionCounter::OnFrameBoundary() {
    frame_index.fetch_add(1, std::memory_order_release);
}

OcclusionCounter::Stats OcclusionCounter::TakeStats() {
    Stats s;
    s.issued = stat_issued.exchange(0, std::memory_order_relaxed);
    s.published = stat_published.exchange(0, std::memory_order_relaxed);
    s.lost = stat_lost.exchange(0, std::memory_order_relaxed);
    s.reissued_unpublished = stat_reissued_unpublished.exchange(0, std::memory_order_relaxed);
    s.lat_f0 = stat_lat_f0.exchange(0, std::memory_order_relaxed);
    s.lat_f1 = stat_lat_f1.exchange(0, std::memory_order_relaxed);
    s.lat_f2 = stat_lat_f2.exchange(0, std::memory_order_relaxed);
    s.lat_f3p = stat_lat_f3p.exchange(0, std::memory_order_relaxed);
    s.ns_end_to_publish_sum = stat_ns_sum.exchange(0, std::memory_order_relaxed);
    s.ns_end_to_publish_max = stat_ns_max.exchange(0, std::memory_order_relaxed);
    s.pool_ready = static_cast<bool>(pool);
    s.host_query_reset = instance.IsHostQueryResetSupported();
    s.has_reset_fn = VULKAN_HPP_DEFAULT_DISPATCHER.vkResetQueryPool != nullptr;
    return s;
}

} // namespace Vulkan
#endif
