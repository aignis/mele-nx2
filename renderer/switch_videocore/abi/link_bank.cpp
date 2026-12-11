/* SPDX-License-Identifier: MIT */
/* Link-only ABI consumer. Never runs GPU or fabricates guest input. */
#include "lift_videocore_abi.h"
#define u128 nx_u128
#include <switch.h>
#undef u128
uint32_t __nx_applet_type=AppletType_Default;
uint32_t __nx_heap_size=0;
/* Typed volatile references keep every ABI entry live without invoking it. */
int (*volatile vc_init_ref)(void*,uint32_t,uint32_t,void*,size_t)=lift_vc_init;
int (*volatile vc_register_ref)(uint32_t,uint32_t,const uint64_t*,const LiftVcBufferAttr*)=lift_vc_register_buffers;
int (*volatile vc_submit_ref)(const LiftVcSpan*,uint32_t,const LiftVcSpan*,uint32_t)=lift_vc_submit_gfx;
int (*volatile vc_present_ref)(uint32_t,uint64_t)=lift_vc_present;
void (*volatile vc_invalidate_ref)(uint64_t,size_t)=lift_vc_invalidate_memory;
void (*volatile vc_shutdown_ref)(void)=lift_vc_shutdown;
int main(void){return !vc_init_ref || !vc_register_ref || !vc_submit_ref || !vc_present_ref || !vc_invalidate_ref || !vc_shutdown_ref;}
