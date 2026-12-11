#include "lift_joint_capture.h"
#include "lift_vc_profile.h"
#include "lift_frame_accounting.h"
#include "lift_capture_context.h"
#include "lift_capture_exit.h"
#include <cassert>
#include <cstdio>
static unsigned step;static uint64_t wall=1,cpu=10;
extern "C" const char* lift_session_build(){return "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";}
extern "C" const char* lift_session_run(){return "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb";}
extern "C" int lift_session_path(char* p,size_t n,const char* name){snprintf(p,n,"%s",name);return 1;}
extern "C" uint64_t r0seg_generation_value(){return 8;}
extern "C" void lift_r0v3_request_capture(){}
extern "C" int lift_scene_observe(unsigned,uint64_t,uint64_t,uint64_t,uint64_t){return 1;}
extern "C" int lift_threads_main_absolute(LiftMainAbsolute* p){*p={7,cpu,1000000000,wall,0};return 1;}
extern "C" int lift_vc_present_snapshot(LiftVcPresentSnapshot* p){*p={};p->generation=9;p->present_id=step;p->state=1;return 1;}
extern "C" int lift_threads_frame_main(LiftFrameThread* p,int){*p={7,7,1,cpu,1000000000,wall,wall,-1,0,0};return 1;}
extern "C" int lift_threads_frame_one(uint32_t,int32_t,int32_t,uint64_t,LiftFrameThread* p){return lift_threads_frame_main(p,0);}
extern "C" int lift_threads_frame_all(LiftFrameThread* p,size_t){lift_threads_frame_main(p,0);return 1;}
int main(){assert(lift_capture_mark_prepare(2,999));lift_capture_mark_commit();assert(lift_capture_exit_begin(1));lift_joint_begin(999);lift_joint_cut(999,0);
for(step=1;step<=3;step++){lift_joint_admit(100+step);lift_joint_present_begin(9,step);lift_joint_wait(100+step);auto token=lift_frame_wait_begin(LF_TIMER);wall+=100;cpu+=10;lift_frame_wait_end(token);lift_joint_cut(999,step);if(step==3){lift_joint_end();assert(!lift_capture_exit_closed());}lift_joint_present_end(9,step,1);}
assert(lift_capture_exit_closed());assert(!lift_capture_exit_error());lift_joint_end();puts("PASS identity, E1 collector and deferred real close");}
