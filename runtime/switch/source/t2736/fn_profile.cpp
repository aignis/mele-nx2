// SPDX-License-Identifier: MIT
#include "t3810_fn_profile.h"
#include <cstdio>
#include <cstring>

#ifdef __SWITCH__
#include "../t3318_clock.h"
#include "../lift_capture_exit.h"
#include "lift_2c0.h"
#include <switch.h>
#else
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>
#ifndef R0FN_STANDALONE
#include "../lift_capture_exit.h"
#endif
#endif

#ifndef T3810_FN_CAP
#define T3810_FN_CAP 4096
#endif
#ifndef T3810_STACK_CAP
#define T3810_STACK_CAP 256
#endif
#ifndef T3810_SCOPE_CAP
#define T3810_SCOPE_CAP 64
#endif

namespace {

T3810::FnProfiler<T3810_FN_CAP, T3810_STACK_CAP, T3810_SCOPE_CAP> g_profiler;
char g_path[1024]{};
uint64_t g_generation{};

T3810_NOINST uint64_t current_thread_handle() noexcept {
#ifdef __SWITCH__
  return uint64_t(threadGetCurHandle());
#else
  return uint64_t(syscall(SYS_gettid));
#endif
}

T3810_NOINST bool is_cp_thread() noexcept {
  const uint64_t h = current_thread_handle();
#ifdef __SWITCH__
  const uint64_t expected = lift_2c0_role_handle(LIFT_2C0_CP);
  if (h && h == expected) return true;
#else
  const uint64_t expected = g_profiler.owner.load(std::memory_order_relaxed);
  if (expected && h == expected) return true;
#endif
  g_profiler.record_foreign(h);
  return false;
}

T3810_NOINST T3157::Point read_clock() noexcept {
#ifdef R0V3_TEST
  if (T3810::injected) return T3810::injected();
#endif
#ifdef __SWITCH__
  const auto r = lift_clock_read(true);
  const uint64_t wall_ns = r.frequency ? uint64_t((__uint128_t(r.after) * 1000000000) / r.frequency) : 0;
  return {r.cpu, wall_ns, r.frequency, uint32_t(r.handle), r.rc};
#else
  timespec mono{};
  timespec cpu{};
  const int rc_mono = clock_gettime(CLOCK_MONOTONIC, &mono);
  const int rc_cpu = clock_gettime(CLOCK_THREAD_CPUTIME_ID, &cpu);
  const uint64_t wall_ns = uint64_t(mono.tv_sec) * 1000000000ULL + uint64_t(mono.tv_nsec);
  const uint64_t cpu_ns = uint64_t(cpu.tv_sec) * 1000000000ULL + uint64_t(cpu.tv_nsec);
  const unsigned rc = (rc_mono || rc_cpu) ? 0xffff3810u : 0u;
  return {cpu_ns, wall_ns, 1000000000ULL, current_thread_handle(), rc};
#endif
}

T3810_NOINST FILE* open_profile_file(const char* path) noexcept {
#ifdef R0FN_STANDALONE
  return std::fopen(path, "wx");
#else
  return lift_capture_io_open(path, "wx");
#endif
}

T3810_NOINST int close_profile_file(FILE* f) noexcept {
#ifdef R0FN_STANDALONE
  return std::fclose(f);
#else
  return lift_capture_io_close(f);
#endif
}

}  // namespace

extern "C" void r0fn_configure(unsigned enabled) noexcept {
  if (!g_profiler.enabled.load(std::memory_order_acquire)) {
    g_profiler.configured.store(enabled != 0, std::memory_order_release);
  }
}

extern "C" void r0fn_begin(const char* path) noexcept {
  if (!g_profiler.configured.load(std::memory_order_acquire)) return;
  if (!path || !*path) return;
  const size_t len = std::strlen(path);
  constexpr const char suffix[] = ".fn_profile.json";
  if (len + sizeof(suffix) > sizeof(g_path)) return;
  std::memcpy(g_path, path, len);
  std::memcpy(g_path + len, suffix, sizeof(suffix));
  const auto p = read_clock();
  g_profiler.begin_session(p, ++g_generation);
}

extern "C" void r0fn_end() noexcept {
  if (!g_profiler.started) return;
  g_profiler.stop_session(read_clock());
  FILE* out = open_profile_file(g_path);
  if (!out) {
    g_profiler.closed_ok.store(false, std::memory_order_release);
    return;
  }
#ifdef __SWITCH__
  constexpr const char* cpu_name = "Horizon svcGetInfo ThreadTickCount (CP role)";
  constexpr const char* wall_name = "Horizon armGetSystemTick -> ns";
#else
  constexpr const char* cpu_name = "CLOCK_THREAD_CPUTIME_ID (ns)";
  constexpr const char* wall_name = "CLOCK_MONOTONIC (ns)";
#endif
  const bool ok = g_profiler.write_json(out, cpu_name, wall_name);
  const bool io_ok = close_profile_file(out) == 0;
  g_profiler.closed_ok.store(ok && io_ok, std::memory_order_release);
}

extern "C" int r0fn_closed_ok() noexcept {
  return g_profiler.closed_ok.load(std::memory_order_acquire) ? 1 : 0;
}

extern "C" uint64_t r0fn_scope_enter(unsigned kind) noexcept {
  if (!g_profiler.enabled.load(std::memory_order_relaxed) || !is_cp_thread()) return 0;
  return g_profiler.on_scope_enter(kind, read_clock);
}

extern "C" void r0fn_scope_exit(uint64_t token) noexcept {
  if (!token || !g_profiler.enabled.load(std::memory_order_relaxed) || !is_cp_thread()) return;
  g_profiler.on_scope_exit(token, read_clock);
}

extern "C" uint64_t r0fn_pause() noexcept {
  if (!g_profiler.enabled.load(std::memory_order_relaxed) || !is_cp_thread()) return 0;
  return g_profiler.on_pause(read_clock);
}

extern "C" void r0fn_resume(uint64_t token) noexcept {
  if (!g_profiler.enabled.load(std::memory_order_relaxed) || !is_cp_thread()) return;
  g_profiler.on_resume(token, read_clock);
}

extern "C" void __cyg_profile_func_enter(void* this_fn, void*) noexcept {
  if (!g_profiler.enabled.load(std::memory_order_relaxed) || !is_cp_thread()) return;
  g_profiler.on_enter(this_fn, read_clock);
}

extern "C" void __cyg_profile_func_exit(void* this_fn, void*) noexcept {
  if (!g_profiler.enabled.load(std::memory_order_relaxed) || !is_cp_thread()) return;
  g_profiler.on_exit(this_fn, read_clock);
}
