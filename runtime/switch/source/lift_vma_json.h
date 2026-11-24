/* SPDX-License-Identifier: GPL-2.0-or-later */
#ifndef LIFT_VMA_JSON_H
#define LIFT_VMA_JSON_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
#define LIFT_VMA_JSON_MAX_BYTES (4u*1024u*1024u)
#define LIFT_VMA_JSON_PERIODIC_BUDGET (16u*1024u*1024u)
#define LIFT_VMA_JSON_INTERVAL_NS UINT64_C(120000000000)
#define LIFT_VMA_JSON_MAX_PERIODIC 32u
typedef struct {
 uint64_t attempted,completed,failed,busy,quota_skips,periodic_bytes,oom_bytes;
 uint64_t last_build_ns,last_io_ns,last_total_ns,max_total_ns,last_bytes,last_errno;
 uint64_t status_drops,owner_available,externally_synchronized,driver_budget_valid;
} LiftVmaJsonStatus;
/* Sampler thread only, no bridge/backend/profile mutex required or acquired.
 * 1 persisted, 0 not due/unavailable, -1 failed, -2 busy, -3 quota exhausted. */
int lift_vma_json_sample(uint64_t tick_ns);
void lift_vma_json_snapshot(LiftVmaJsonStatus *out);
#ifdef __cplusplus
}
#endif
#endif
