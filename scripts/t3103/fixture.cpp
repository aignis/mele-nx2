#ifdef T3150_COHERENT_BANK
#include "../t3150/fixture.cpp"
#else
#include "t3059_present.h"
extern "C" {
#include "lift_session.h"
void lift_profile_mark(uint64_t);
}
#include <cassert>
#include <cstring>
static uint64_t ticks,frames=40002;static bool cross;
static uint64_t Clock(){return ++ticks;}
static void Present(){auto f=T3059::Begin(Clock);f.stage=5;T3059::End(f,0);++frames;}
extern "C" int lift_vc_present_boundary(uint64_t* id){return T3059::Boundary(id);}
extern "C" void lift_vc_present_close(){T3059::Close();}
extern "C" int lift_threads_sample_cpu(char* b,size_t n,int){return snprintf(b,n,"cpu_main_ms=1000 cpu_cp_ms=500");}
static int Profile(char* b,size_t n,void*){if(cross){Present();cross=false;}return snprintf(b,n,"PROFILE valid=1 frames=%llu clk_cpu_mhz=998 clk_gpu_mhz=1007 clk_emc_mhz=3200",(unsigned long long)frames);}
int main(int argc,char** argv){
 assert(argc==5);assert(lift_session_start(argv[1],"0123456789abcdef0123456789abcdef",1,2));assert(lift_session_attach_path(argv[2]));lift_profile_register(Profile,nullptr);
 char junk[4096];memset(junk,'x',sizeof junk);junk[sizeof junk-1]='\n';for(int i=0;i<100;++i)lift_session_append_profile(junk,sizeof junk,0);
 T3059::Start(argv[3]);for(int i=0;i<40001;++i)Present();assert(!T3059::used&&!T3059::dropped);
 auto inflight=T3059::Begin(Clock);inflight.stage=5;T3059::Mark();uint64_t id;assert(!T3059::Boundary(&id));T3059::End(inflight,0);
 assert(T3059::Boundary(&id)&&id==0);lift_session_log_line("OVERLAY MARK tramo=1 ts=100000000000");lift_profile_mark(100000);
 for(int seq=0;seq<=21;++seq){if(seq)for(int j=0;j<100;++j)Present();cross=argv[4][0]=='1'&&seq==8;assert(lift_profile_sample(100000+seq*5000,0));}
 assert(T3059::closed&&!T3059::dropped&&T3059::used==2000+(argv[4][0]=='1'));
 auto retained=T3059::used;Present();assert(T3059::used==retained&&!T3059::dropped);lift_session_end();puts("PASS exhausted PROFILE,40001 premark,mark inflight,first sample after95 closes,postclose present ignored");
}

#endif
