#include "lift_capture_exit.h"
#include "t3018_profile.h"
#include "t3116_segments.h"
#include <cassert>
#include <cstring>
#include <cstdio>
#include <string>
#include <unistd.h>
#include <cstdlib>
int main(int argc,char**argv){assert(argc==3);bool fail=!strcmp(argv[2],"failure");bool empty=!strcmp(argv[2],"empty");std::string base=argv[1];assert(lift_capture_exit_begin(3));r0p_configure(6);r0p_begin(base.c_str());r0seg_begin(base.c_str(),1);
 if(!empty)r0seg_switch(1,1,1);
 for(unsigned i=0;i<3;i++){r0seg_frame();r0p_frame();}
 assert(!lift_capture_exit_poll(99999));assert(!lift_capture_exit_closed());lift_capture_exit_presented(0);assert(!lift_capture_exit_poll(99999));
 if(fail){setenv("T3173_FULL","1",1);}
 r0p_end(); // Real CPU + profile writers; segments still pending.
 assert(!lift_capture_exit_closed());assert(!lift_capture_exit_poll(99999));r0seg_end();assert(lift_capture_exit_closed());
 assert((lift_capture_exit_error()!=0)==(fail||empty));assert(strstr(lift_capture_exit_text(),(fail||empty)?"ERROR":"CERRADO"));int cause=lift_capture_exit_error();
 lift_capture_exit_presented(100000);assert(!lift_capture_exit_poll(101999));assert(lift_capture_exit_poll(102000));assert(cause==lift_capture_exit_error());r0seg_end();assert(lift_capture_exit_closed());
 printf("PASS real writers %s cause=%d stage=%s all_closed=1\n",argv[2],cause,lift_capture_exit_error_stage());return 0;}
