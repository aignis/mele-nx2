
#include "t8_invalidation_queue.h"
#include <cassert>
#include <thread>
#include <vector>
#include <atomic>
#include <mutex>
#include <cstdio>
using State=T8::InvalidationQueue::State;
int main(){
 T8::InvalidationQueue q;q.Open(0,1000000);q.Push(100,4);q.Push(20,3);auto b=q.Take();assert(b.count==2&&b.ranges[0].begin==100&&b.ranges[1].begin==20);
 q.Push(20,10);q.Push(30,10);q.Push(22,2);b=q.Take();assert(b.count==1&&b.ranges[0].begin==20&&b.ranges[0].end==40);
 // Every gap is unmapped/GPU-only. Applying or even testing mapping on a synthesized union fails.
 unsigned applied=0;auto apply=[&]{auto a=q.Take();assert(!a.failed);for(size_t j=0;j<a.count;j++){assert(a.ranges[j].end-a.ranges[j].begin==4);assert(a.ranges[j].begin%8==0);applied++;}};
 for(int i=0;i<1000;i++){auto a=q.Push(i*8,4);if(a.state==State::Full){apply();assert(q.Push(i*8,4).state==State::Accepted);}else assert(a.state==State::Accepted);}apply();assert(applied==1000);
 // Invalid range and Take use the SAME mutex: pause producer AFTER Push returns.
 std::atomic<bool> returned=false,finish=false;
 std::thread bad([&]{assert(q.Push(UINT64_MAX-1,5).state==State::Invalid);returned=true;while(!finish)std::this_thread::yield();});
 while(!returned)std::this_thread::yield();assert(q.Take().failed);assert(q.Take().failed);finish=true;bad.join();
 auto session=q.Push(0,0).session;q.Take(true);assert(q.Push(4,4).state==State::Closed);q.Open(0,1000000);assert(!q.Current(session));assert(!q.Take().failed);
 constexpr int N=10000,T=4;std::vector<bool> seen(N*T);std::atomic<int> done=0;std::mutex api;
 auto consume=[&]{auto a=q.Take();assert(!a.failed);for(size_t j=0;j<a.count;j++)for(int i=a.ranges[j].begin/8;i<N*T&&uint64_t(i*8+4)<=a.ranges[j].end;i++)seen[i]=true;};
 std::vector<std::thread> ts;
 for(int t=0;t<T;t++)ts.emplace_back([&,t]{for(int i=0;i<N;i++){auto a=q.Push((t*N+i)*8,4);if(a.state==State::Full){std::lock_guard lock(api);consume();seen[t*N+i]=true;}else assert(a.state==State::Accepted);}done++;});
 while(done<T){std::lock_guard lock(api);consume();}for(auto& t:ts)t.join();{std::lock_guard lock(api);consume();}for(bool v:seen)assert(v);
 puts("QUEUE PASS: FIFO, exact gap preservation, backpressure, sticky fault concurrency, sessions, 4 producers + consumer");
}
