#include "guest_context.h"
#include <assert.h>
#include <stdio.h>
_Thread_local LiftGuestContext lift_host_main_context_v2;
_Thread_local LiftGuestContext *lift_host_active_context_v2;
extern void context_probe(uint64_t *,uint64_t);
int main(void){
 LiftGuestContext other={0};
 for(unsigned active=0;active<2;active++)for(unsigned flags=0;flags<16;flags++){
  uint64_t out[5]={0},nzcv=(uint64_t)flags<<28;
  lift_host_active_context_v2=active?&other:0;
  context_probe(out,nzcv);
  assert(out[0]==11 && out[1]==22 && out[2]==(uintptr_t)(active?&other:&lift_host_main_context_v2) && out[3]==33 && out[4]==nzcv);
 }
 puts("PASS 32 runtime ABI2 helper cases: active/fallback context, NZCV, x4/x5/x16 preserved, x6 output");
}
