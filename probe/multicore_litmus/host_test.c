#include "engine.h"
#include "status.h"
#include <stdio.h>
#include <assert.h>
#include <string.h>
static int cancel(void*p){(void)p;return 1;}
int main(void){
 uint64_t mask;int cores[2];assert(!mc_init(&mask,cores));
 for(int i=0;i<MC_PHASES;i++){
  MCResult r;assert(!mc_run(i,50000000,&r,0,0));const char*s=mc_status(i,&r);
  uint64_t bad=0;for(int j=0;j<r.workers;j++)bad+=r.w[j].bad+r.w[j].mp_bad;
#ifdef MC_INJECT_B2
  if(i==3){assert(bad && !strcmp(s,"FAIL"));assert(r.w[2].first_kind==2 || r.w[3].first_kind==2);puts("INJECTED_B2_DETECTED");continue;}
#endif

#ifdef MC_INJECT_MP
  if(i==1){assert(bad && !strcmp(s,"FAIL"));assert(r.w[1].first_kind==1);puts("INJECTED_MP_DETECTED");continue;}
#endif
  assert(i==0 || !bad);assert(strcmp(s,"ERROR") && strcmp(s,"NO_PROGRESS") && strcmp(s,"NO_HITS"));
  if(i<3){assert(r.w[0].core!=r.w[1].core);assert(r.goal_reached==(r.w[0].iterations>=MC_TARGET && r.w[1].samples>=MC_TARGET));}
  if(i==3){assert(r.w[0].core!=r.w[1].core);assert(r.w[2].core!=r.w[3].core);assert(r.w[0].core==r.w[2].core && r.w[1].core==r.w[3].core);}
  if(i==6){assert(r.w[0].core==r.w[1].core);assert(r.w[0].priority==0x2c && r.w[1].priority==0x2c);}
 printf("PHASE=%d status=%s n=%llu\n",i,s,(unsigned long long)r.w[0].iterations);
 }
 MCResult r;assert(!mc_run(1,50000000,&r,cancel,0));assert(r.cancelled);assert(!strcmp(mc_status(1,&r),"CANCELLED"));
 MCResult artificial={0};artificial.workers=2;artificial.w[0].iterations=1;artificial.w[1].iterations=1;artificial.w[1].samples=1;assert(!strcmp(mc_status(1,&artificial),"SMOKE_BELOW_1e8"));
 puts("PROBE_LOGIC_PASS platform_simulated hardware_not_tested");return 0;
}
