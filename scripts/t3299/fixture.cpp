#include "lift_joint_capture.h"
#include "lift_frame_accounting.h"
#include "lift_vc_profile.h"
#include <cstdio>
#include <cstring>
#include <cassert>
#include <cstdint>
static uint64_t wall=1000,ticks=100,last=0;static const char* mode;static FILE* events;static unsigned seq;
extern "C" const char* lift_session_build(){return "11111111111111111111111111111111";}
extern "C" const char* lift_session_run(){return "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";}
extern "C" int lift_session_path(char*p,size_t n,const char*name){snprintf(p,n,"%s",name);return 1;}
extern "C" FILE* lift_capture_io_open(const char*p,const char*m){return fopen(p,m);}
extern "C" int lift_capture_io_close(FILE*f){return fclose(f);}
extern "C" void lift_capture_io_fail(const char*,int){}
extern "C" void lift_capture_io_report(const char*,int){}
extern "C" int lift_capture_write_identity(FILE*f){return fprintf(f,"{\"kind\":\"identity\",\"schema\":1,\"build\":\"%s\",\"run\":\"%s\",\"marker\":{\"tramo\":1,\"timestamp_ns\":1000},\"capture\":1000,\"generation\":1}\n",lift_session_build(),lift_session_run())>0;}
extern "C" uint64_t lift_r0v3_done3_cut_count() noexcept{return 3;}
extern "C" void lift_vc_present_close(){}
extern "C" int lift_threads_main_absolute(LiftMainAbsolute*p){*p={7,ticks,1000000000,wall,0};return 1;}
extern "C" int lift_vc_present_snapshot(LiftVcPresentSnapshot*p){*p={};p->generation=1;p->present_id=last;p->state=1;return 1;}
extern "C" int lift_threads_frame_main(LiftFrameThread*p,int){*p={7,7,1,ticks,1000000000,wall,wall,-1,0,0,0,-1};return 1;}
extern "C" int lift_threads_frame_one(uint32_t,int32_t,int32_t,uint64_t,LiftFrameThread*p){return lift_threads_frame_main(p,0);}
extern "C" int lift_threads_frame_all(LiftFrameThread*p,size_t){lift_threads_frame_main(p,0);p[1]={8,8,1,ticks*2,1000000000,wall,wall,-2,2,0,0,2};if(!strcmp(mode,"alias"))p[1].tid=7;return 2;}
int main(int argc,char**argv){mode=argc>1?argv[1]:"normal";events=fopen("events.jsonl","w");lift_joint_begin(1000);uint64_t token=0;
 for(unsigned i=0;i<4;i++){
  if(i==3&&!strcmp(mode,"missing-C3"))break;
  lift_joint_admit(102+i);lift_joint_admit(202+i);lift_joint_present_begin(1,i+1);
  lift_joint_cut(1000,i);fprintf(events,"{\"kind\":\"RV_FRAME\",\"cut\":%u,\"sequence\":%u}\n",i,seq++);
  if(i==0){wall+=100;ticks+=10;token=lift_frame_wait_begin(LF_TICKET);}
  if(i==1){wall+=100;ticks+=10;lift_frame_wait_end(token);}
  lift_joint_wait(102+i);lift_joint_present_end(1,i+1,1);last=i+1;
  if(i<3)fprintf(events,"{\"kind\":\"DONE\",\"ticket\":%u,\"sequence\":%u}\n",102+i,seq++);
  wall+=1000;ticks+=100;
 }
 lift_joint_end();fclose(events);
}

