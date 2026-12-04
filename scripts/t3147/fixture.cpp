#include "t3018_profile.h"
#include "t3077_admission.h"
#include "lift_overlay.h"
#include <cassert>
#include <filesystem>
#include <fstream>
#include <cstdio>
extern "C" void bank_init();
extern "C" const char* lift_r0v3_status_text();
static uint64_t now=100;
static void key(uint32_t b){lift_overlay_runtime_input(b,now++);}
static void tap(uint32_t b){key(b);key(0);}
#include <sys/resource.h>
#include <signal.h>
#include <string>
#include <thread>
extern "C" unsigned bank_open();
extern "C" int lift_session_path(char* out,size_t size,const char*){snprintf(out,size,"sdmc:/switch/capture.bin");return 1;}
void Gpu::Drain(unsigned stop){auto& tasks=mapped_queues[0].submits;while(!tasks.empty()){
 auto task=tasks.front();T3018::Leave();T3018::Enter(r0p_ticket(T2736::Id(task.address())),T2736::Id(task.address()));
 T2736::Enter(this,task.address(),0);task.resume();T2736::Leave(this,task.address());T3018::Leave();
 assert(task.done());auto ticket=task.promise().completion_ticket;task.destroy();tasks.pop();--num_submits;
 if(ticket){completed=ticket;T2736::Emit(RV_CP_DONE,this,nullptr,nullptr,ticket);T2736::Emit(RV_CP_DONE,this,nullptr,nullptr,ticket);}
 if(stop&&completed==stop)return;
}}
int main(int argc,char** argv){assert(argc==2);std::string mode=argv[1];
 std::filesystem::create_directories("sdmc:/switch");std::ofstream("sdmc:/switch/me1-r0v3.cfg")<<"3\n";std::ofstream("sdmc:/switch/me1-r0v3.scene")<<"manual\n";
 lift_r0v3_arm();T2004::Queue<Gpu> q;Gpu gpu;bool fault=false;
 uint32_t words[]={0xc0021000,0x68750001,0x31303041,0};LiftVcSpan d{0x500000,words,4};
 auto submit=[&]{q.Enqueue(gpu,fault,&d,1,nullptr,0,T2004::CaptureCopy,T2004::ReleaseCopy,nullptr,[](uint64_t,size_t){return true;});assert(!fault);};
 submit();assert(gpu.cp_submit_requested==101); // A held after admission, before consuming it.
 bank_init();key(OVERLAY_ZL|OVERLAY_ZR|OVERLAY_MINUS);now+=1000000000ull;key(OVERLAY_ZL|OVERLAY_ZR|OVERLAY_MINUS);key(0);for(int i=0;i<3;i++)tap(OVERLAY_DOWN);
 tap(OVERLAY_A);lift_r0v3_poll_capture();assert(strstr(lift_r0v3_status_text(),"ARMADA"));tap(OVERLAY_B);assert(!bank_open());
 submit();submit();submit();assert(gpu.cp_submit_requested==104);
 assert(strstr(lift_r0v3_status_text(),"0/3"));puts(lift_r0v3_status_text());
 if(mode=="writefail"){signal(SIGXFSZ,SIG_IGN);rlimit r{512,512};assert(!setrlimit(RLIMIT_FSIZE,&r));}
 gpu.Drain(103);assert(strstr(lift_r0v3_status_text(),"2/3"));puts(lift_r0v3_status_text());assert(!bank_open());
 if(mode=="cut")lift_r0v3_stop();else {gpu.Drain();for(unsigned i=0;i<1000&&strstr(lift_r0v3_status_text(),"en curso");++i)std::this_thread::sleep_for(std::chrono::milliseconds(2));lift_r0v3_stop();}
 puts(lift_r0v3_status_text());assert(!bank_open());
 if(mode=="complete")assert(strstr(lift_r0v3_status_text(),"guardada - 3/3"));else assert(strstr(lift_r0v3_status_text(),"incompleta"));
}
