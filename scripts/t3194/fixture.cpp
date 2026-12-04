#include "lift_capture_exit.h"
#include "lift_joint_capture.h"
#include "lift_vc_profile.h"
#include <cassert>
#include <cstdio>
#include <cstring>
#include <cerrno>
#include <string>
#include <unistd.h>
static std::string base;static bool disk_failure,path_failure;static unsigned main_opens;
extern "C" FILE* __real_fopen(const char*,const char*);
extern "C" FILE* __wrap_fopen(const char*p,const char*m){if(strstr(p,"joint-main.jsonl")){++main_opens;if(disk_failure)return __real_fopen("/dev/full","w");}return __real_fopen(p,m);}
extern "C" int lift_session_path(char*p,size_t n,const char*name){if(path_failure){errno=ENOENT;return 0;}return snprintf(p,n,"%s-%s",base.c_str(),name)>0;}
extern "C" void lift_frame_begin(uint64_t){}extern "C" void lift_frame_cut(uint64_t,uint64_t){}extern "C" void lift_frame_end(){}
extern "C" int lift_threads_main_absolute(LiftMainAbsolute*p){*p={1,1,1,1,0};return 1;}
extern "C" int lift_vc_present_snapshot(LiftVcPresentSnapshot*p){*p={};return 1;}
static void close_cp(FILE **cp){for(unsigned i=0;i<3;i++){assert(lift_capture_io_close(cp[i])==0);cp[i]=nullptr;}}
static const char* status(){return !lift_capture_exit_closed()?"Pending":lift_capture_exit_error()?"Incompleta":"Guardada";}
int main(int argc,char**argv){assert(argc==4);base=argv[1];bool cp_first=!strcmp(argv[2],"cp-first");disk_failure=!strcmp(argv[3],"ENOSPC");path_failure=!strcmp(argv[3],"path");assert(lift_capture_exit_begin(4));FILE *cp[3];
 for(unsigned i=0;i<3;i++){auto p=base+"-cp"+std::to_string(i);cp[i]=lift_capture_io_open(p.c_str(),"wx");assert(cp[i]);fputs("CP stream",cp[i]);}
 lift_joint_begin(10);lift_joint_present_begin(1,1);lift_joint_admit(1);lift_joint_wait(1);lift_joint_cut(10,0);lift_joint_cut(10,1);
 if(cp_first)close_cp(cp);
 lift_joint_end();assert(!lift_capture_exit_closed());assert(!strcmp(status(),"Pending"));assert(main_opens==0); // Pending presentation must not serialize yet.
 lift_joint_present_end(1,1,0);if(!cp_first){assert(!lift_capture_exit_closed());assert(!strcmp(status(),"Pending"));close_cp(cp);}
 assert(lift_capture_exit_closed());assert(lift_capture_exit_error()==(disk_failure?ENOSPC:path_failure?ENOENT:0));assert(!strcmp(status(),(disk_failure||path_failure)?"Incompleta":"Guardada"));
 unsigned opened=main_opens;lift_joint_end();lift_joint_end();lift_joint_present_end(1,1,0);assert(main_opens==opened);assert(main_opens==(path_failure?0:1));assert(lift_capture_exit_closed());
 lift_capture_exit_presented_revision(100,lift_capture_exit_revision());assert(!lift_capture_exit_poll(2099));assert(lift_capture_exit_poll(2100));printf("PASS %s %s status=%s error=%d stage=%s main_opens=%u repeated_close=1\n",argv[2],argv[3],status(),lift_capture_exit_error(),lift_capture_exit_error_stage(),main_opens);return 0;}
