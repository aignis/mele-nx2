// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <algorithm>
#include <atomic>
#include <mutex>
#include <vk_mem_alloc.h>
#include "lift_memory_metrics.h"
#include "lift_trace_sink.h"
static_assert(sizeof(LiftVcMemorySample)==1144,"5b memory sample ABI v1");
#include "t8_frame_profile.h"
namespace T8::MemoryMetrics {
static_assert(VK_MAX_MEMORY_HEAPS==LIFT_MEMORY_MAX_HEAPS);
// Read allocator-owned counts, not fallback heap budgets. No I/O or allocation.
inline LiftVcMemorySample Collect(VmaAllocator allocator,uint64_t sample_id,uint64_t submit_id) {
 LiftVcMemorySample out{};
 const uint64_t start=T8::Profile::Now();
 VmaTotalStatistics stats{};
 const VkPhysicalDeviceMemoryProperties *memory=nullptr;
 const VkPhysicalDeviceProperties *properties=nullptr;
 vmaCalculateStatistics(allocator,&stats);
 vmaGetMemoryProperties(allocator,&memory);
 vmaGetPhysicalDeviceProperties(allocator,&properties);
 out.sample_id=sample_id;out.gpu_submit_id=submit_id;out.tick_ns=start;
 out.vk_device_memory_count_vma_owned=stats.total.statistics.blockCount;
 out.vma_allocation_count=stats.total.statistics.allocationCount;
 out.block_bytes=stats.total.statistics.blockBytes;
 out.allocation_bytes=stats.total.statistics.allocationBytes;
 out.max_memory_allocation_count=properties?properties->limits.maxMemoryAllocationCount:0;
 out.heap_count=memory?std::min<uint32_t>(memory->memoryHeapCount,LIFT_MEMORY_MAX_HEAPS):0;
 for(uint32_t i=0;i<out.heap_count;i++) {
  const auto &h=stats.memoryHeap[i];
  out.heaps[i]={memory->memoryHeaps[i].size,memory->memoryHeaps[i].flags,
   h.statistics.blockCount,h.statistics.allocationCount,h.statistics.blockBytes,
   h.statistics.allocationBytes,h.unusedRangeCount,h.unusedRangeSizeMax};
 }
 out.collection_ns=T8::Profile::Now()-start;
 return out;
}
class Store {
 std::mutex mutex;
 LiftVcMemorySample latest{};
public:
 bool Publish(const LiftVcMemorySample& sample) {
  std::unique_lock lock(mutex,std::try_to_lock);if(!lock.owns_lock())return false;
  latest=sample;return true;
 }
 int Read(LiftVcMemorySample& sample) {
  std::unique_lock lock(mutex,std::try_to_lock);if(!lock.owns_lock())return -2;
  sample=latest;return latest.sample_id!=0;
 }
 void Reset(){std::lock_guard lock(mutex);latest={};}
};
inline Store snapshots;
inline std::atomic<uint64_t> next_context_id{};
// One Context/one serialized backend producer. Neither sampler nor this observer
// walks an LRU or changes victim selection. E3's selection counters attach later.
struct Sampler {
 static constexpr uint64_t SubmitInterval=16;
 uint64_t context_id=next_context_id.fetch_add(1,std::memory_order_relaxed)+1;
 uint64_t samples{},last_submit{},total_ns{},max_ns{},drops{},failures{};
 void Sample(VmaAllocator allocator,uint64_t submit_id,bool force=false) noexcept {
  if(!allocator || (!force && samples && submit_id-last_submit<SubmitInterval))return;
  try {
   auto sample=Collect(allocator,++samples,submit_id);last_submit=submit_id;sample.context_id=context_id;
   total_ns+=sample.collection_ns;max_ns=std::max(max_ns,sample.collection_ns);
   sample.collection_total_ns=total_ns;sample.collection_max_ns=max_ns;
   sample.publication_drops=drops;sample.collection_failures=failures;
   if(!snapshots.Publish(sample))++drops;
   // Kind 15 uses the backend submit clock, distinct from E3 GC submit.
   (void)lift_session_trace_emit(15,submit_id,sample.tick_ns,&sample,sizeof(sample));
  }catch(...){++failures;}
 }
};
}
