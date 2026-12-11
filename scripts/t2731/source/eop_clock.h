// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <cstdint>
#include <array>
#include <stdexcept>
namespace T2720 {
// One GPU queue/epoch. Consume in recording order, never in callback arrival order.
struct Clock {
    uint64_t previous{}, accumulated{};
    bool started{};
    uint64_t Convert(uint64_t raw, unsigned bits, double period_ns) {
        const uint64_t mask = bits >= 64 ? ~uint64_t{} : (uint64_t{1} << bits) - 1;
        raw &= mask;
        if (!started) { previous = raw; accumulated = 0; started = true; }
        else { accumulated += (raw - previous) & mask; previous = raw; }
        return static_cast<uint64_t>(static_cast<long double>(accumulated) * period_ns * 4 / 5);
    }
};
// Called only after the priority worker has completed the submission ticket.
template<class Stop, class Ready, class Publish, class Pause>
bool Await(Stop stop, Ready&& ready, Publish&& publish, Pause&& pause) {
    while (!stop.stop_requested() && !ready()) pause();
    if (stop.stop_requested()) return false;
    publish(); return true;
}
template<unsigned N> struct Ring {
    struct Slot { uint64_t ticket{}, generation{}, destination{}, epoch{}; bool used{}; };
    std::array<Slot,N> slots{};
    unsigned Reserve(uint64_t ticket, uint64_t destination, uint64_t epoch) {
        for (unsigned i=0;i<N;++i) if (!slots[i].used) {
            auto& s=slots[i]; s.used=true;s.ticket=ticket;s.destination=destination;s.epoch=epoch;++s.generation;
            return i;
        }
        throw std::runtime_error("T2720 EOP timestamp ring exhausted");
    }
    void Check(unsigned i,uint64_t generation,uint64_t epoch) const {
        const auto& s=slots.at(i);
        if (!s.used || s.generation!=generation || s.epoch!=epoch)
            throw std::runtime_error("T2720 stale EOP timestamp slot");
    }
    void Release(unsigned i) { slots.at(i).used=false; }
};
}
