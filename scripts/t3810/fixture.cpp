// SPDX-License-Identifier: MIT
#include "t3810_fn_profile.h"
#include <cassert>
#include <cstdint>
#include <cstring>
#include <pthread.h>
#include <sys/syscall.h>
#include <unistd.h>

namespace {

uint64_t g_cpu = 1000;
uint64_t g_wall = 2000;
uint64_t g_clock_reads = 0;
uint64_t g_owner_tid = 0;

T3157::Point fake_clock() noexcept __attribute__((no_instrument_function));
T3157::Point fake_clock() noexcept {
  ++g_clock_reads;
  // Advance only on hook-exit reads (odd reads >= 3) so hook overhead lands in
  // hook_cost without charging clock-read latency to the active function.
  if (g_clock_reads >= 3 && (g_clock_reads % 2) == 1) {
    g_cpu += 2;
    g_wall += 5;
  }
  return {g_cpu, g_wall, 1000000000ULL, g_owner_tid, 0};
}

__attribute__((no_instrument_function)) void advance_work(uint64_t cpu_delta, uint64_t wall_delta) noexcept {
  g_cpu += cpu_delta;
  g_wall += wall_delta;
}

}  // namespace

__attribute__((noinline)) void fn_c() {
  advance_work(30, 60);
}

__attribute__((noinline)) void fn_b() {
  advance_work(50, 100);
  fn_c();
}

__attribute__((noinline)) void fn_a(int depth) {
  advance_work(100, 200);
  if (depth == 0) {
    fn_b();
    fn_a(1);
    advance_work(40, 80);
  }
}

__attribute__((noinline)) void fn_wait_helper() {
  advance_work(1, 1000);
}

__attribute__((noinline)) void fn_driver_helper() {
  advance_work(80, 160);
}

__attribute__((noinline)) void fn_waits_and_driver() {
  advance_work(20, 40);
  {
    T3810::Scope w(T3157::WaitRegMem);
    fn_wait_helper();
  }
  {
    T3810::Scope w2(T3157::SchedulerWait);
    advance_work(2, 500);
  }
  {
    T3810::Scope w3(T3157::QueueFlush);
    advance_work(3, 300);
  }
  {
    T3810::Scope drv(T3157::Driver);
    fn_driver_helper();
  }
  advance_work(10, 20);
}

__attribute__((noinline)) void fn_pause_test() {
  advance_work(25, 50);
  const uint64_t tok = r0fn_pause();
  advance_work(500, 5000);
  r0fn_resume(tok);
  advance_work(15, 30);
}

__attribute__((noinline)) void fn_recurse(int n) {
  advance_work(10, 20);
  if (n > 1) fn_recurse(n - 1);
}

#define DEFINE_FN(N) __attribute__((noinline)) void fn_table_##N() { advance_work(5, 10); }
DEFINE_FN(0)
DEFINE_FN(1)
DEFINE_FN(2)
DEFINE_FN(3)
DEFINE_FN(4)
DEFINE_FN(5)
DEFINE_FN(6)
DEFINE_FN(7)
DEFINE_FN(8)
DEFINE_FN(9)
DEFINE_FN(10)
DEFINE_FN(11)

__attribute__((no_instrument_function)) void* foreign_thread_entry(void*) {
  fn_b();
  return nullptr;
}

__attribute__((no_instrument_function)) void run_foreign_thread() {
  pthread_t tid{};
  const int rc_create = pthread_create(&tid, nullptr, foreign_thread_entry, nullptr);
  assert(rc_create == 0);
  const int rc_join = pthread_join(tid, nullptr);
  assert(rc_join == 0);
}

__attribute__((no_instrument_function)) int main(int argc, char** argv) {
  assert(argc == 3);
  const char* mode = argv[2];
  g_owner_tid = uint64_t(syscall(SYS_gettid));
  T3810::injected = fake_clock;

  // Always disabled by default before r0fn_configure(1) + r0fn_begin().
  fn_c();
  assert(g_clock_reads == 0);

  if (std::strcmp(mode, "off") == 0) {
    r0fn_begin(argv[1]);
    fn_a(0);
    fn_waits_and_driver();
    r0fn_end();
    assert(g_clock_reads == 0);
    assert(r0fn_closed_ok() == 0);
    return 0;
  }

  r0fn_configure(1);
  r0fn_begin(argv[1]);

  if (std::strcmp(mode, "nesting") == 0) {
    fn_a(0);
  } else if (std::strcmp(mode, "waits") == 0) {
    fn_waits_and_driver();
  } else if (std::strcmp(mode, "pause_resume") == 0) {
    fn_pause_test();
  } else if (std::strcmp(mode, "foreign_thread") == 0) {
    fn_c();
    run_foreign_thread();
  } else if (std::strcmp(mode, "overflow_stack") == 0) {
    fn_recurse(8);
  } else if (std::strcmp(mode, "overflow_table") == 0) {
    fn_table_0(); fn_table_1(); fn_table_2(); fn_table_3();
    fn_table_4(); fn_table_5(); fn_table_6(); fn_table_7();
    fn_table_8(); fn_table_9(); fn_table_10(); fn_table_11();
  } else {
    return 2;
  }

  r0fn_end();
  assert(r0fn_closed_ok() == 1 || std::strncmp(mode, "overflow_", 9) == 0);

  // Disabled again after r0fn_end().
  const uint64_t reads_after = g_clock_reads;
  fn_c();
  assert(g_clock_reads == reads_after);
  return 0;
}
