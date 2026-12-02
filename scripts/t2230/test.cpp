#include "t2217_trace.h"
#include <cassert>
#include <thread>
#include <vector>
#include <chrono>
#include <cstdio>
#include <memory>
using namespace T2217;
int main(){
#if T2217_TRACE
 auto q=std::make_unique<Ring>();assert(q->Arm());Event e;
 for(unsigned cycle=0;cycle<4;++cycle){
  for(uint64_t i=0;i<Capacity;++i)assert(q->Push({0,i,1,CpEnter,cycle+1,0,0,i}));
  assert(!q->Push({}));assert(!q->Read(q->head.load()+1,e));
  for(uint64_t i=0;i<Capacity;++i){auto n=q->head.load();assert(q->Read(n,e));assert(e.serial==n+1 && e.batch==cycle+1 && e.value==i);}
 }
 assert(q->lost==4);q->Stop();assert(q->gate.load()&Closed);assert(!q->Arm());
 auto r=std::make_unique<Ring>();assert(r->Arm());std::atomic<bool> finish{},halt{};std::atomic<uint64_t> copied{};
 std::thread consumer([&]{Event x;uint64_t cursor=0;while(!finish || cursor<r->tail.load()){
  if(r->Read(cursor,x)){assert(x.serial==cursor+1 && x.object==x.batch && x.value==x.ns);++cursor;copied=cursor;if(cursor%64==0)std::this_thread::sleep_for(std::chrono::microseconds(25));}else std::this_thread::yield();}});
 std::vector<std::thread> producers;
 for(uint64_t t=1;t<=4;++t)producers.emplace_back([&,t]{for(uint64_t i=0;!halt.load();++i)r->Push({0,i,t,CpEnter,t,0,t,i});});
 auto deadline=std::chrono::steady_clock::now()+std::chrono::seconds(5);
 while(copied<3*Capacity && std::chrono::steady_clock::now()<deadline)std::this_thread::yield();
 assert(copied>=3*Capacity);r->Stop();halt=true;
 for(auto& t:producers)t.join();while((r->gate.load()&~Closed)!=0)std::this_thread::yield();finish=true;consumer.join();
 assert(r->attempts==r->tail+r->lost && r->tail==copied && r->tail==r->head);
 auto before=r->attempts.load();assert(!r->Push({}));assert(r->attempts==before && !r->Arm());
 auto unused=std::make_unique<Ring>();unused->Stop();assert(!unused->Arm());
 auto seal=std::make_unique<Ring>();assert(seal->Arm());assert(seal->Enter());seal->Stop();assert((seal->gate.load()&~Closed)==1);seal->Leave();assert((seal->gate.load()&~Closed)==0);
 std::printf("PASS cycles=4 copied=%llu attempts=%llu lost=%llu stop_during_emission=1 seal_inflight=1 storage_bytes=%llu\n",(unsigned long long)copied.load(),(unsigned long long)r->attempts.load(),(unsigned long long)r->lost.load(),(unsigned long long)sizeof(Ring));
#else
 assert(!Arm() && !Armed() && Sealed() && !StorageBytes());Event e;assert(!Read(0,e));Stop();puts("PASS OFF");
#endif
}
