/* T1692 / T1690 shared C ABI v1. No profiler dependency. */
#ifndef ME1_CACHED_TELEMETRY_H
#define ME1_CACHED_TELEMETRY_H
#include <stdint.h>
#include <stddef.h>
#ifdef __cplusplus
extern "C" {
#endif
#define ME1_CACHED_ABI 1u
#define ME1_CACHED_UNKNOWN UINT32_MAX
/* Vulkan memoryTypeIndex and VkMemoryPropertyFlags, actual selected allocations.
 * UNKNOWN is not a guessed type. Effective means all Upload allocations cached.
 * fallback is nonzero if requested Upload cached allocation was unavailable.
 * xxh3_bytes is monotonic bytes actually passed to XXH3, even when OFF.
 * frames is monotonic completed renderer frames; same snapshot as bytes.
 * Single coherent snapshot, serialized by renderer; no torn multiword reads.
 */
typedef struct Me1CachedTelemetry {
 uint32_t abi, requested, effective, fallback;
 uint32_t upload_type, upload_flags, download_type, download_flags;
 uint64_t xxh3_bytes, frames;
} Me1CachedTelemetry;
/* Renderer implements: configure only before allocation/guest; reject late calls.
 * Return 1 on acceptance/snapshot, 0 on failure; snapshot writes no partial data.
 */
int me1_cached_configure(unsigned requested);
int me1_cached_snapshot(Me1CachedTelemetry *out);
/* UI implements: call from existing pre-guest selector, then freeze before guest.
 * select accepts 0/1 only; frozen selection rejects changes. Default is OFF.
 */
int me1_cached_ui_boot_selector(void *pad_state); /* Switch only, existing PadState */
int me1_cached_ui_select(unsigned requested);
int me1_cached_ui_freeze(void);
void me1_cached_ui_choice_line(char *out,size_t size);
void me1_cached_ui_window(void);
void me1_cached_ui_line(char *out,size_t size);
#ifdef __cplusplus
}
#endif
#endif
