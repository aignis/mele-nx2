#include "t3059_present.h"
extern "C" {
#include "lift_session.h"
#include "lift_overlay.h"
}
#include <cassert>
#include <cstring>
#include <cstdlib>
static uint64_t ticks,frames=40002;
static uint64_t Clock(){return ++ticks;}
static void Present(){auto f=T3059::Begin(Clock);assert(f.WaitTicket(101,[]{ticks+=300;return true;}));f.WaitGpu([]{ticks+=700;});ticks+=100;f.stage=5;T3059::End(f,0);++frames;}
extern "C" int lift_vc_present_boundary(uint64_t* id){return T3059::Boundary(id);}
extern "C" void lift_vc_present_close(){T3059::Close();}
extern "C" void lift_vc_present_mark(){T3059::Mark();}
extern "C" int lift_threads_sample_cpu(char* b,size_t n,int){return snprintf(b,n,"cpu_main_ms=1000 cpu_cp_ms=500");}
static int Profile(char* b,size_t n,void*){return snprintf(b,n,"PROFILE valid=1 frames=%llu clk_cpu_mhz=998 clk_gpu_mhz=1007 clk_emc_mhz=3200",(unsigned long long)frames);}
int main(int argc,char** argv){
 assert(argc==7);assert(lift_session_start(argv[1],"0123456789abcdef0123456789abcdef",1,2));assert(lift_session_attach_path(argv[2]));lift_profile_register(Profile,nullptr);
 T3059::Start(argv[3]);lift_session_log_line("SIMULATION boot");for(int i=0;i<100;++i)Present();
 lift_session_log_line("SIMULATION prolonged_menu virtual_duration=600s");for(int i=0;i<40001;++i)Present();
 char junk[4096];memset(junk,'x',sizeof junk);junk[sizeof junk-1]='\n';for(int i=0;i<100;++i)lift_session_append_profile(junk,sizeof junk,0);
 lift_session_log_line("SIMULATION loading");for(int i=0;i<200;++i)Present();lift_session_log_line("SIMULATION Normandy no_guest_scene_executed");assert(!T3059::used&&!T3059::dropped);
 uint64_t mark=strtoull(argv[5],nullptr,10);unsigned chord=OVERLAY_ZL|OVERLAY_ZR|OVERLAY_MINUS;
 lift_overlay_runtime_input(chord,mark-1100000000);lift_overlay_runtime_input(chord,mark-100000000);lift_overlay_runtime_input(0,mark-90000000);
 for(int i=0;i<3;++i){lift_overlay_runtime_input(OVERLAY_DOWN,mark-80000000+i*2000000);lift_overlay_runtime_input(0,mark-79000000+i*2000000);}
 auto prior=T3059::Begin(Clock);prior.stage=5;lift_overlay_runtime_input(OVERLAY_A,mark);assert(T3059::pending&&!T3059::armed);T3059::End(prior,0);assert(T3059::armed);
 lift_overlay_runtime_input(0,mark+1000000);lift_overlay_runtime_input(OVERLAY_B,mark+2000000);lift_overlay_runtime_input(0,mark+3000000);
 FILE* schedule=fopen(argv[4],"r");assert(schedule);unsigned long long tick,delta;bool inflight_close=false;unsigned samples=0;uint64_t last=0;
 while(fscanf(schedule,"%llu %llu",&tick,&delta)==2){for(unsigned long long j=0;j<delta;++j)Present();
  if(tick>mark/1000000+95000&&!inflight_close){auto f=T3059::Begin(Clock);f.WaitTicket(999,[]{ticks+=300;return true;});f.WaitGpu([]{ticks+=700;});f.stage=5;assert(lift_profile_sample(tick,0));assert(T3059::closing&&!T3059::closed&&T3059::file);T3059::End(f,0);assert(T3059::closed);inflight_close=true;}
  else assert(lift_profile_sample(tick,0));++samples;last=tick;
 }
 fclose(schedule);assert(inflight_close&&last>mark/1000000+100000&&T3059::closed&&!T3059::dropped);auto count=T3059::used;Present();assert(T3059::used==count);lift_session_log_line("SIMULATION orderly_exit");lift_session_end();printf("PASS premark=40301 profile_attempted=409600 samples=%u retained=%zu close_inflight=1\n",samples,count);
}

