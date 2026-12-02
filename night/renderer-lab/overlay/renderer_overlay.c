#include "renderer_overlay.h"
#include "../renderer_lab_v1.h"
#include "lift_vc_profile.h"
#include "t8_diag_switches.h"
#include <stdio.h>
#include <stddef.h>
_Static_assert(sizeof(RendererLabV1Snapshot)==104,"ABI1 size");
_Static_assert(offsetof(RendererLabV1Snapshot,applied_epoch)==24,"ABI1 layout");
extern int renderer_lab_v1_request(uint32_t) __attribute__((weak));
extern int renderer_lab_v1_snapshot(RendererLabV1Snapshot*,uint32_t) __attribute__((weak));
extern int lift_vc_profile_snapshot(LiftVcProfile*) __attribute__((weak));
extern int t8_diag_get_breakdown(T8DiagBreakdown*) __attribute__((weak));
extern void t8_phase0_counters(uint64_t*,size_t) __attribute__((weak));
static int last_error;
static int snapshot(RendererLabV1Snapshot *s) {
 if(!renderer_lab_v1_snapshot)return -2;
 int rc=renderer_lab_v1_snapshot(s,sizeof(*s)); if(rc)return rc;
 if(s->abi_version!=1 || s->struct_size!=sizeof(*s) ||
    s->supported_options!=RENDERER_LAB_V1_SUPPORTED ||
    ((s->active_options|s->requested_options)&~RENDERER_LAB_V1_SUPPORTED))return -3;
 return 0;
}
int renderer_overlay_request(uint32_t options) {
 RendererLabV1Snapshot s={0}; int rc;
 if(options&~RENDERER_LAB_V1_SUPPORTED)rc=-1;
 else if((rc=snapshot(&s))==0)rc=renderer_lab_v1_request?renderer_lab_v1_request(options):-2;
 __atomic_store_n(&last_error,rc,__ATOMIC_RELEASE);return rc;
}
int renderer_overlay_toggle(void) {
 RendererLabV1Snapshot s={0};int rc=snapshot(&s);
 if(rc){__atomic_store_n(&last_error,rc,__ATOMIC_RELEASE);return rc;}
 return renderer_overlay_request(s.requested_options^RENDERER_LAB_V1_CHANGED_FLUSH_RANGES);
}
void renderer_overlay_format(char *out,size_t size,uint64_t frame_ns) {
 if(!out||!size)return;
 RendererLabV1Snapshot s={0};LiftVcProfile p={0};T8DiagBreakdown d={0};uint64_t c[11]={0};
 int rc=snapshot(&s); int pv=lift_vc_profile_snapshot?lift_vc_profile_snapshot(&p):-1;
 int dv=t8_diag_get_breakdown?t8_diag_get_breakdown(&d):-1;
 char frame[40]="N/D",principal[40]="N/D",renderer[40]="N/D",scan[40]="N/D",upload[40]="N/D",flush[40]="N/D";
 if(frame_ns)snprintf(frame,sizeof frame,"%.3f",frame_ns/1e6);
 if(!dv){snprintf(principal,sizeof principal,"%.3f",d.game_ms);snprintf(renderer,sizeof renderer,"%.3f",d.cp_ms);}
 if(!pv)snprintf(scan,sizeof scan,"%.3f",p.bytes_hashed/1048576.0);
 if(t8_phase0_counters){t8_phase0_counters(c,11);snprintf(upload,sizeof upload,"%.3f",c[7]/1048576.0);}
 if(!rc && s.active_options)snprintf(flush,sizeof flush,"%.3f",s.retained_bytes/1048576.0);
 snprintf(out,size,"LAB T351 [A/<>] solicitado=%u aplicado=%u epoch=%llu ABIrc=%d reqrc=%d\nConserva TODOS los rangos; NO mejora elegible\nms/frame=%s principal_residual=%s renderer_CP=%s (CPU principal N/D)\nMiB flush_ON=%s scan_total=%s subida_imagen_total=%s",
 s.requested_options,s.active_options,(unsigned long long)s.applied_epoch,rc,__atomic_load_n(&last_error,__ATOMIC_ACQUIRE),frame,principal,renderer,flush,scan,upload);
}
