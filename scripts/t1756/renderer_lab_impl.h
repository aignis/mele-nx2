#pragma once
#include "renderer_lab_state.h"
extern "C" int renderer_lab_v1_request(uint32_t options) {
 if(options&~RENDERER_LAB_V1_SUPPORTED)return -1;
 RendererLab1756::requested.store(options,std::memory_order_release);return 0;
}
extern "C" int renderer_lab_v1_snapshot(RendererLabV1Snapshot* out,uint32_t size) {
 if(!out||size!=sizeof(*out))return -1;
 using namespace RendererLab1756;
 const auto count=ranges.load(std::memory_order_relaxed), total=bytes.load(std::memory_order_relaxed);
 *out={RENDERER_LAB_V1_ABI,sizeof(*out),RENDERER_LAB_V1_SUPPORTED,requested.load(std::memory_order_acquire),
 active.load(std::memory_order_acquire),RENDERER_LAB_V1_FALLBACK_UNPROVEN_WRITERS,
 epoch.load(std::memory_order_acquire),boundaries.load(std::memory_order_relaxed),
 batches.load(std::memory_order_relaxed),count,total,count,total,0,detection_ns.load(std::memory_order_relaxed),0};
 return 0;
}
