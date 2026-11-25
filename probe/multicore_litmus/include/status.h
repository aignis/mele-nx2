#pragma once
#include "engine.h"
static inline const char *mc_status(int phase,const MCResult*r){
 if(r->error)return "ERROR";
 if(r->cancelled)return "CANCELLED";
 uint64_t bad=0,mp=0;for(int i=0;i<r->workers;i++){bad+=r->w[i].bad;mp+=r->w[i].mp_bad;}
#ifdef MC_T38_PENDING
 if(bad||mp)return "FAIL";
 for(int i=0;i<r->workers;i++)if(!r->w[i].iterations)return "NO_PROGRESS";
 if(phase==2 && !r->w[3].hits)return "NO_HITS";
 if(phase!=2 && !r->w[1].samples)return "NO_SAMPLES";
 return "SMOKE_SAMPLES";
#else
 if(phase==0 && mp)return "WEAK_WITNESS";
 if(bad||mp)return "FAIL";
 if(phase==6)return r->w[0].iterations||r->w[1].iterations?(r->preemption?"SWITCHING_OBSERVED":"NONE_OBSERVED"):"NO_PROGRESS";
 for(int i=0;i<r->workers;i++)if(!r->w[i].iterations)return "NO_PROGRESS";
 if(phase==3 && (!r->w[2].hits || !r->w[3].hits))return "NO_HITS";
 if(phase<3 && !r->w[1].samples)return "NO_SAMPLES";
 if(phase==0)return "WEAK_NO_WITNESS";
 if(phase<3)return r->goal_reached?"PASS_1e8":"SMOKE_BELOW_1e8";
 return "PASS_SAMPLES";
#endif
}
