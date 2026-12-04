#include "lift_joint_capture.h"
#include "lift_vc_profile.h"
#include <atomic>
#include <cstring>
static bool cpu_error;
extern "C" void bank_mode(const char* m){cpu_error=std::strcmp(m,"cpuerror")==0;}
static std::atomic<uint64_t> present{1};
extern "C" int lift_threads_main_absolute(LiftMainAbsolute* p){static uint64_t ticks=100,wall=1000000;*p={7,ticks,31250000,wall,cpu_error&&ticks==110?-5:0};ticks+=10;wall+=1000000;return 1;}
extern "C" int lift_vc_present_snapshot(LiftVcPresentSnapshot* p){*p={};p->generation=1;p->present_id=present.load()-1;p->state=1;return 1;}
extern "C" void bank_present_begin(uint64_t id){present=id;lift_joint_present_begin(1,id);}
static void bank_close_present();
extern "C" void bank_present_end(){lift_joint_present_end(1,present,1);bank_close_present();}

#include "lift_capture_exit.h"
#include <cstdio>
static FILE* present_trace;
extern "C" const char* lift_session_build(){return "0123456789abcdef0123456789abcdef";}
extern "C" const char* lift_session_run(){return "abcdef0123456789abcdef0123456789";}
extern "C" void lift_session_log_line(const char* m){fprintf(stderr,"%s\n",m);}
extern "C" int lift_scene_read_guest(void*,uint64_t,void*,size_t){return 0;}
extern "C" const void* lift_scene_layout(){return nullptr;}
extern "C" int lift_scene_anchors(){return 0;}
extern "C" int lift_capture_present_trace_adopt(){present_trace=std::fopen("sdmc:/switch/present-waits.jsonl","w");return lift_capture_io_adopt(present_trace);}
static bool present_close_pending;
extern "C" void lift_vc_present_close(){present_close_pending=true;}
static void bank_close_present(){if(present_close_pending&&present_trace){lift_capture_io_close(present_trace);present_trace=nullptr;}}
