// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#ifdef T8_GC_PREVENTIVE
#include <atomic>
#include <cstdint>
#include <type_traits>
#include "video_core/renderer_vulkan/vk_common.h"
#include <vk_mem_alloc.h>
#include "lift_trace_sink.h"
namespace T8::Coverage {
inline std::atomic<uint64_t> last_gc_submit{0};
inline uint64_t exposure_pipeline=0; // unique CP producer, scoped around synchronous DMA sync
inline uint64_t next_exposure=0, exposure_id=0;
template<class H> uint64_t bits(H handle) {
 if constexpr(std::is_pointer_v<H>) return reinterpret_cast<uintptr_t>(handle);
 else return static_cast<uint64_t>(handle);
}
template<class P> void emit(uint32_t kind,const P& p) {
 (void)lift_session_trace_emit(kind,last_gc_submit.load(std::memory_order_relaxed),0,&p,sizeof p);
}
#pragma pack(push,1)
struct Release { uint32_t id; uint64_t gen,gc_id,retire_submit; uint32_t cause; uint64_t allocation_bytes,block_bytes,memory; uint32_t dedicated; };
struct ImageAllocation { uint64_t image,allocation,bytes,block_bytes,memory; uint32_t usage,width,height,depth,levels,layers,samples,format,dedicated; };
struct Texture { uint64_t uid,image,address,guest_bytes; uint32_t phase,roles,usage,cause; };
struct Pipeline { uint64_t handle; uint32_t phase,compute,uses_dma,stages; };
struct Exposure { uint64_t exposure,pipeline,ranges,requested_bytes; uint32_t phase,uses_dma; };
struct DmaBuffer { uint64_t exposure,pipeline; uint32_t id; uint64_t generation,bytes; uint32_t first; };
struct CleanAge { uint64_t submit,threshold; uint64_t bytes[5]; uint64_t count[5]; };
#pragma pack(pop)
inline VmaAllocationInfo2 allocation_info(VmaAllocator allocator,VmaAllocation allocation) {
 VmaAllocationInfo2 info{};if(allocator && allocation)vmaGetAllocationInfo2(allocator,allocation,&info);return info;
}
template<class I> ImageAllocation image_info(const I &image) {
 const auto info=allocation_info(image.allocator,image.allocation);
 return {bits(static_cast<VkImage>(image.image)),bits(image.allocation),info.allocationInfo.size,info.blockSize,bits(info.allocationInfo.deviceMemory),static_cast<uint32_t>(image.image_ci.usage),image.image_ci.extent.width,image.image_ci.extent.height,image.image_ci.extent.depth,image.image_ci.mipLevels,image.image_ci.arrayLayers,static_cast<uint32_t>(image.image_ci.samples),static_cast<uint32_t>(image.image_ci.format),info.dedicatedMemory};
}
template<class I> void texture(const I& image,uint32_t phase,uint32_t cause=2) {
 const uint32_t roles=image.usage.texture | (image.usage.storage<<1) | (image.usage.render_target<<2) | (image.usage.depth_target<<3) | (image.usage.vo_surface<<4);
 Texture e{image.image_uid,image.backing?bits(static_cast<VkImage>(image.backing->image.image)):0,image.info.guest_address,image.info.guest_size,phase,roles,static_cast<uint32_t>(image.usage_flags),cause};emit(19,e);
}
template<class P> void pipeline(const P& pipe,uint32_t phase) {
 uint32_t dma=0,stages=0;
 if(phase==0)for(const auto *stage:pipe.GetStages())if(stage){dma|=stage->uses_dma;++stages;}
 Pipeline e{bits(static_cast<VkPipeline>(pipe.Handle())),phase,pipe.IsCompute(),phase==0?dma:UINT32_MAX,stages};emit(20,e);
}
struct ExposureScope {
 uint64_t previous_pipeline,previous_id;
 Exposure event;
 ExposureScope(uint64_t pipeline,bool dma):previous_pipeline(exposure_pipeline),previous_id(exposure_id),event{++next_exposure,pipeline,0,0,0,uint32_t(dma)} {
  exposure_pipeline=pipeline;exposure_id=event.exposure;emit(21,event);
 }
 void range(uint64_t bytes){++event.ranges;event.requested_bytes+=bytes;}
 ~ExposureScope(){event.phase=1;emit(21,event);exposure_pipeline=previous_pipeline;exposure_id=previous_id;}
};
}
#endif
