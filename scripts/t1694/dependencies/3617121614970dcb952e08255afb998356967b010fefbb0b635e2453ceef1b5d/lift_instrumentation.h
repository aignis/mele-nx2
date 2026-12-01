/* SPDX-License-Identifier: MIT */
#pragma once
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
/* One atomic word: low bit = light, upper bits = generation. Defaults Full. */
uint64_t lift_instrumentation_state(void) __attribute__((weak));
void lift_instrumentation_set(unsigned light);
static inline uint64_t lift_instrumentation_token(void) {
 return lift_instrumentation_state ? lift_instrumentation_state() : 0;
}
static inline int lift_instrumentation_full(void) { return !(lift_instrumentation_token() & 1); }
static inline int lift_instrumentation_current(uint64_t token) {
 return !(token & 1) && token == lift_instrumentation_token();
}
#ifdef __cplusplus
}
#endif
