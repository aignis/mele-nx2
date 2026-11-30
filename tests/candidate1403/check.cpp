#include "gc1403.h"
#include <cassert>
#include <cstdio>
using namespace Recovery1403;
int main(){
 for(uint64_t q : {0ull,100ull,600ull,2300ull,2560ull,3200ull})for(unsigned mode=0;mode<3;++mode){
  auto t=Compute(q*MiB,mode);assert(t.trigger<=t.pressure && t.pressure<=t.critical);
  assert(t.trigger<=Sub(q*MiB,600*MiB) && t.pressure<=Sub(q*MiB,400*MiB) && t.critical<=Sub(q*MiB,200*MiB));
 }
 auto t=Compute(2300*MiB,0);assert(t.trigger==1700*MiB && t.pressure==1900*MiB && t.critical==2100*MiB);
 t=Compute(3200*MiB,2);assert(t.trigger==2600*MiB && t.pressure==2800*MiB && t.critical==3000*MiB);
 auto all=Compute(3200*MiB,0),host=Compute(2300*MiB,0);
 Thresholds logical{1900*MiB,2050*MiB,2200*MiB};
 auto levels=Classify(2600*MiB-1,1700*MiB-1,1900*MiB-1,all,host,logical);assert(!levels.trigger);
 levels=Classify(2600*MiB,0,0,all,host,logical);assert(levels.trigger && !levels.pressure);
 levels=Classify(0,1900*MiB,0,all,host,logical);assert(levels.trigger && levels.pressure && levels.host_pressure && !levels.critical);
 levels=Classify(0,0,2200*MiB,all,host,logical);assert(levels.critical && !levels.host_pressure);
 levels=Classify(3000*MiB,0,0,all,host,logical);assert(levels.critical);
 levels=Classify(0,2100*MiB,0,all,host,logical);assert(levels.critical);
 puts("PASS ordered thresholds, minimum headroom, presets, quota saturation");
}
