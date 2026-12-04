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
void Gpu::Drain(){auto& tasks=mapped_queues[0].submits;while(!tasks.empty()){
 auto task=tasks.front();
 T3018::Leave();T3018::Enter(r0p_ticket(T2736::Id(task.address())),T2736::Id(task.address()));
 T2736::Enter(this,task.address(),0);task.resume();T2736::Leave(this,task.address());T3018::Leave();
 assert(task.done());auto ticket=task.promise().completion_ticket;
 task.destroy();tasks.pop();--num_submits;if(ticket){completed=ticket;T2736::Emit(RV_CP_DONE,this,nullptr,nullptr,ticket);}
}}
int main(){
 std::filesystem::create_directories("sdmc:/switch");
 std::ofstream("sdmc:/switch/me1-r0v3.cfg")<<"1\n";
 std::ofstream("sdmc:/switch/me1-r0v3.scene")<<R"({"scene":"SIMULATED-Normandy-bank","save":"synthetic-no-game-save","camera":"synthetic-fixed","build":"T3125-c4292848","witness_sha256":"1111111111111111111111111111111111111111111111111111111111111111"})";
 lift_r0v3_arm();assert(!lift_r0v3_enabled());assert(strstr(lift_r0v3_status_text(),"LISTA"));
 T2004::Queue<Gpu> q;Gpu gpu;bool fault=false;
 uint32_t words[]={0xc0021000,0x68750001,0x31303041,0};LiftVcSpan d{0x500000,words,4};
 auto frame=[&]{q.Enqueue(gpu,fault,&d,1,nullptr,0,T2004::CaptureCopy,T2004::ReleaseCopy,nullptr,[](uint64_t,size_t){return true;});assert(!fault);gpu.Drain();T3077::Frame();T2736::Emit(RV_FRAME);};
 // Nine menu/loading frames, with actual submissions and CP boundaries, before any mark.
 for(unsigned i=0;i<9;++i){frame();assert(!lift_r0v3_enabled());}
 assert(gpu.cp_submit_requested==109&&T3077::frame==10);
 bank_init();key(OVERLAY_ZL|OVERLAY_ZR|OVERLAY_MINUS);now+=1000000000ull;key(OVERLAY_ZL|OVERLAY_ZR|OVERLAY_MINUS);key(0);
 for(int i=0;i<3;i++)tap(OVERLAY_DOWN);
 tap(OVERLAY_A);assert(!lift_r0v3_enabled());lift_r0v3_poll_capture();assert(lift_r0v3_enabled());
 frame();tap(OVERLAY_A);lift_r0v3_poll_capture();assert(lift_r0v3_enabled());frame();frame();
 assert(gpu.cp_submit_requested==112);assert(!lift_r0v3_enabled());
 // Ordered shutdown must finish writers and snapshots before checking/acknowledging the retained state.
 lift_r0v3_stop();assert(strstr(lift_r0v3_status_text(),"CERRADO"));
 tap(OVERLAY_A);assert(!*lift_r0v3_status_text());lift_r0v3_poll_capture();assert(!lift_r0v3_enabled());
 puts("PASS 9 premark frames, overlay mark, 3 postmark frames tickets110/111/112, ordered close and explicit acknowledgment");
}
