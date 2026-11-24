/* SPDX-License-Identifier: MIT */
#ifndef LIFT_MEMORY_METRICS_H
#define LIFT_MEMORY_METRICS_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
#define LIFT_MEMORY_MAX_HEAPS 16
typedef struct {
 uint64_t size_bytes,flags,vk_device_memory_count,vma_allocation_count;
 uint64_t block_bytes,allocation_bytes,unused_range_count,largest_unused_range_bytes;
} LiftVcMemoryHeap;
typedef struct {
 uint64_t sample_id,context_id,gpu_submit_id,tick_ns,collection_ns,collection_total_ns,collection_max_ns;
 uint64_t publication_drops,collection_failures;
 uint64_t vk_device_memory_count_vma_owned,vma_allocation_count;
 uint64_t block_bytes,allocation_bytes,max_memory_allocation_count;
 uint32_t heap_count,selection_counters_available;
 LiftVcMemoryHeap heaps[LIFT_MEMORY_MAX_HEAPS];
} LiftVcMemorySample;
/* Bounded latest-snapshot read: 1 valid, 0 not yet sampled, -2 busy.
 * VMA blockCount counts actual VkDeviceMemory objects owned by this allocator.
 * VmaAllocation objects include dedicated allocations and pooled suballocations;
 * they are NOT Vulkan memory allocations. External/non-VMA memory is not counted.
 * Samples are observations over a collection interval, not atomic global budgets.
 */
int lift_vc_memory_snapshot(LiftVcMemorySample *out);
#ifdef __cplusplus
}
#endif
#endif
