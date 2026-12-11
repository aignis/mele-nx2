// SPDX-License-Identifier: MIT
#include "t3059_present.h"
#include "t2004_owned_submit.h"
#include "t8_frame_profile.h"
#include "t488_present_slots.h"
#include <atomic>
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
extern "C" int lift_capture_io_close(FILE*f){return fclose(f);}
extern "C" int lift_capture_io_close_untracked(FILE*f){return fclose(f);}
extern "C" void lift_capture_io_report(const char*,int){}
static void Publications(){
 T8::Profile::Snapshots snapshots;T488::PresentSlots slots;
 auto outcome=[&](uint64_t g,uint64_t id,bool blank,bool success){
  if(!snapshots.CanPresent(g,id))return false;
  if(!blank)slots.Presented(success);
  LiftVcProfile delta{};delta.frames=!blank&&success;
  return snapshots.PublishOutcome(delta,1,id,success?1:2,g,id,blank,success,slots.sequence);
 };
 assert(outcome(1,1,false,true)); // image
 assert(outcome(1,2,true,true));  // blank, no swapchain image
 assert(outcome(1,3,false,true)); // repeated buffer still a new presentation
 assert(!outcome(1,3,false,true)); // duplicate callback, no present or delta
 assert(outcome(1,4,false,false)); // failed host present
 LiftVcPresentationSnapshot s{};assert(snapshots.ReadPresentation(s));
 assert(s.completed==3&&s.images==2&&s.blanks==1&&s.failed==1&&s.host_sequence==2&&s.profile.frames==2&&s.last_sequence==4);
 assert(outcome(2,1,false,true));assert(!outcome(1,5,false,true));
 assert(outcome(2,3,true,true));snapshots.ReadPresentation(s);assert(s.state==8); // gap explicit
 // An exact duplicate at the publisher itself cannot add historical delta twice.
 LiftVcProfile extra{};extra.frames=999;assert(!snapshots.PublishOutcome(extra,1,3,1,2,3,false,true,999));
 snapshots.ReadPresentation(s);assert(s.profile.frames==3&&s.completed==5&&s.images==3&&s.blanks==2&&s.failed==1&&s.host_sequence==3);
 // Independent submissions are not presentations: two CP sends, one flip.
 Gpu g;T2004::Queue<Gpu> queue;uint32_t word=0xc0002700;LiftVcSpan d{0x1000,&word,1};bool fault=false;
 for(int n=0;n<2;++n)queue.Enqueue(g,fault,&d,1,nullptr,0,T2004::CaptureCopy,T2004::ReleaseCopy,nullptr,[](auto,auto){return true;});
 queue.Wait(g);LiftVcPresentationSnapshot before{};snapshots.ReadPresentation(before);assert(before.completed==s.completed);
 assert(outcome(2,4,false,true));snapshots.ReadPresentation(s);assert(s.images==4&&s.profile.frames==4&&g.next==2);
 // Successful host Present survives failure of later profile bookkeeping.
 LiftVcProfile none{};assert(snapshots.PublishOutcome(none,1,5,2,2,5,false,true,5));snapshots.ReadPresentation(s);assert(s.images==5&&s.profile.frames==4);
 snapshots.Reset();std::atomic<bool> done=false;
 std::thread reader([&]{while(!done){LiftVcPresentationSnapshot r{};snapshots.ReadPresentation(r);assert(r.completed==r.images+r.blanks);assert(r.profile.frames==r.images);assert(r.last_sequence==r.completed+r.failed);}});
 for(uint64_t id=1;id<=10000;++id){LiftVcProfile d{};bool blank=id%3==0,ok=id%7!=0;d.frames=!blank&&ok;assert(snapshots.PublishOutcome(d,1,id,ok?1:2,1,id,blank,ok,0));}
 done=true;reader.join();puts("PASS publication image/blank/failure/duplicate/old-generation/gap/coherent-reader 10000");
}
int main(int argc,char** argv){assert(argc==2);Publications();T3059::Start(argv[1]);T3059::Mark();Gpu gpu;T2004::Queue<Gpu> q;uint32_t word=0xc0002700;LiftVcSpan d{0x1000,&word,1};bool faulted=false;
 for(unsigned f=0;f<4;++f){q.Enqueue(gpu,faulted,&d,1,nullptr,0,T2004::CaptureCopy,T2004::ReleaseCopy,nullptr,[](auto,auto){return true;});
  gpu.delay=f==1?30:0;gpu.fail=f==3;auto frame=T3059::Begin(now);frame.stage=2;int rc=0;
  try {q.Wait(gpu,[&](auto& g,uint64_t t){return frame.WaitTicket(t,[&]{return g.WaitSubmitTicket(t);});});
   frame.WaitGpu([&]{if(f==2)std::this_thread::sleep_for(std::chrono::milliseconds(30));});frame.stage=5;
  }catch(const std::runtime_error&){rc=-5;assert(q.Size()==1);}
  T3059::End(frame,rc);
 }
 assert(q.Size()==1);gpu.fail=false;q.Wait(gpu);assert(q.empty());T3059::Stop();
}

extern "C" void lift_joint_admit(uint64_t) {} // Standalone queue fixture; joint recorder tested in T3306.
