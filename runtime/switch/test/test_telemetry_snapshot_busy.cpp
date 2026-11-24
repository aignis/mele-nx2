#include <atomic>
#include <cassert>
#include <thread>
#include "t8_frame_profile.h"
int main(){T8::Profile::Snapshots s;std::atomic<int> gate{0};
 std::thread owner([&]{std::lock_guard lock(s.mutex);gate=1;while(gate==1)std::this_thread::yield();});
 while(!gate.load())std::this_thread::yield();LiftVcProfile p{};LiftVcProfileError e{};LiftVcShutdownStatus x{};
 assert(s.TryRead(p,e,x)==-2);gate=2;owner.join();assert(s.TryRead(p,e,x)==1);
}
