// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#define _Thread_local thread_local
#include "recomp_context.h"
#undef _Thread_local
// Reuse the production frame layout, with C++ spelling for its assertions.
#define _Static_assert static_assert
extern "C" {
#include "hle_call.h"
}
#undef _Static_assert
namespace lift_cpp {
struct Executor;
struct Route { const char *name; uint64_t site; unsigned operation; };
using Step = bool (*)(Executor &, GuestContext &); // false => unresolved PC
using Resolve = bool (*)(uint64_t, Route &);
using Provider = uint64_t (*)(Executor &, const Route &, const uint64_t *, LiftHleResult &);
using Observer = void (*)(const Route &, const LiftHleCall &, bool entering);
struct Result { uint64_t integer, fp_bits, fp_high; };
// One executor per cooperative guest execution. Not a scheduler or native-thread bridge.
struct Executor {
 GuestContext &context;
 Step step;
 Resolve resolve;
 Provider provider;
 Observer observe;
 unsigned hle_depth=0, callback_depth=0, quota=4096, skipped_hle=0;
 uint64_t instructions=0;
 [[noreturn]] static void reject(const char *, uint64_t);
 uint64_t load(uint64_t) const;
 void push(uint64_t);
 void ret();
 void tick();
 void run_until(uint64_t sentinel, uint64_t expected_rsp);
 void enter_hle(const Route &);
 Result invoke(uint64_t target, uint64_t fs, uint64_t stack_top,
               uint64_t rdi, uint64_t rsi, uint64_t rdx);
};
}
