// SPDX-License-Identifier: MIT
#include "t3059_present.h"
#include "t2004_owned_submit.h"
#include <cassert>
#include <chrono>
#include <thread>
#include <span>
#include <stdexcept>
uint64_t now(){return std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count();}
struct Gpu {
 using CmdBuffer=std::pair<std::span<const uint32_t>,std::span<const uint32_t>>;
 uint64_t next{},complete{};unsigned delay{};bool fail{};
 uint64_t SubmitOwnedGfx(std::span<const CmdBuffer>,bool& p){p=true;return ++next;}
 bool IsSubmitComplete(uint64_t t){return t<=complete;}
 bool WaitSubmitTicket(uint64_t t){if(delay)std::this_thread::sleep_for(std::chrono::milliseconds(delay));if(fail)return false;complete=t;return true;}
};
int main(int argc,char** argv){assert(argc==2);T3059::Start(argv[1]);Gpu gpu;T2004::Queue<Gpu> q;uint32_t word=0xc0002700;LiftVcSpan d{0x1000,&word,1};bool faulted=false;
 for(unsigned f=0;f<4;++f){q.Enqueue(gpu,faulted,&d,1,nullptr,0,T2004::CaptureCopy,T2004::ReleaseCopy,nullptr,[](auto,auto){return true;});
  gpu.delay=f==1?30:0;gpu.fail=f==3;auto frame=T3059::Begin(now);frame.stage=2;int rc=0;
  try {q.Wait(gpu,[&](auto& g,uint64_t t){return frame.WaitTicket(t,[&]{return g.WaitSubmitTicket(t);});});
   frame.WaitGpu([&]{if(f==2)std::this_thread::sleep_for(std::chrono::milliseconds(30));});frame.stage=5;
  }catch(const std::runtime_error&){rc=-5;assert(q.Size()==1);}
  T3059::End(frame,rc);
 }
 assert(q.Size()==1);gpu.fail=false;q.Wait(gpu);assert(q.empty());T3059::Stop();
}
