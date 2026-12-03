// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <atomic>
#include <array>
#include <cstdint>
#ifndef R3_TIMING
#define R3_TIMING 1
#endif
namespace Vulkan::R3 {
// Counters are cumulative. Class 1 is an indirect invocation, not a subdraw count.
inline std::array<std::atomic<uint64_t>,4> calls{}, wall_ns{}, bind_calls{}, bind_ns{}, emitted{}, object_ns{};
inline std::atomic<uint64_t> live_plans{}, plan_bytes{}, frames{}, cp_cpu_ns{}, cp_valid_frames{};
inline thread_local unsigned object_class{};
template<class Clock> struct ObjectScope {
    unsigned old=object_class, kind; Clock clock; uint64_t start{}; bool emitted_command{};
    ObjectScope(unsigned k, Clock c):kind(k),clock(c) { object_class=k; if constexpr(R3_TIMING) start=clock(); }
    void Emitted() { emitted_command=true; }
    ~ObjectScope(){if constexpr(R3_TIMING){const auto elapsed=clock()-start;
        wall_ns[kind].fetch_add(elapsed,std::memory_order_relaxed);calls[kind].fetch_add(1,std::memory_order_relaxed);
        if(emitted_command){object_ns[kind].fetch_add(elapsed,std::memory_order_relaxed);emitted[kind].fetch_add(1,std::memory_order_relaxed);}
    }object_class=old;}
};
template<class Clock> struct BindScope {
    Clock clock; uint64_t start{}; unsigned kind=object_class;
    explicit BindScope(Clock c):clock(c){if constexpr(R3_TIMING) start=clock();}
    ~BindScope(){if constexpr(R3_TIMING){bind_ns[kind].fetch_add(clock()-start,std::memory_order_relaxed);bind_calls[kind].fetch_add(1,std::memory_order_relaxed);}}
};
} // namespace Vulkan::R3
