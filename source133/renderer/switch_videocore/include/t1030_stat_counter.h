#pragma once
#include <atomic>
#include <cstdint>
#include "lift_instrumentation.h"
namespace T1030 {
struct Counter : std::atomic<uint64_t> {
 using std::atomic<uint64_t>::atomic;
 using std::atomic<uint64_t>::operator=;
 uint64_t fetch_add(uint64_t n,std::memory_order order=std::memory_order_seq_cst) noexcept {
  return lift_instrumentation_full()?std::atomic<uint64_t>::fetch_add(n,order):0;
 }
 uint64_t operator++(int) noexcept {return fetch_add(1);}
 uint64_t operator++() noexcept {return fetch_add(1)+1;}
 uint64_t operator+=(uint64_t n) noexcept {return fetch_add(n)+n;}
};
static_assert(sizeof(Counter)==sizeof(std::atomic<uint64_t>));
}
