#include "t8_generation_readback.h"
#include <atomic>
#include <cassert>
#include <chrono>
#include <cstdio>
#include <stdexcept>
#include <vector>
static std::atomic<bool> ready,stop;
static std::atomic<unsigned> progress,copied;
int main(){
 std::thread guest([]{lift_pause_guest_begin(41);ready=true;while(!stop){++progress;lift_pause_runtime_poll();}lift_pause_guest_end();});
 while(!ready)std::this_thread::yield();
 T8::GenerationDownloadExecutor executor;
 std::vector<std::thread> callbacks;
 std::vector<std::future<T8::PauseDownloadResult>> futures;
 lift_pause_guest_begin(0);auto frame=lift_pause_hle_begin("waiting HLE");
 {
  T8::GuestIdleWait idle("explicit wait outside service locks");
  for(unsigned i=0;i<16;i++)futures.emplace_back(executor.Submit([&](uint64_t){
   T8::GenerationReadback transaction;
   callbacks.emplace_back([transaction]{
    std::this_thread::sleep_for(std::chrono::milliseconds(1));
    transaction.Copy([]{unsigned before=progress;for(unsigned i=0;i<100;i++)assert(progress==before);++copied;});
   });
   // Recording returns here. The executor must wait for this callback's hold.
  },1000000000));
  uint64_t previous=0;
  for(unsigned i=0;i<futures.size();i++){auto result=futures[i].get();assert(!result.error&&result.pause.all_acked&&result.pause.generation>previous&&copied>i);previous=result.pause.generation;}
  auto bad=executor.Submit([](uint64_t){throw std::runtime_error("recording failed");},1000000000);
  bool caught=false;try{bad.get();}catch(const std::runtime_error&){caught=true;}assert(caught);
  auto next=executor.Submit([](uint64_t){},1000000000).get();assert(!next.error&&next.pause.all_acked);
 }
 lift_pause_hle_end(frame);lift_pause_guest_end();stop=true;guest.join();for(auto& callback:callbacks)callback.join();
 LiftPauseReport out;lift_pause_snapshot(&out);assert(!out.generation&&!out.registered);
 std::printf("T65_EXECUTOR queued=16 copied=%u progress=%u exception_cancel=PASS next_generation=PASS\n",copied.load(),progress.load());
}
