#include "lift_instrumentation.h"
#include "t8_diag_switches.h"
#include "t487_gpu_passes.h"
#include <cassert>
#include <cstdio>
unsigned captured;
extern "C" void t8_diag_capture_pm4_one_frame(){++captured;}
extern "C" int t537_bink_active(){return 0;}
int main(){lift_instrumentation_set(1);T8DiagBreakdown b{};assert(t8_diag_get_breakdown(&b)<0);assert(t8_diag_dump_snapshot()<0);assert(!T487::Request("disabled"));assert(T487::state==0 && captured==0);lift_instrumentation_set(0);assert(t8_diag_get_breakdown(&b)<0);assert(t8_diag_dump_snapshot()==0);assert(T487::state==2 && captured==1);puts("PASS actual explicit capture requires full, light rejects before arming, full requests T487/PM4");}
