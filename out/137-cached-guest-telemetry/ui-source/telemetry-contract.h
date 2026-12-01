/* T1715 (137) shared C ABI v2 (guest Scan XXH3 + staging OnUploadStaged XXH3). No profiler dependency. */
#ifndef ME1_CACHED_TELEMETRY_H
#define ME1_CACHED_TELEMETRY_H
#include <stdint.h>
#include <stddef.h>
#ifdef __cplusplus
extern "C" {
#endif

#define ME1_CACHED_ABI_V1 1u
#define ME1_CACHED_ABI_V2 2u
#define ME1_CACHED_UNKNOWN UINT32_MAX

/* Vulkan memoryTypeIndex and VkMemoryPropertyFlags, actual selected allocations.
 * UNKNOWN is not a guessed type; mixed allocation types must report UNKNOWN.
 * effective is nonzero iff all Upload allocations are cached.
 * fallback is nonzero if requested Upload cached allocation was unavailable.
 * xxh3_bytes is monotonic bytes actually passed to XXH3 in OnUploadStaged, even when OFF.
 * guest_xxh3_bytes is monotonic bytes actually read by XXH3 in Scan (guest memory), even when OFF.
 * frames is monotonic completed renderer frames; captured in the exact same snapshot as both byte counters.
 * Single coherent snapshot, serialized by renderer; no torn multiword reads.
 */
typedef struct Me1CachedTelemetryV2 {
 uint32_t abi, requested, effective, fallback;
 uint32_t upload_type, upload_flags, download_type, download_flags;
 uint64_t xxh3_bytes, frames, guest_xxh3_bytes;
} Me1CachedTelemetryV2;

/* Legacy v1 struct retained only for unchanged 135 runtime_lift.o compatibility (abi == ME1_CACHED_ABI_V1).
 * New 137 UI and renderer integration must use Me1CachedTelemetryV2 and me1_cached_snapshot_v2.
 */
typedef struct Me1CachedTelemetry {
 uint32_t abi, requested, effective, fallback;
 uint32_t upload_type, upload_flags, download_type, download_flags;
 uint64_t xxh3_bytes, frames;
} Me1CachedTelemetry;

/* Renderer implements:
 * - me1_cached_configure: accept only before allocation/guest; reject late calls.
 * - me1_cached_snapshot_v2: required v2 snapshot (abi == ME1_CACHED_ABI_V2).
 * - me1_cached_snapshot: optional v1 compatibility wrapper (abi == ME1_CACHED_ABI_V1) for unchanged 135 runtime_lift.o.
 * Return 1 on acceptance/snapshot, 0 on failure; snapshot writes no partial data.
 */
int me1_cached_configure(unsigned requested);
int me1_cached_snapshot_v2(Me1CachedTelemetryV2 *out);
int me1_cached_snapshot(Me1CachedTelemetry *out);

/* UI implements: call from existing pre-guest selector, then freeze before guest.
 * select accepts 0/1 only; frozen selection rejects changes. Default is OFF.
 */
int me1_cached_ui_boot_selector(void *pad_state); /* Switch only, existing PadState */
int me1_cached_ui_select(unsigned requested);
int me1_cached_ui_freeze(void);
void me1_cached_ui_choice_line(char *out, size_t size);
void me1_cached_ui_window(void);
void me1_cached_ui_line(char *out, size_t size);

#ifdef __cplusplus
}
#endif
#endif
