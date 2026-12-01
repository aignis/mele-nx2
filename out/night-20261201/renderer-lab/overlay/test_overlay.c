#include "renderer_overlay.h"
#include "lift_overlay.h"
#include "../renderer_lab_v1.h"
#include "lift_vc_profile.h"
#include "t8_diag_switches.h"
#include <assert.h>
#include <string.h>
#include <stdio.h>
static RendererLabV1Snapshot state={.abi_version=1,.struct_size=104,.supported_options=1};
static int requests,fail;
int renderer_lab_v1_snapshot(RendererLabV1Snapshot *p,uint32_t n){if(!p||n!=sizeof(*p))return -1;if(fail)return fail;*p=state;return 0;}
int renderer_lab_v1_request(uint32_t o){if(o&~1u)return -1;requests++;state.requested_options=o;return 0;}
int lift_vc_profile_snapshot(LiftVcProfile *p){*p=(LiftVcProfile){.bytes_hashed=2*1048576};return 0;}
int t8_diag_get_breakdown(T8DiagBreakdown *p){*p=(T8DiagBreakdown){.game_ms=10,.cp_ms=3};return 0;}
void t8_phase0_counters(uint64_t *p,size_t n){assert(n==11);p[7]=3*1048576;}
int main(void){
 char out[1024],tiny[1],guard[104];memset(guard,0x55,sizeof guard);
 assert(renderer_lab_v1_snapshot(0,104)==-1);assert(renderer_lab_v1_snapshot((void*)guard,103)==-1);for(unsigned i=0;i<104;i++)assert(guard[i]==0x55);
 LiftOverlay s;lift_overlay_init(&s);assert(!requests && !state.requested_options && !state.active_options);
 renderer_overlay_format(out,sizeof out,16000000);assert(strstr(out,"solicitado=0 aplicado=0"));assert(strstr(out,"ms/frame=16.000"));assert(strstr(out,"scan_total=2.000 subida_imagen_total=3.000"));assert(strstr(out,"flush_ON=N/D"));
 assert(renderer_overlay_request(2)==-1 && requests==0);
 uint32_t chord=OVERLAY_ZL|OVERLAY_ZR|OVERLAY_MINUS;lift_overlay_input(&s,chord,1);lift_overlay_input(&s,chord,1000000001);assert(s.open);lift_overlay_input(&s,0,1000000002);
 s.selected=6;lift_overlay_input(&s,OVERLAY_A,1000000003);assert(state.requested_options==1 && state.active_options==0 && requests==1);
 renderer_overlay_format(out,sizeof out,1);assert(strstr(out,"solicitado=1 aplicado=0"));
 /* Fake renderer boundary: only provider applies; UI never invokes a boundary. */
 state.active_options=state.requested_options;state.applied_epoch++;state.retained_bytes=1048576;renderer_overlay_format(out,sizeof out,1);assert(strstr(out,"flush_ON=1.000"));
 lift_overlay_input(&s,0,1000000004);lift_overlay_input(&s,OVERLAY_LEFT,1000000005);assert(!state.requested_options && state.active_options==1);
 state.active_options=0;state.applied_epoch++;assert(!renderer_overlay_request(0));
 state.abi_version=2;assert(renderer_overlay_toggle()==-3);state.abi_version=1;state.struct_size=96;assert(renderer_overlay_request(0)==-3);state.struct_size=104;fail=-7;assert(renderer_overlay_toggle()==-7);fail=0;
 renderer_overlay_format(tiny,1,0);assert(!tiny[0]);renderer_overlay_format(0,0,0);
 puts("PASS ABI104 errors OFF chord request/apply separation mock-boundary OFF metrics units truncation");
}
