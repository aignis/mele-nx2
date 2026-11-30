// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <cerrno>
#include <cstddef>
#include <cstdint>
#include <cstdio>

namespace Probe1382 {
inline constexpr uint64_t Block = 64ull << 20;
inline constexpr size_t Slots = 4096;

// A record is committed only after every byte and fsync have succeeded.
// The writer is injectable to exercise short writes, EINTR and failed fsync.
template<class IO> bool Durable(IO& io, const char* p, size_t size) {
    while (size) {
        auto n = io.Write(p, size);
        if (n < 0 && errno == EINTR) continue;
        if (n <= 0 || size_t(n) > size) return false;
        p += n; size -= size_t(n);
    }
    int rc;
    do { rc = io.Sync(); } while (rc < 0 && errno == EINTR);
    return rc == 0;
}

struct Result {
    uint64_t additional{}, recovered{};
    int first_error{}, repeat_error{};
    bool terminal_attempted{}, series_match{};
    bool durable{true}, first_failure{}, bounded{}, recovery{};
};

// Ops owns the fixed handle table and provides the real allocator, never a
// global enable/disable switch. Free must remain usable when logging fails.
template<class Ops> Result Run(Ops& ops, size_t limit = Slots) {
    Result r;
    size_t count = 0;
    if (limit > Slots) limit = Slots;
    auto record = [&](const char* phase, size_t i, int rc) {
        if (!r.durable) return false;
        r.durable = ops.Record(phase, i, rc, r);
        return r.durable;
    };
    if (!record("initial", 0, 0)) return r;
    for (; count < limit;) {
        if (!record("attempt", count, 0)) break;
        const int rc = ops.Allocate(count);
        if (rc) { r.first_error = rc; r.first_failure = true; }
        else { ++count; r.additional += Block; }
        if (!record("result", rc ? count : count - 1, rc) || rc) break;
    }
    r.bounded = count == limit && !r.first_failure;
    record("before_cleanup", count, r.first_error);
    for (size_t i = count; i; --i) ops.Free(i - 1);
    record("after_cleanup", 0, 0);

    // Reacquire the entire successful set, not just one block. This verifies
    // reusability of the measured capacity even if heap counters are estimates.
    size_t reuse = 0;
    while (r.durable && reuse < count) {
        if (!record("reuse_attempt", reuse, 0)) break;
        const int rc = ops.Allocate(reuse);
        r.repeat_error = rc;
        if (!rc) { ++reuse; r.recovered += Block; }
        if (!record("reuse_result", rc ? reuse : reuse - 1, rc) || rc) break;
    }
    bool terminal_matches = true;
    if (r.durable && reuse == count && r.first_failure) {
        if (record("reuse_terminal_attempt", reuse, 0)) {
            int rc = ops.Allocate(reuse);
            r.terminal_attempted = true; r.repeat_error = rc;
            terminal_matches = rc == r.first_error;
            if (!rc) { ++reuse; r.recovered += Block; }
            record("reuse_terminal_result", rc ? reuse : reuse - 1, rc);
        }
    }
    for (size_t i = reuse; i; --i) ops.Free(i - 1);
    r.series_match = terminal_matches && reuse == count && (!r.first_failure || r.terminal_attempted);
    r.recovery = r.durable && r.series_match && ops.Empty();
    record("summary", 0, r.first_error);
    return r;
}
} // namespace Probe1382
