#pragma once
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
#define RENDERER_LAB_V1_ABI 1u
#define RENDERER_LAB_V1_QUIET_DIAGNOSTICS 1u
#define RENDERER_LAB_V1_SUPPORTED 1u
/* All options OFF on process start. request only stages a mask; no resource or
 * driver state is changed by the caller. Unknown bits: -1 and no update.
 * Renderer applies pending mask after WaitGpuIdle at present boundary.
 * QUIET skips Blackbox116 recording and VA1354 emission only; fatal Dump,
 * Journal115, recovery, VA Add/Guest/Retire, guard and Vulkan remain active.
 * No reset on OFF: restored recording resumes existing bounded rings/table.
 * Fatal rings may contain rows from earlier epochs; never claim fresh coverage.
 * UI may call request/snapshot on any thread; it must display requested/active
 * separately and log epoch/options per run. No startup or TLS initialization.
 * Metrics: reuse existing lift_vc_profile/HUD measurement validity contracts;
 * these fields report option application only, never diagnostic time or FPS.
 * Physical A/B >=60s same scene required for savings / 5 percent gate.
 */
typedef struct RendererLabV1Snapshot {
 uint32_t abi_version, struct_size, supported_options, requested_options;
 uint32_t active_options, reserved;
 uint64_t applied_epoch, boundary_count;
} RendererLabV1Snapshot;
int renderer_lab_v1_request(uint32_t options);
/* out_size must equal sizeof(RendererLabV1Snapshot); null/bad size => -1. */
int renderer_lab_v1_snapshot(RendererLabV1Snapshot* out, uint32_t out_size);
#ifdef __cplusplus
}
#endif
