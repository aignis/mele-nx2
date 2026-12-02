#pragma once
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
#define RENDERER_LAB_V1_ABI 1u
#define RENDERER_LAB_V1_ABI104_SIZE 104u
#define RENDERER_LAB_V1_CHANGED_FLUSH_RANGES 1u
#define RENDERER_LAB_V1_BLACKBOX_CAPTURE_DISABLED 2u
#define RENDERER_LAB_V1_KNOWN 3u
#define RENDERER_LAB_V1_ELIGIBLE 2u
#define RENDERER_LAB_V1_SUPPORTED RENDERER_LAB_V1_ELIGIBLE
#define RENDERER_LAB_V1_FALLBACK_UNPROVEN_WRITERS 1u
/* ABI104 layout retained verbatim. Initial state OFF. Only bit 2 is eligible;
 * known bit 1 (T351) returns -2; unknown bits return -1; neither changes state.
 * Request stages only. Apply after CP drain + WaitGpuIdle at present boundary.
 * Capture disabled skips Blackbox116 records and argument packing only.
 * Resource registry maintenance remains active to restore valid recording with
 * live resources on OFF. VA1354, Guard1357, Vulkan, fatal state machine and
 * recovery remain active. Old ring rows can predate an option epoch.
 * Legacy T351 metric slots below remain zero in this variant; no T351 runtime
 * bookkeeping is installed. No constructors/TLS, overlay or driver changes.
 * Snapshot current/epoch is coherent; request/boundaries individually atomic.
 */
typedef struct RendererLabV1Snapshot {
 uint32_t abi_version, struct_size, supported_options, requested_options;
 uint32_t active_options, fallback_reason;
 uint64_t applied_epoch, boundary_count;
 uint64_t evaluated_batches, candidate_ranges, candidate_bytes;
 uint64_t retained_ranges, retained_bytes, omitted_bytes;
 uint64_t detection_ns, bytes_examined;
} RendererLabV1Snapshot;
typedef struct RendererLabV1Capabilities {
 uint32_t abi_version, struct_size, known_options, eligible_options;
 uint32_t requires_idle_boundary, reserved;
} RendererLabV1Capabilities;
int renderer_lab_v1_request(uint32_t options);
int renderer_lab_v1_snapshot(RendererLabV1Snapshot* out,uint32_t out_size);
int renderer_lab_v1_capabilities(RendererLabV1Capabilities* out,uint32_t out_size);
#ifdef __cplusplus
}
static_assert(sizeof(RendererLabV1Snapshot)==RENDERER_LAB_V1_ABI104_SIZE);
#endif
