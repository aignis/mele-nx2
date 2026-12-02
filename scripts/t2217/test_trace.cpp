#include "t2217_trace.h"
#include <cassert>
#include <thread>
#include <vector>
#include <cstdio>
int main(int argc,char**){
 if(argc>1){T2217::Arm();auto t=std::chrono::steady_clock::now();for(unsigned i=0;i<10000;++i)T2217::Emit(T2217::Enqueue,1,i);auto ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-t).count();std::printf("COST enabled=%d successful_capture_ns_per_call=%.3f attempts=%llu\n",T2217_TRACE,double(ns)/10000,(unsigned long long)T2217::Attempts());return 0;}
 using namespace T2217;
 Emit(BridgeEnter);assert(Attempts()==0);assert(Arm()==bool(T2217_TRACE));assert(!Arm());
 constexpr unsigned producers=4,each=5000;
 auto start=std::chrono::steady_clock::now();
 std::vector<std::thread> threads;
 for(unsigned t=0;t<producers;++t)threads.emplace_back([t]{
  Bind bind{{t+1,7}};
  for(unsigned n=0;n<each;++n){Emit(Enqueue,t+1,n);}
 });
 std::thread reader{[]{for(uint64_t i=0;i<Capacity && T2217_TRACE;++i){Event e;while(!Read(i,e))std::this_thread::yield();assert(e.serial==i+1 && e.batch==e.object && e.tid);}}};
 for(auto& t:threads)t.join();reader.join();
 auto ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-start).count();
#if T2217_TRACE
 assert(Attempts()==producers*each);assert(Lost()==producers*each-Capacity);
 for(uint64_t i=0;i<Capacity;++i){Event e;assert(Read(i,e));assert(e.serial==i+1 && e.ns && e.tid && e.batch==e.object && e.frame==7 && e.value<each);}
 Event e;assert(!Read(Capacity,e));assert(Current().batch==0);
#else
 assert(Attempts()==0 && Lost()==0);Event e;assert(!Read(0,e));
#endif
 std::printf("PASS enabled=%d attempts=%llu lost=%llu wall_ns=%lld ns_per_attempt=%.3f storage=%zu\n",T2217_TRACE,(unsigned long long)Attempts(),(unsigned long long)Lost(),(long long)ns,double(ns)/(producers*each),size_t(StorageBytes()));
}
