#pragma once
#include "renderer_lab_state.h"
extern "C" int renderer_lab_v1_request(uint32_t options) {
 if(options&~RENDERER_LAB_V1_KNOWN)return -1;
 if(options&~RENDERER_LAB_V1_ELIGIBLE)return -2;
 RendererLabBlackbox::requested.store(options,std::memory_order_release);return 0;
}
extern "C" int renderer_lab_v1_snapshot(RendererLabV1Snapshot* out,uint32_t size) {
 if(!out||size!=sizeof(*out))return -1;
 const auto value=RendererLabBlackbox::current.load(std::memory_order_acquire);
 *out={RENDERER_LAB_V1_ABI,sizeof(*out),RENDERER_LAB_V1_ELIGIBLE,RendererLabBlackbox::requested.load(std::memory_order_acquire),uint32_t(value),0,value>>32,RendererLabBlackbox::boundaries.load(std::memory_order_relaxed)};return 0;
}
extern "C" int renderer_lab_v1_capabilities(RendererLabV1Capabilities* out,uint32_t size) {
 if(!out||size!=sizeof(*out))return -1;
 *out={RENDERER_LAB_V1_ABI,sizeof(*out),RENDERER_LAB_V1_KNOWN,RENDERER_LAB_V1_ELIGIBLE,RENDERER_LAB_V1_ELIGIBLE,0};return 0;
}
