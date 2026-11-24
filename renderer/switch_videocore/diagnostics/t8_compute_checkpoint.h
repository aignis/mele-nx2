// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#ifdef __cplusplus
extern "C" {
#endif
const char* lift_session_build(void);
const char* lift_session_run(void);
int lift_session_append_fatal(const char*, unsigned long);
#ifdef __cplusplus
}
#endif

/* Two synchronous writes total, in the existing preopened fatal journal.
 * Explicit return marker: never a destructor/unwinding or exception callback.
 * The entry is AFTER RefreshComputeKey and the existing compilation announcement.
 * Failed persistence stops this diagnostic build before further renderer work.
 */
static inline void t8_compute_checkpoint(const char* phase, int nonnull) {
    const char* build = lift_session_build();
    const char* run = lift_session_run();
    char line[320];
    if (!build || !run) abort();
    const int n = snprintf(line, sizeof line,
        "T8_COMPUTE schema=1 build=%s run=%s call=1 pipeline=0x932923548f1 "
        "phase=%s nonnull=%d\n", build, run, phase, nonnull);
    if (n <= 0 || (unsigned)n >= sizeof line ||
        !lift_session_append_fatal(line, (unsigned long)n)) abort();
}

static inline int t8_compute_checkpoint_begin(uint64_t hash) {
    static unsigned claimed;
    if (hash != UINT64_C(0x932923548f1) ||
        __atomic_exchange_n(&claimed, 1, __ATOMIC_RELAXED)) return 0;
    t8_compute_checkpoint("post_announce", -1);
    return 1;
}
