#pragma once
#include <atomic>
#include <cstdint>

namespace T1125 {
constexpr uint64_t Target = 0xd0b46c74;
enum Phase : uint64_t { Idle, DrainPrevious, RecordTarget, DrainTarget };
inline std::atomic<uint64_t> progress{0};
static_assert(decltype(progress)::is_always_lock_free);

inline const char* Name(uint64_t packed) {
    constexpr const char* names[]{"idle", "drain_previous", "record_target", "drain_target"};
    return names[packed & 3];
}

// One recording owner (the armed breadcrumb scheduler). The fatal reader takes
// a single atomic snapshot. Publish before calling anything that can fail.
template<class Wait, class Record>
void Dispatch(bool isolate, Wait wait, Record record) {
    if (!isolate) {
        record();
        return;
    }
    const uint64_t ordinal = (progress.load(std::memory_order_relaxed) & ~uint64_t{3}) + 4;
    progress.store(ordinal | DrainPrevious, std::memory_order_release);
    wait();
    progress.store(ordinal | RecordTarget, std::memory_order_release);
    record();
    progress.store(ordinal | DrainTarget, std::memory_order_release);
    wait();
    progress.store(ordinal | Idle, std::memory_order_release);
}
}
