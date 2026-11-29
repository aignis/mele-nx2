// SPDX-License-Identifier: MIT
// Publication counters of the kaiHEN JIT backend, readable by the NRO shell so the verdict is on screen even when
// sdmc:/fexcore-harness.log cannot be written.
#pragma once
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
  unsigned create_ok;       ///< jitCreate + jitTransitionToWritable succeeded
  unsigned create_fail;
  uint32_t create_fail_rc;  ///< first create failure Result
  unsigned ranges_ok;       ///< kaihenJitPublishRanges succeeded
  unsigned ranges_fail;
  uint32_t ranges_fail_rc;  ///< first range-publish failure Result (0 if none)
  unsigned full_ok;         ///< whole-buffer fallback (jitTransitionToExecutable + back) succeeded
  unsigned full_fail;
  uint32_t full_fail_rc;
  int mode;                 ///< 0 = no publish yet, 1 = ranges, 2 = whole-buffer fallback
} fexhz_publish_stats;

const fexhz_publish_stats* fexhz_backend_stats(void);

#ifdef __cplusplus
}
#endif
