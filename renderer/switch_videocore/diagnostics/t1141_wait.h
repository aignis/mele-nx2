#pragma once
#include <atomic>
#include <cstdint>
#include <cstdio>
#include <cstdlib>

namespace T1141 {
enum Phase : unsigned { Previous = 1, Preparation, Dispatch };
inline const char* Name(Phase p) {
    return p == Previous ? "previous" : p == Preparation ? "preparation" : "dispatch";
}
// Single recording owner. The fatal reader can sample each complete fact atomically.
inline uint32_t ordinal{};
inline std::atomic<uint64_t> last_result{}, durable_success{};
static_assert(decltype(last_result)::is_always_lock_free);
inline uint32_t Next() {
    if (ordinal == 0x3fffffff) std::abort();
    return ++ordinal;
}
template<class Write, class Submit, class Wait, class Fatal>
void Drain(uint32_t id, Phase phase, Write write, Submit submit, Wait wait, Fatal fatal) {
    auto record = [&](const char* event, uint64_t tick, bool returned, int32_t result) {
        char line[176];
        const int n = std::snprintf(line, sizeof line,
            "T1141_CPU ordinal=%u phase=%s event=%s tick=%llu result_available=%d result=%d\n",
            id, Name(phase), event, (unsigned long long)tick, int(returned), result);
        if (n <= 0 || size_t(n) >= sizeof line || !write(line, size_t(n))) {
            fatal("T1141 journal", -1);
            std::abort();
        }
    };
    record("submit_enter", 0, false, 0);
    const uint64_t tick = submit();
    record("wait_enter", tick, false, 0);
    const int32_t result = wait(tick);
    const uint64_t key = (uint64_t(id) << 2) | phase;
    last_result.store((key << 32) | uint32_t(result), std::memory_order_release);
    record("returned", tick, true, result);
    if (result != 0) {
        fatal("vkWaitSemaphores", result);
        std::abort();
    }
    durable_success.store(key, std::memory_order_release);
}
}
