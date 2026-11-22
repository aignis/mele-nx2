#pragma once
#include <stddef.h>
#include <stdint.h>
#include "lift_render_job.h"
#ifdef __cplusplus
extern "C" {
#endif
void lift_guest_ceiling_sink(const LiftRenderJob *job, void *user);
uint64_t lift_guest_timing_begin(void);
void lift_guest_timing_end(const LiftRenderJob *job, uint64_t begin);
enum { LIFT_GUEST_TIMING_DUMP_SIZE = 262144 };
size_t lift_guest_timing_format(char *out, size_t capacity);
#ifdef __cplusplus
}
#endif
