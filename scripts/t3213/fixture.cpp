#include "t3018_profile.h"
#include "t3077_admission.h"
#include "lift_joint_capture.h"
#include "lift_capture_context.h"
#include "lift_capture_exit.h"
#include "lift_overlay.h"
#include <cassert>
#include <filesystem>
#include <fstream>
#include <cstdio>
#include <cstring>
#include <string>
#include <thread>
#include <sys/resource.h>
#include <signal.h>
extern "C" void bank_trace_start();extern "C" void bank_mode(const char*);extern "C" void bank_init();extern "C" unsigned bank_open();extern "C" const char* lift_r0v3_status_text();
extern "C" void bank_present_begin(uint64_t);extern "C" void bank_present_end();
static uint64_t now=100;static void key(uint32_t b){lift_overlay_runtime_input(b,now++);}static void tap(uint32_t b){key(b);key(0);}
extern "C" int lift_session_path(char* out,size_t size,const char* name){snprintf(out,size,"sdmc:/switch/%s",strcmp(name,"joint-main.jsonl")==0||strncmp(name,"scene-",6)==0?name:"capture.bin");return 1;}
void Gpu::Drain(unsigned stop){auto& tasks=mapped_queues[0].submits;while(!tasks.empty()){
 auto task=tasks.front();T3018::Leave();T3018::Enter(r0p_ticket(T2736::Id(task.address())),T2736::Id(task.address()));T2736::Enter(this,task.address(),0);task.resume();T2736::Leave(this,task.address());T3018::Leave();
 if(!task.done())continue;auto ticket=task.promise().completion_ticket;task.destroy();tasks.pop();--num_submits;if(ticket){completed=ticket;T2736::Emit(RV_CP_DONE,this,nullptr,nullptr,ticket);T2736::Emit(RV_CP_DONE,this,nullptr,nullptr,ticket);}if(stop&&completed==stop)return;
}}
int main(int argc,char** argv){assert(argc==2);std::string mode=argv[1];bank_mode(argv[1]);
 std::filesystem::create_directories("sdmc:/switch");std::ofstream("sdmc:/switch/me1-r0v3.cfg")<<"3\n";std::ofstream("sdmc:/switch/me1-r0v3.scene")<<"manual\n";
 bank_trace_start();lift_r0v3_arm();T2004::Queue<Gpu> q;Gpu gpu;bool fault=false;uint32_t words[]={0xc0021000,0x68750001,0x31303041,0};LiftVcSpan d{0x500000,words,4};
 auto submit=[&]{q.Enqueue(gpu,fault,&d,1,nullptr,0,T2004::CaptureCopy,T2004::ReleaseCopy,nullptr,[](uint64_t,size_t){return true;});assert(!fault);};
 submit();if(mode=="inflight")bank_present_begin(1);assert(gpu.cp_submit_requested==101); // old A, before generation
 lift_capture_observe_phase(0,20);lift_capture_observe_phase(1,30);bank_init();key(OVERLAY_ZL|OVERLAY_ZR|OVERLAY_MINUS);now+=1000000000ull;key(OVERLAY_ZL|OVERLAY_ZR|OVERLAY_MINUS);key(0);for(int i=0;i<3;i++)tap(OVERLAY_DOWN);tap(OVERLAY_A);lift_r0v3_poll_capture();tap(OVERLAY_B);assert(!bank_open());
 assert(std::filesystem::exists("sdmc:/switch/scene-mark.json"));
 if(mode=="noobs"){submit();bank_present_begin(2);lift_joint_wait(102);lift_r0v3_stop();bank_present_end();assert(lift_capture_exit_closed());assert(lift_capture_exit_error());assert(strstr(lift_r0v3_status_text(),"incompleta"));puts("PASS no observations - all seven writers retired");return 0;}
 for(uint64_t t=102;t<=104;++t){
  submit();if(mode=="inflight"&&t==102)bank_present_end();bank_present_begin(t-100);lift_joint_wait(t);
  if(t==102&&mode!="late-tail"){T3077::Frame();T2736::Emit(RV_FRAME);}
  if(mode=="writefail"&&t==104){signal(SIGXFSZ,SIG_IGN);rlimit r{512,512};assert(!setrlimit(RLIMIT_FSIZE,&r));}
  if(mode=="cut"&&t==104){lift_r0v3_stop();T2736::Emit(RV_FRAME);bank_present_end();break;}
  gpu.Drain(t);
  if(t==104){std::this_thread::sleep_for(std::chrono::milliseconds(100));assert(!std::filesystem::exists("sdmc:/switch/joint-main.jsonl"));assert(!lift_capture_exit_closed());if(mode!="writefail")assert(strstr(lift_r0v3_status_text(),"Guardando"));}

  // Final RV_FRAME occurs after DONE(3): the hook must keep this cut, not reopen CP capture.
  if(mode!="missing-C3"||t!=102){T3077::Frame();T2736::Emit(RV_FRAME);}
  if(mode=="five-cuts"&&t==102){T3077::Frame();T2736::Emit(RV_FRAME);}
  bank_present_end();
 }
 if(mode=="late-tail"){assert(!lift_capture_exit_closed());assert(strstr(lift_r0v3_status_text(),"Guardando"));bank_present_begin(5);T3077::Frame();T2736::Emit(RV_FRAME);bank_present_end();}
 lift_r0v3_stop();assert(!bank_open());puts(lift_r0v3_status_text());assert(lift_capture_exit_closed());
 if(mode=="complete"||mode=="late-tail"||mode=="five-cuts"||mode=="cpuerror")assert(strstr(lift_r0v3_status_text(),"guardada - 3/3"));else assert(strstr(lift_r0v3_status_text(),"incompleta"));
 if(mode=="complete"){unsigned rev=lift_capture_exit_revision();lift_capture_exit_presented_revision(100,rev);lift_capture_io_report("late-finalize",5);assert(!lift_capture_exit_poll(5000));lift_capture_exit_presented_revision(5000,rev);assert(!lift_capture_exit_poll(8000));lift_capture_exit_presented_revision(8000,lift_capture_exit_revision());assert(!lift_capture_exit_poll(9999));assert(lift_capture_exit_poll(10000));}

}
