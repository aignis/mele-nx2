#include "graphics_stop1537.h"
#include <cassert>
#include <condition_variable>
#include <mutex>
#include <stdexcept>
#include <chrono>
#include <iostream>
using namespace Graphics1537;
struct Hooks {
 std::atomic<unsigned>& stage;
 unsigned error=0;
 void step(unsigned n){assert(stage.load()==n-1);if(error==n)throw std::runtime_error("GPU/error");stage=n;}
 void writer(){step(1);}void drain(){step(2);}void pipelines(){step(5);}void pm4(){step(3);}void scheduler(){step(4);}void cache(){step(6);}void gpu(){step(7);}
};
int main(){
 {Gate g;std::atomic<unsigned> stage{};assert(g.Enter());assert(g.Begin());assert(!g.Begin());assert(!g.Enter());
 std::thread t([&]{Stop(g,Hooks{stage});});
 for(unsigned i=0;i<10000;++i){assert(stage==0);assert(!g.CanDestroy());}g.Leave();t.join();assert(g.Poll()==Ready);assert(g.Proofs()==All);assert(g.CommitDestroy());assert(!g.CommitDestroy());assert(g.Poll()==Closing);g.FinishDestroy();assert(g.Poll()==Destroyed);}
 {Gate g;std::atomic<unsigned> stage{};assert(g.Enter());g.Begin();std::thread t([&]{Stop(g,Hooks{stage});});assert(g.Poll(true)==Partial);g.Leave();t.join();assert(g.Poll()==Partial);assert(!g.CanDestroy());}
 for(unsigned error=1;error<=7;++error){Gate g;std::atomic<unsigned> stage{};g.Begin();Stop(g,Hooks{stage,error});assert(g.Poll()==Partial);assert(!g.CanDestroy());}
 // A real blocked worker must be woken and positively joined. Merely requesting
 // stop or reaching a deadline cannot stand in for the join.
 for(bool expire:{false,true}){
  Gate g;std::atomic<unsigned> stage{};std::mutex m;std::condition_variable cv;bool wake=false;std::atomic<bool> exited=false;
  std::thread blocked([&]{std::unique_lock lock(m);cv.wait(lock,[&]{return wake;});exited=true;});
  struct BlockedHooks:Hooks {std::thread& worker;std::atomic<bool>& exited;void pm4(){worker.join();assert(exited.load());step(3);}};
  g.Begin();std::thread control([&]{Stop(g,BlockedHooks{{stage},blocked,exited});});
  while(stage.load()<2)std::this_thread::yield();assert(!g.CanDestroy());assert((g.Proofs()&PM4)==0);
  if(expire)assert(g.Poll(true)==Partial);
  {std::lock_guard lock(m);wake=true;}cv.notify_all();control.join();assert(!blocked.joinable());
  assert(g.Poll()==(expire?Partial:Ready));assert(g.CanDestroy()==!expire);
 }
 {Gate g;g.Fail();assert(!g.Enter());assert(!g.Begin());assert(g.Poll()==Partial);}
 {Gate g;std::atomic<unsigned> stage{};g.Begin();Stop(g,Hooks{stage});assert(g.CommitDestroy());assert(g.Poll(true)==Partial);g.FinishDestroy();assert(g.Poll()==Partial);}
 // Concurrent admission never succeeds after the closed bit linearizes.
 {Gate g;std::atomic<bool> done=false;std::thread t([&]{while(!done){Lease l(g);}});g.Begin();for(int i=0;i<80000;++i)assert(!g.Enter());done=true;t.join();assert(g.Idle());}
 std::cout<<"PASS pending admission, positive join/wake, GPU/errors 7 stages, permanent timeout, 80000 rejected admissions\n";
}
