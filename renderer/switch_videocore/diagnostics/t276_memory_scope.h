#pragma once
#include "lift_memory_trace.h"
namespace T276 {
inline thread_local const char* origin=nullptr;
inline thread_local uint64_t current_tick=0;
struct Origin {const char* previous=origin;Origin(const char*s){origin=s;}~Origin(){origin=previous;}};
struct Scope {
 const char* name;LiftMemoryAttempt attempt{};uint64_t budget,tick,previous_tick;unsigned budget_valid;const char* source;
 Scope(const char*n,uint64_t requested=0,unsigned known=1,int32_t type=-1,uint64_t b=0,unsigned bv=0,const char*src="unknown",uint64_t t=0):name(n),budget(b),tick(t?t:current_tick),previous_tick(current_tick),budget_valid(bv),source(src){
  if(lift_memory_ready()&&!lift_memory_recording())attempt=lift_memory_begin_ex(n,requested,known,0,0,type,b,bv,src,tick);else lift_memory_unobserved(requested);
  if(attempt.id)current_tick=tick;
 }
 void End(int64_t result,uint64_t effective=0,unsigned known=0,int32_t type=-1){if(attempt.id){lift_memory_end(attempt,name,result,effective,known,type,budget,budget_valid,source,tick);attempt.id=0;current_tick=previous_tick;}}
 ~Scope(){End(-125);}
};
}
