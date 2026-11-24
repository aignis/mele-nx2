// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include "t8_compute_checkpoint.h"
namespace T12Caller {
// The official renderer has a single synchronous CP executor. Inline storage is
// shared by the pipeline-cache and rasterizer TUs, without compiler TLS.
inline unsigned pending;
inline void NotifyReturn() { __atomic_store_n(&pending, 1, __ATOMIC_RELEASE); }
inline bool TakeReturn() { return __atomic_exchange_n(&pending, 0, __ATOMIC_ACQUIRE); }
inline void Mark(const char* caller, const char* phase, int result) {
    const char* build = lift_session_build();
    const char* run = lift_session_run();
    char line[352];
    if (!build || !run) abort();
    const int n = snprintf(line, sizeof line,
        "T12_CALLER schema=1 build=%s run=%s call=1 pipeline=0x932923548f1 "
        "caller=%s phase=%s result=%d\n", build, run, caller, phase, result);
    if (n <= 0 || (unsigned)n >= sizeof line ||
        !lift_session_append_fatal(line, (unsigned long)n)) abort();
}
}
