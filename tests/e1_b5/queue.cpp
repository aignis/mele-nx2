
#include "t8_invalidation_queue.h"
#include <cassert>
#include <thread>
#include <vector>
#include <atomic>
#include <cstdio>
int main(){
 T8::InvalidationQueue q;q.Open(0,1000000);
 assert(q.Push(100,4));assert(q.Push(20,3));auto b=q.Take();
 assert(b.count==2 && b.ranges[0].begin==100 && b.ranges[1].begin==20);
 q.Push(20,10);q.Push(30,10);q.Push(22,2);b=q.Take();assert(b.count==1&&b.ranges[0].begin==20&&b.ranges[0].end==40);
 for(int i=0;i<1000;i++)q.Push(i*8,4);
 b=q.Take();assert(b.collapsed>0&&b.count<=64);
 for(int i=0;i<1000;i++){bool found=false;for(size_t j=0;j<b.count;j++)found|=b.ranges[j].begin<=i*8&&b.ranges[j].end>=i*8+4;assert(found);}
 assert(!q.Push(UINT64_MAX-1,5));assert(!q.Push(999999,2));assert(q.Push(0,0));
 q.Take(true);q.Push(4,4);assert(!q.Take().count);q.Open(0,1000000);
 constexpr int N=10000,T=4;std::vector<bool> seen(N*T);std::atomic<int> done=0;std::vector<std::thread> ts;
 for(int t=0;t<T;t++)ts.emplace_back([&,t]{for(int i=0;i<N;i++)assert(q.Push((t*N+i)*8,4));done++;});
 auto consume=[&]{auto a=q.Take();for(size_t j=0;j<a.count;j++)for(int i=0;i<N*T;i++)if(a.ranges[j].begin<=i*8&&a.ranges[j].end>=i*8+4)seen[i]=true;};
 while(done<T)consume();for(auto& t:ts)t.join();consume();for(bool v:seen)assert(v);
 puts("QUEUE PASS: FIFO, coalescing, overflow coverage, bounds, lifecycle, 4 producers + consumer");
}
