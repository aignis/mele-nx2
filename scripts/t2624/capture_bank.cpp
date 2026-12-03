#include "t2624_trace.h"
#include "lift_trace_capture.h"
#include "lift_overlay.h"
#include <cassert>
#include <cstdio>
#include <cstring>
#include <thread>
#include <chrono>
#include <string>
#include <sys/syscall.h>
#include <unistd.h>
static std::string destination;
extern "C" int lift_session_path(char* out,size_t n,const char* name){return std::snprintf(out,n,"%s/%s",destination.c_str(),name)>0;}
extern "C" const char* lift_session_build(){return "T2624";}
extern "C" const char* lift_session_run(){return "bank";}
extern "C" void lift_session_log_line(const char* s){std::puts(s);}
extern "C" int lift_session_failure(const char*,const char*,int64_t,uint64_t,int32_t,uint32_t){return 1;}
static void until(auto predicate){auto end=t2624_trace_clock()+5000000000ull;while(!predicate()){assert(t2624_trace_clock()<end);std::this_thread::sleep_for(std::chrono::milliseconds(1));}}
int main(int argc,char** argv){
 assert(argc==3);destination=argv[1];const std::string mode=argv[2];uint64_t status[11]{};char text[160];
 assert(t2624_trace_status(status,11)==11 && !status[6]);
 if(mode=="prestop"){t2624_trace_stop();assert(!t2624_trace_arm());std::puts("PASS stop before arm");return 0;}
 if(mode!="timeout"){lift_trace_capture_init();lift_trace_capture_init();} // one real consumer; deadline unit case drives the portable owner step
 lift_trace_capture_line(text,sizeof text);assert(std::strstr(text,"OFF"));
 LiftOverlay ui;lift_overlay_init(&ui);ui.open=ui.submenu=1;ui.selected=11;
 lift_overlay_input(&ui,OVERLAY_A,t2624_trace_clock()); // real private activation action
 if(mode=="timeout")lift_trace_capture_step(t2624_trace_clock());
 until([&]{return t2624_trace_status(status,11)==11 && status[6];});
 if(mode=="cancel"){
  lift_trace_capture_request_stop();
 }else if(mode=="timeout"){
  lift_trace_capture_step(t2624_trace_clock()+60000000001ull); // same deadline branch, deterministic unit clock input
 }else{
  for(unsigned i=1;i<=120;i++){
   auto root=lift_flip_probe_begin(LIFT_FLIP_SUBMIT_BEGIN,1,77);
   auto context=lift_flip_probe_current();assert(context.frame==i);
   std::thread api([context,i]{
    T2624::Bind bind(context);T2624::Scope job(LIFT_FLIP_JOB_BEGIN,LIFT_FLIP_JOB_END,0x55);
    lift_flip_probe_pair(LIFT_FLIP_TICKETS,0x55,i-1,i-1);
    lift_flip_probe_pair(LIFT_FLIP_ENQUEUED,0x55,i,i-1);
    std::thread cp([i]{ // deliberately no context/TLS binding here
     assert(lift_flip_probe_current().frame==0);
     lift_flip_probe_pair(LIFT_FLIP_COMPLETED,0x55,i,i);
    });cp.join();
    {T2624::Scope wait(LIFT_FLIP_WAIT_BEGIN,LIFT_FLIP_WAIT_END,0x55,LIFT_FLIP_CP_PENDING);}
    {T2624::Scope acquire(LIFT_FLIP_ACQUIRE_BEGIN,LIFT_FLIP_ACQUIRE_END,0x66);}
    {T2624::Scope present(LIFT_FLIP_PRESENT_BEGIN,LIFT_FLIP_PRESENT_END,0x66);}
   });api.join();
   lift_flip_probe_end(LIFT_FLIP_SUBMIT_END,root,1,0);
  }
  assert(t2624_trace_frames()==120 && !t2624_trace_complete());
  auto next=lift_flip_probe_begin(LIFT_FLIP_SUBMIT_BEGIN,1,77);
  lift_flip_probe_pair(LIFT_FLIP_TICKETS,0x55,120,120);
  lift_flip_probe_end(LIFT_FLIP_SUBMIT_END,next,1,0);
  assert(t2624_trace_complete());
 }
 until([&]{return t2624_trace_status(status,11)==11 && !status[6] && status[10] && !status[9] && status[7]==status[8];});
 until([&]{lift_trace_capture_line(text,sizeof text);return std::strstr(text,"guardado")||std::strstr(text,"ERROR");});
 assert(status[4]==status[8]+status[5]);
 lift_trace_capture_shutdown();lift_trace_capture_shutdown();assert(!t2624_trace_arm());
 std::printf("PASS real private activation/consumer/stop/export mode=%s frames=%llu tid=%ld visible=%s\n",mode.c_str(),(unsigned long long)t2624_trace_frames(),syscall(SYS_gettid),text);
}
