// SPDX-License-Identifier: MIT
#pragma once
#include "t3157_accounting.h"
#include <array>
#include <atomic>
#include <cstdint>
#include <cstdio>

#define T3810_NOINST __attribute__((no_instrument_function))

extern "C" {
void r0fn_configure(unsigned enabled) noexcept T3810_NOINST;
void r0fn_begin(const char* path) noexcept T3810_NOINST;
void r0fn_end() noexcept T3810_NOINST;
int r0fn_closed_ok() noexcept T3810_NOINST;
uint64_t r0fn_scope_enter(unsigned kind) noexcept T3810_NOINST;
void r0fn_scope_exit(uint64_t token) noexcept T3810_NOINST;
uint64_t r0fn_pause() noexcept T3810_NOINST;
void r0fn_resume(uint64_t token) noexcept T3810_NOINST;
void __cyg_profile_func_enter(void* this_fn, void* call_site) noexcept T3810_NOINST;
void __cyg_profile_func_exit(void* this_fn, void* call_site) noexcept T3810_NOINST;
}

namespace T3810 {

/// RAII scope guard for explicit waits (WaitRegMem, SchedulerWait, QueueFlush) and Driver cost.
struct Scope {
  uint64_t token{};
  T3810_NOINST explicit Scope(unsigned kind) noexcept : token(r0fn_scope_enter(kind)) {}
  T3810_NOINST ~Scope() noexcept { if (token) r0fn_scope_exit(token); }
  Scope(const Scope&) = delete;
  Scope& operator=(const Scope&) = delete;
};

/// Per-function exclusive accounting separated into self work, explicit waits, and driver cost.
struct FnRow {
  uintptr_t addr{};
  uint64_t calls{};
  T3157::Bin self{};
  T3157::Bin wait{};
  T3157::Bin driver{};
};

/// Bounded, allocation-free C++ function profiler backed by T3157::Ledger.
template <unsigned FnCapacity = 4096, unsigned StackCapacity = 256, unsigned ScopeCapacity = 64, unsigned IdCapacity = 1024>
struct FnProfiler {
  static_assert((FnCapacity & (FnCapacity - 1)) == 0, "FnCapacity must be a power of 2");

  struct StackFrame {
    uintptr_t addr{};
    unsigned fn_idx{};
  };

  struct ScopeFrame {
    uint64_t token{};
    unsigned prev_kind{};
    unsigned kind{};
  };

  T3157::Ledger<IdCapacity> ledger{};
  std::array<FnRow, FnCapacity> table{};
  FnRow overflow_fn{};
  FnRow unattributed{};
  std::array<StackFrame, StackCapacity> stack{};
  std::array<ScopeFrame, ScopeCapacity> scopes{};
  std::array<std::atomic<uint64_t>, 32> foreign_handles{};
  std::array<std::atomic<uint64_t>, 32> foreign_counts{};

  std::atomic<bool> configured{false};
  std::atomic<bool> enabled{false};
  std::atomic<bool> closed_ok{false};
  std::atomic<uint64_t> owner{0};
  std::atomic<uint64_t> foreign_calls{0};
  std::atomic<uint64_t> foreign_untracked{0};

  unsigned fn_count{};
  unsigned stack_depth{};
  unsigned scope_depth{};
  unsigned active_kind{T3157::Rest};
  unsigned paused_kind{T3157::Rest};
  uint64_t active_ticket{1};
  uint64_t scope_counter{};
  uint64_t pause_counter{};
  uint64_t pause_token{};
  uint64_t stack_overflow_calls{};
  uint64_t table_overflow_calls{};
  uint64_t scope_overflow_calls{};
  bool started{};
  bool paused{};
  bool in_hook{};
  bool stack_overflow{};
  bool table_overflow{};
  bool scope_overflow{};
  bool stack_underflow{};
  bool stack_mismatch{};

  T3810_NOINST static bool is_wait_kind(unsigned kind) noexcept {
    return kind == T3157::WaitRegMem || kind == T3157::SchedulerWait || kind == T3157::QueueFlush;
  }

  T3810_NOINST void reset(uint64_t generation) noexcept {
    ledger.reset(generation);
    table = {};
    overflow_fn = {};
    unattributed = {};
    stack = {};
    scopes = {};
    for (unsigned i = 0; i < 32; ++i) {
      foreign_handles[i].store(0, std::memory_order_relaxed);
      foreign_counts[i].store(0, std::memory_order_relaxed);
    }
    foreign_calls.store(0, std::memory_order_relaxed);
    foreign_untracked.store(0, std::memory_order_relaxed);
    owner.store(0, std::memory_order_relaxed);
    closed_ok.store(false, std::memory_order_relaxed);
    fn_count = 0;
    stack_depth = 0;
    scope_depth = 0;
    active_kind = T3157::Rest;
    paused_kind = T3157::Rest;
    active_ticket = 1;
    scope_counter = 0;
    pause_counter = 0;
    pause_token = 0;
    stack_overflow_calls = 0;
    table_overflow_calls = 0;
    scope_overflow_calls = 0;
    started = false;
    paused = false;
    in_hook = false;
    stack_overflow = false;
    table_overflow = false;
    scope_overflow = false;
    stack_underflow = false;
    stack_mismatch = false;
  }

  T3810_NOINST void record_foreign(uint64_t handle) noexcept {
    foreign_calls.fetch_add(1, std::memory_order_relaxed);
    for (unsigned i = 0; i < 32; ++i) {
      uint64_t zero = 0;
      foreign_handles[i].compare_exchange_strong(zero, handle, std::memory_order_relaxed);
      if (foreign_handles[i].load(std::memory_order_relaxed) == handle) {
        foreign_counts[i].fetch_add(1, std::memory_order_relaxed);
        return;
      }
    }
    foreign_untracked.fetch_add(1, std::memory_order_relaxed);
  }

  T3810_NOINST unsigned intern_fn(uintptr_t addr) noexcept {
    unsigned idx = unsigned(((uint64_t(addr) >> 2) * 0x9e3779b97f4a7c15ULL)) & (FnCapacity - 1);
    for (unsigned n = 0; n < FnCapacity; ++n) {
      unsigned slot = (idx + n) & (FnCapacity - 1);
      if (table[slot].addr == addr) return slot;
      if (table[slot].addr == 0) {
        table[slot].addr = addr;
        ++fn_count;
        return slot;
      }
    }
    table_overflow = true;
    ledger.overflow = true;
    ++table_overflow_calls;
    return FnCapacity;
  }

  T3810_NOINST static void add_bin(T3157::Bin& dst, uint64_t dt_ticks, uint64_t dt_wall) noexcept {
    dst.ticks += dt_ticks;
    dst.wall += dt_wall;
    dst.intervals += 1;
  }

  T3810_NOINST void charge_active(T3157::Point a) noexcept {
    if (!ledger.started || !ledger.valid(ledger.last, a)) return;
    if (paused || ledger.context.kind == T3157::Gap) return;
    const uint64_t dt_ticks = a.ticks - ledger.last.ticks;
    const uint64_t dt_wall = a.wall - ledger.last.wall;
    FnRow* row = &unattributed;
    if (stack_depth > 0) {
      const unsigned top = (stack_depth <= StackCapacity) ? (stack_depth - 1) : (StackCapacity - 1);
      const unsigned fn_idx = stack[top].fn_idx;
      row = (fn_idx < FnCapacity) ? &table[fn_idx] : &overflow_fn;
    }
    if (is_wait_kind(active_kind)) {
      add_bin(row->wait, dt_ticks, dt_wall);
    } else if (active_kind == T3157::Driver) {
      add_bin(row->driver, dt_ticks, dt_wall);
    } else {
      add_bin(row->self, dt_ticks, dt_wall);
    }
  }

  T3810_NOINST T3157::Context current_context() const noexcept {
    return {active_ticket, 0, 0, 0, 257, paused ? unsigned(T3157::Gap) : active_kind};
  }

  T3810_NOINST void begin_session(T3157::Point p, uint64_t generation) noexcept {
    reset(generation);
    owner.store(p.handle, std::memory_order_relaxed);
    ledger.select(active_ticket);
    ledger.begin(p);
    ledger.end(p, current_context());
    started = true;
    enabled.store(true, std::memory_order_release);
  }

  T3810_NOINST void on_enter(void* this_fn, T3157::Point (*read_fn)()) noexcept {
    if (in_hook) { ledger.invalid = true; return; }
    in_hook = true;
    auto a = read_fn();
    charge_active(a);
    ledger.begin(a);
    const uintptr_t addr = uintptr_t(this_fn);
    const unsigned fn_idx = intern_fn(addr);
    FnRow& row = (fn_idx < FnCapacity) ? table[fn_idx] : overflow_fn;
    ++row.calls;
    if (stack_depth < StackCapacity) {
      stack[stack_depth] = {addr, fn_idx};
    } else {
      stack_overflow = true;
      ledger.overflow = true;
      ++stack_overflow_calls;
    }
    ++stack_depth;
    ledger.end(read_fn(), current_context());
    in_hook = false;
  }

  T3810_NOINST void on_exit(void* this_fn, T3157::Point (*read_fn)()) noexcept {
    if (in_hook) { ledger.invalid = true; return; }
    in_hook = true;
    auto a = read_fn();
    charge_active(a);
    ledger.begin(a);
    if (stack_depth == 0) {
      stack_underflow = true;
      ledger.invalid = true;
    } else {
      --stack_depth;
      if (stack_depth < StackCapacity) {
        if (stack[stack_depth].addr != uintptr_t(this_fn)) {
          stack_mismatch = true;
          ledger.invalid = true;
        }
        stack[stack_depth] = {};
      }
    }
    ledger.end(read_fn(), current_context());
    in_hook = false;
  }

  T3810_NOINST uint64_t on_scope_enter(unsigned kind, T3157::Point (*read_fn)()) noexcept {
    if (in_hook || kind >= T3157::Kinds) { ledger.invalid = true; return 0; }
    in_hook = true;
    auto a = read_fn();
    charge_active(a);
    ledger.begin(a);
    if (scope_depth >= ScopeCapacity || scope_counter == UINT64_MAX) {
      scope_overflow = true;
      ledger.overflow = true;
      ++scope_overflow_calls;
      ledger.end(read_fn(), current_context());
      in_hook = false;
      return 0;
    }
    const uint64_t token = ++scope_counter;
    scopes[scope_depth++] = {token, active_kind, kind};
    active_kind = kind;
    ledger.add(ledger.scope[kind].calls, 1);
    if (auto* b = ledger.bin(current_context())) ledger.add(b->exclusive[kind].calls, 1);
    if (stack_depth > 0) {
      const unsigned top = (stack_depth <= StackCapacity) ? (stack_depth - 1) : (StackCapacity - 1);
      const unsigned fn_idx = stack[top].fn_idx;
      FnRow& row = (fn_idx < FnCapacity) ? table[fn_idx] : overflow_fn;
      if (is_wait_kind(kind)) ++row.wait.calls;
      else if (kind == T3157::Driver) ++row.driver.calls;
    }
    ledger.end(read_fn(), current_context());
    in_hook = false;
    return token;
  }

  T3810_NOINST void on_scope_exit(uint64_t token, T3157::Point (*read_fn)()) noexcept {
    if (in_hook) { ledger.invalid = true; return; }
    in_hook = true;
    auto a = read_fn();
    charge_active(a);
    ledger.begin(a);
    if (scope_depth == 0 || scopes[scope_depth - 1].token != token) {
      ledger.invalid = true;
    } else {
      active_kind = scopes[scope_depth - 1].prev_kind;
      scopes[--scope_depth] = {};
    }
    ledger.end(read_fn(), current_context());
    in_hook = false;
  }

  T3810_NOINST uint64_t on_pause(T3157::Point (*read_fn)()) noexcept {
    if (in_hook) { ledger.invalid = true; return 0; }
    in_hook = true;
    auto a = read_fn();
    charge_active(a);
    ledger.begin(a);
    if (paused || pause_counter == UINT64_MAX) {
      ledger.invalid = true;
      ledger.end(read_fn(), current_context());
      in_hook = false;
      return 0;
    }
    paused_kind = active_kind;
    paused = true;
    pause_token = ++pause_counter;
    ledger.end(read_fn(), current_context());
    in_hook = false;
    return pause_token;
  }

  T3810_NOINST void on_resume(uint64_t token, T3157::Point (*read_fn)()) noexcept {
    if (in_hook) { ledger.invalid = true; return; }
    in_hook = true;
    auto a = read_fn();
    charge_active(a);
    ledger.begin(a);
    if (!paused || token == 0 || token != pause_token) {
      ledger.invalid = true;
    } else {
      paused = false;
      active_kind = paused_kind;
      pause_token = 0;
    }
    ledger.end(read_fn(), current_context());
    in_hook = false;
  }

  T3810_NOINST bool complete() const noexcept {
    return started && ledger.reconciled() && !stack_overflow && !table_overflow &&
           !scope_overflow && !stack_underflow && !stack_mismatch &&
           stack_depth == 0 && scope_depth == 0 && !paused &&
           !foreign_untracked.load(std::memory_order_relaxed);
  }

  T3810_NOINST void stop_session(T3157::Point p) noexcept {
    enabled.store(false, std::memory_order_release);
    if (!started) { ledger.invalid = true; return; }
    charge_active(p);
    ledger.stop(p, false);
    if (stack_depth != 0 || scope_depth != 0 || paused) ledger.invalid = true;
  }

  T3810_NOINST bool write_json(FILE* out, const char* cpu_clock_name, const char* wall_clock_name) const noexcept {
    if (!out) return false;
    const bool ok = complete();
    auto print_bin = [&](const T3157::Bin& b) {
      std::fprintf(out, "{\"cpu_ticks\":%llu,\"wall_ns\":%llu,\"intervals\":%llu,\"calls\":%llu}",
                   (unsigned long long)b.ticks, (unsigned long long)b.wall,
                   (unsigned long long)b.intervals, (unsigned long long)b.calls);
    };
    std::fprintf(out,
                 "{\"schema\":1,\"clock\":{\"cpu\":\"%s\",\"wall\":\"%s\",\"frequency_hz\":%llu},"
                 "\"complete\":%s,\"invalid\":%s,\"overflow\":%s,\"stack_overflow\":%s,"
                 "\"table_overflow\":%s,\"scope_overflow\":%s,\"stack_underflow\":%s,"
                 "\"stack_mismatch\":%s,\"handle\":%llu,\"first_ticks\":%llu,\"last_ticks\":%llu,"
                 "\"first_wall_ns\":%llu,\"last_wall_ns\":%llu,\"hook_cost\":",
                 cpu_clock_name, wall_clock_name, (unsigned long long)ledger.first.frequency,
                 ok ? "true" : "false", ledger.invalid ? "true" : "false",
                 ledger.overflow ? "true" : "false", stack_overflow ? "true" : "false",
                 table_overflow ? "true" : "false", scope_overflow ? "true" : "false",
                 stack_underflow ? "true" : "false", stack_mismatch ? "true" : "false",
                 (unsigned long long)owner.load(std::memory_order_relaxed),
                 (unsigned long long)ledger.first.ticks, (unsigned long long)ledger.last.ticks,
                 (unsigned long long)ledger.first.wall, (unsigned long long)ledger.last.wall);
    print_bin(ledger.scope[T3157::Instrumentation]);
    std::fprintf(out, ",\"driver_cost\":");
    print_bin(ledger.scope[T3157::Driver]);
    std::fprintf(out, ",\"waits\":{\"wait_reg_mem\":");
    print_bin(ledger.scope[T3157::WaitRegMem]);
    std::fprintf(out, ",\"scheduler_wait\":");
    print_bin(ledger.scope[T3157::SchedulerWait]);
    std::fprintf(out, ",\"queue_flush\":");
    print_bin(ledger.scope[T3157::QueueFlush]);
    std::fprintf(out, "},\"gap\":");
    print_bin(ledger.scope[T3157::Gap]);
    auto print_fn_bins = [&](const FnRow& r) {
      std::fprintf(out, "\"calls\":%llu,\"self\":", (unsigned long long)r.calls);
      print_bin(r.self);
      std::fprintf(out, ",\"wait\":");
      print_bin(r.wait);
      std::fprintf(out, ",\"driver\":");
      print_bin(r.driver);
    };
    std::fprintf(out, ",\"unattributed\":{");
    print_fn_bins(unattributed);
    std::fprintf(out, "},\"overflow_fn\":{");
    print_fn_bins(overflow_fn);
    std::fprintf(out,
                 "},\"overflow_counts\":{\"stack_depth_calls\":%llu,\"table_full_calls\":%llu,\"scope_depth_calls\":%llu},"
                 "\"scope\":[",
                 (unsigned long long)stack_overflow_calls,
                 (unsigned long long)table_overflow_calls,
                 (unsigned long long)scope_overflow_calls);
    for (unsigned k = 0; k < T3157::Kinds; ++k) {
      if (k) std::fputc(',', out);
      print_bin(ledger.scope[k]);
    }
    std::fprintf(out, "],\"functions\":[");
    bool comma = false;
    for (const auto& r : table) {
      if (!r.addr) continue;
      std::fprintf(out, "%s{\"addr\":\"0x%llx\",", comma ? "," : "", (unsigned long long)r.addr);
      print_fn_bins(r);
      std::fprintf(out, "}");
      comma = true;
    }
    std::fprintf(out, "],\"foreign_threads\":[");
    comma = false;
    for (unsigned i = 0; i < 32; ++i) {
      const uint64_t h = foreign_handles[i].load(std::memory_order_relaxed);
      if (!h) continue;
      std::fprintf(out, "%s{\"handle\":%llu,\"calls\":%llu,\"cpu_ticks\":null}",
                   comma ? "," : "", (unsigned long long)h,
                   (unsigned long long)foreign_counts[i].load(std::memory_order_relaxed));
      comma = true;
    }
    std::fprintf(out,
                 "],\"limits\":[\"Self/wait/driver times are exclusive; hook overhead is isolated in hook_cost and Instrumentation\",\"CPU ticks and elapsed wall_ns are distinct clocks; never mix them\",\"Bounded static tables; overflow sets overflow=true without heap allocation\"]}\n");
    return ok;
  }
};

#ifdef R0V3_TEST
inline T3157::Point (*injected)() = nullptr;
#endif

}  // namespace T3810
