#include "t2004_owned_submit.h"
#include <cassert>
#include <string>
#include <cstdio>
extern "C" void r0v3_test_hold(int);
extern "C" int r0v3_begin(const char*,uint64_t,uint64_t);
struct Gpu {
 using CmdBuffer=std::pair<std::span<const uint32_t>,std::span<const uint32_t>>;
 uint64_t requested{},completed{};std::vector<std::vector<CmdBuffer>> jobs;
 uint64_t SubmitOwnedGfx(std::span<const CmdBuffer> p,bool& published){jobs.emplace_back(p.begin(),p.end());published=true;return ++requested;}
 bool IsSubmitComplete(uint64_t t){return completed>=t;}
 bool WaitSubmitTicket(uint64_t t){completed=t;return true;}
};
int main(int argc,char** argv){
 assert(argc==2||argc==3);assert(r0v3_begin(argv[1],3077,32u*1024*1024)==0);
 const char scene[]=R"({"scene":"local-bank","save":"fixture-no-game","camera":"fixed-fixture","build":"T3077-local","witness_sha256":"1111111111111111111111111111111111111111111111111111111111111111"})";
 if(argc==3&&std::string(argv[2])=="missing")T3077::Scene(nullptr,0);else T3077::Scene(scene,sizeof(scene)-1);Gpu gpu;T2004::Queue<Gpu> q;bool fault=false;
 uint32_t words[]={0xc0021000,0x68750001,0x31303041,0};LiftVcSpan d{0x500000,words,4},empty{};
 if(argc==3&&std::string(argv[2])=="loss"){
  r0v3_test_hold(1);
  for(unsigned i=0;i<300;++i){T3077::Record r(&d,1,nullptr,0);r.Publish(i+1);}
  for(unsigned i=0;i<3;i++)T2736::Emit(RV_FRAME);
  r0v3_test_hold(0);lift_r0v3_stop();puts("PASS lossy transport produced for rejection test");return 0;
 }

 q.Enqueue(gpu,fault,&d,1,&empty,1,T2004::CaptureCopy,T2004::ReleaseCopy,nullptr,[](uint64_t,size_t){return true;});
 words[2]=0x32303041;
 q.Enqueue(gpu,fault,&d,1,&empty,1,T2004::CaptureCopy,T2004::ReleaseCopy,nullptr,[](uint64_t,size_t){return true;});
 words[2]=0x39393958;assert(gpu.jobs[0][0].first[2]==0x31303041 && gpu.jobs[1][0].first[2]==0x32303041);assert(!gpu.completed);
 assert(gpu.requested==2);puts("PASS same frame: two admitted calls, tickets1/2, immutable A001/A002 while guest overwritten");
 // One complete valid stream exceeds the diagnostic byte cap, not the submit cap.
 std::vector<uint32_t> big(16387,0x80000000);big[0]=0xc0001000|(16382u<<16);big[1]=0x68750001;
 LiftVcSpan large{0x600000,big.data(),uint32_t(big.size())};q.Enqueue(gpu,fault,&large,1,nullptr,0,T2004::CaptureCopy,T2004::ReleaseCopy,nullptr,[](uint64_t,size_t){return true;});
 gpu.completed=3;q.Retire(gpu);
 T3077::External(true);T3077::External(false);
 q.Enqueue(gpu,fault,&d,1,nullptr,0,T2004::CaptureCopy,T2004::ReleaseCopy,nullptr,[](uint64_t,size_t){return true;});
 gpu.completed=4;q.Retire(gpu);
 for(unsigned i=0;i<3;i++){T3077::Frame();T2736::Emit(RV_FRAME);}
 lift_r0v3_stop();puts("PASS capture emitted capped record and dependency counters; all three frame marks sealed");
}
