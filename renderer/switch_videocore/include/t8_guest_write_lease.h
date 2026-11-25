// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <array>
#include <condition_variable>
#include <cstdint>
#include <cstdlib>
#include <mutex>
#include <stdexcept>
#include <utility>
#include "lift_vc_memory_lease.h"
namespace T8 {
// Fixed storage: no allocation per store, canonical interval order under mutex.
// Ownership is token-based rather than thread-bound: scheduler callbacks may
// retire a readback acquired on the command processor thread.
class GuestWriteLeaseTable {
    struct Slot {uint64_t token{},begin{},end{};};
    std::array<Slot,256> slots{};
    std::mutex mutex;
    std::condition_variable changed;
    uint64_t next=1;
    unsigned waiting=0;
public:
    uint64_t Acquire(uint64_t begin,uint64_t size) {
        if(!size || size>UINT64_MAX-begin)return 0;
        const auto end=begin+size;
        std::unique_lock lock(mutex);
        auto available=[&] {
            bool free=false;
            for(const auto& slot:slots) {
                if(!slot.token){free=true;continue;}
                if(begin<slot.end && slot.begin<end)return false;
            }
            return free;
        };
        if(!available()) {
            ++waiting;
            try {changed.wait(lock,available);}catch(...){--waiting;throw;}
            --waiting;
        }
        if(next==UINT64_MAX)std::abort(); // never wrap a live/retired token
        for(auto& slot:slots)if(!slot.token){slot={next++,begin,end};return slot.token;}
        std::abort();
    }
    void Release(uint64_t token) noexcept {
        std::scoped_lock lock(mutex);
        for(auto& slot:slots)if(token && slot.token==token){slot={};changed.notify_all();return;}
        std::abort(); // duplicate or foreign release is a contract violation
    }
    unsigned Waiting() {std::scoped_lock lock(mutex);return waiting;}
};
inline GuestWriteLeaseTable& GuestWriteLeases(){static GuestWriteLeaseTable table;return table;}
class GuestWriteLease {
    uint64_t token{};
public:
    GuestWriteLease(uint64_t address,uint64_t size):token(lift_vc_memory_write_acquire(address,size)) {
        if(!token)throw std::runtime_error("guest write lease acquisition failed");
    }
    ~GuestWriteLease(){if(token)lift_vc_memory_write_release(token);}
    GuestWriteLease(const GuestWriteLease&)=delete;
    GuestWriteLease& operator=(const GuestWriteLease&)=delete;
    GuestWriteLease(GuestWriteLease&& other) noexcept:token(std::exchange(other.token,0)){}
    GuestWriteLease& operator=(GuestWriteLease&& other) noexcept {
        if(this!=&other){if(token)lift_vc_memory_write_release(token);token=std::exchange(other.token,0);}return *this;
    }
};
}
