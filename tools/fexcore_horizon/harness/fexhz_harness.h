// SPDX-License-Identifier: MIT
// FEXCore-on-Horizon test harness: C interface between the NRO shell (GCC + libnx) and the FEXCore side (clang).
#pragma once
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef void (*fexhz_log_fn)(void* user, const char* line);

/// Result of one run. All fields are set even on failure so a partial log is useful.
typedef struct {
  int stage;             ///< 0 none, 1 context, 2 init, 3 thread, 4 executed, 5 compared
  int matched;           ///< registers compared
  int mismatched;        ///< registers that differ from the expectation
  int ran_to_hlt;        ///< ExecuteThread returned
  uint64_t rip_after;    ///< guest RIP when ExecuteThread returned
} fexhz_result;

/// Runs unittests/ASM/mov.asm (x86-64) through FEXCore on the calling thread. The calling thread needs a large stack
/// (>= 1 MiB; the NRO shell runs this on a 4 MiB thread). Requires the JIT backend to be installed beforehand with
/// FEXCore::Allocator::SetJITBackend(). Returns 0 if every expected register matched.
int fexhz_run_mov(fexhz_log_fn log, void* user, fexhz_result* out);

#ifdef __cplusplus
}
#endif
