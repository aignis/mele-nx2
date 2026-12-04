#include "lift_joint_capture.h"
#include "lift_vc_profile.h"
#include <atomic>
static std::atomic<uint64_t> present{1};
extern "C" int lift_threads_main_absolute(LiftMainAbsolute* p){static uint64_t ticks=100,wall=1000000;*p={7,ticks,31250000,wall,0};ticks+=10;wall+=1000000;return 1;}
extern "C" int lift_vc_present_snapshot(LiftVcPresentSnapshot* p){*p={};p->generation=1;p->present_id=present.load()-1;p->state=1;return 1;}
extern "C" void bank_present_begin(uint64_t id){present=id;lift_joint_present_begin(1,id);}
extern "C" void bank_present_end(){lift_joint_present_end(1,present,1);}
