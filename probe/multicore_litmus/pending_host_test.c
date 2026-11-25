#include "engine.h"
#include "status.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static int cancel(void*p){(void)p;return 1;}
int main(void){uint64_t mask;int cores[2];assert(!mc_init(&mask,cores));
 for(int i=0;i<MC_PHASES;i++){MCResult r;assert(!mc_run(i,100000000,&r,0,0));const char*status=mc_status(i,&r);
#ifdef MC_INJECT_MP
  if(i==0){assert(!strcmp(status,"FAIL")&&r.w[1].mp_bad);puts("PENDING_MP_NEGATIVE_DETECTED");continue;}
#endif
#ifdef MC_INJECT_B2
  if(i==2){assert(!strcmp(status,"FAIL")&&r.w[3].bad);puts("PENDING_B2_NEGATIVE_DETECTED");continue;}
#endif
  assert(!strcmp(status,"SMOKE_SAMPLES"));assert(!r.goal_reached);
  if(i==2){assert(!r.w[2].hits&&r.w[2].misses&&r.w[3].hits);assert(r.w[0].core!=r.w[1].core);}
  else assert(r.w[0].core!=r.w[1].core);
  printf("PENDING_PHASE=%d status=%s writer=%llu reader=%llu samples=%llu hits=%llu\n",i,status,(unsigned long long)r.w[0].iterations,(unsigned long long)r.w[1].iterations,(unsigned long long)r.w[1].samples,(unsigned long long)r.w[i==2?3:1].hits);
 }
 MCResult r;assert(!mc_run(0,100000000,&r,cancel,0));assert(r.cancelled);
 puts("PENDING_LOGIC_PASS hardware_not_tested");}
