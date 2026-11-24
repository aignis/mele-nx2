/* SPDX-License-Identifier: GPL-2.0-or-later */
#ifndef LIFT_GC_SUBMIT_H
#define LIFT_GC_SUBMIT_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
#define LIFT_GC_SUBMIT_VERSION 1u
#define LIFT_GC_AGE_BUCKETS 5u
#define LIFT_GC_REASONS 6u
/* Bytes are Buffer::SizeBytes(), not VMA allocation/block bytes. Ages in submits.
 * age_bytes buckets: [0,32), [32,80), [80,160), [160,320), [320,infinity).
 * omitted_reason_bytes uses bits/reasons: tracker GPU, GPU range, CPU, DMA, image,
 * picked. Multiple reasons may count the same bytes. eligible_clean is exact over
 * active LRU at age_sample_submit before GC, collected every 32 calls (also first).
 * submit is the zero-based RunGarbageCollector call; age fields remain at their
 * explicit age_sample_submit between collections. Remaining counts reset each call.
 */
typedef struct {
 uint32_t version,size;
 uint64_t submit,age_sample_submit,age_period_submits,age_threshold;
 uint64_t age_bytes[5],eligible_clean_bytes,eligible_clean_count;
 uint64_t evicted_bytes,evicted_count,omitted_bytes,omitted_count;
 uint64_t omitted_reason_bytes[6];
 uint64_t dma_marked_count,dma_marked_bytes;
} LiftGcSubmitSample;
/* Nonblocking copy: 1 valid, 0 no completed call, -2 publisher/reader busy.
 * No Vulkan, tracker query, I/O or allocation in getter. One CP cache publisher.
 */
int lift_vc_gc_submit_snapshot(LiftGcSubmitSample *out);
#ifdef __cplusplus
}
#endif
#endif
