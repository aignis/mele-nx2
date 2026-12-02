#pragma once
#include "renderer_lab_state.h"
namespace RendererLabV1 {
constinit std::atomic<uint32_t> requested{0};
constinit std::atomic<uint64_t> current{0};
}
extern "C" int renderer_lab_v1_request(uint32_t options) {
 if(options&~RENDERER_LAB_V1_SUPPORTED)return -1;
 RendererLabV1::requested.store(options,std::memory_order_release);return 0;
}
extern "C" int renderer_lab_v1_snapshot(RendererLabV1Snapshot* out,uint32_t bytes) {
 if(!out||bytes!=sizeof(*out))return -1;
 const auto word=RendererLabV1::current.load(std::memory_order_acquire);
 *out={RENDERER_LAB_V1_ABI,sizeof(*out),RENDERER_LAB_V1_SUPPORTED,
 RendererLabV1::requested.load(std::memory_order_acquire),uint32_t(word),0,word>>32,0};return 0;
}
