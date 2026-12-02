// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <stddef.h>
#ifdef __cplusplus
extern "C" {
#endif
// E1 heartbeat calls once per second. CPU-only snapshot, no Vulkan calls,
// GPU waits, heap allocation, file IO or terminal_record recursion.
// Returns bytes written excluding NUL, always < capacity. Zero capacity => 0.
// A truncated payload is NUL terminated and contains truncated=1 if possible.
size_t lift_terminal_gpu_snapshot(char* output, size_t capacity);
#ifdef __cplusplus
}
#endif
