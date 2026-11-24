// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <array>
#include <cstdlib>
#include <cstdint>
namespace T8 {
inline bool AsyncSubmitEnabled() {
    static const bool enabled = [] { const char* value = std::getenv("T27_ASYNC_SUBMIT");
        return value && value[0] == '1' && value[1] == 0; }();
    return enabled;
}
// Only GPU timeline tickets are retained here; Liverpool owns its existing CP queue.
// Admission waits instead of dropping or reordering a submission.
class SubmitWindow {
public:
    static constexpr unsigned Capacity = 2;
    template<class Wait> void Admit(Wait&& wait) {
        if (count == Capacity) { wait(ticks[head]); head = (head + 1) % Capacity; --count; }
    }
    void Commit(uint64_t tick) { ticks[(head + count) % Capacity] = tick; ++count; }
    void Clear() noexcept { head = count = 0; }
    unsigned Size() const noexcept { return count; }
private:
    std::array<uint64_t, Capacity> ticks{};
    unsigned head{}, count{};
};
}
