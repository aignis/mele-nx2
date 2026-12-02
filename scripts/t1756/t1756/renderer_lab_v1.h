#pragma once
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
#define RENDERER_LAB_V1_ABI 1u
#define RENDERER_LAB_V1_CHANGED_FLUSH_RANGES 1u
#define RENDERER_LAB_V1_SUPPORTED 1u
#define RENDERER_LAB_V1_FALLBACK_UNPROVEN_WRITERS 1u
/* Sole initial option; OFF at process start. request stages only. Applied on
 * renderer thread after WaitGpuIdle at present boundary. Unknown bits rejected.
 * No new constructors/TLS; no resource replacement or driver changes.
 * IMPORTANT: current 133 tracking cannot certify alias/concurrent/GPU writers
 * or address lifetime through submission. ON therefore retains ALL queued
 * ranges, using existing AlignRange/MergeRanges. No CPU memory reads/hashes,
 * no consumed dirty marks, no cross-submit clean cache and no savings claimed.
 * metrics are cumulative; OFF freezes them. Snapshot fields are individually
 * atomic observations, not a transactional sample; epoch identifies apply.
 * requested/active must be displayed separately. Option is conservative,
 * NOT evidence of a working changed-only optimization or a performance gain.
 */
typedef struct RendererLabV1Snapshot {
 uint32_t abi_version, struct_size, supported_options, requested_options;
 uint32_t active_options, fallback_reason;
 uint64_t applied_epoch, boundary_count;
 uint64_t evaluated_batches, candidate_ranges, candidate_bytes;
 uint64_t retained_ranges, retained_bytes, omitted_bytes;
 uint64_t detection_ns, bytes_examined;
} RendererLabV1Snapshot;
int renderer_lab_v1_request(uint32_t options);
/* Requires exact size; null/bad size returns -1 without writing. */
int renderer_lab_v1_snapshot(RendererLabV1Snapshot* out, uint32_t out_size);
#ifdef __cplusplus
}
#endif
