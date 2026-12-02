#include "renderer_lab_impl.h"
#include "blackbox116.h"
#include <cassert>
#include <thread>
#include <vector>
#include <cstdio>
int main(){
 RendererLabV1Snapshot s{};assert(renderer_lab_v1_snapshot(&s,sizeof s)==0&&s.active_options==0&&s.struct_size==104);
 assert(renderer_lab_v1_snapshot(nullptr,sizeof s)==-1);assert(renderer_lab_v1_snapshot(&s,sizeof s-1)==-1);
 std::vector<std::thread> writers;
 for(unsigned t=0;t<4;++t)writers.emplace_back([t]{for(unsigned i=0;i<10000;++i){auto handle=uint64_t(t+1)*4096;assert(renderer_lab_v1_request((i&1)?2:0)==0);Blackbox116::Create(1,handle,4096);Blackbox116::Address(handle,0x50000000+handle);Blackbox116::Life(2,1,handle,0,4096,i,i-1);Blackbox116::Observed(i,1);}});
 for(unsigned i=0;i<100000;++i){RendererLabBlackbox::ApplyAtIdleBoundary();assert(renderer_lab_v1_snapshot(&s,sizeof s)==0);assert((s.active_options&~2u)==0&&s.candidate_bytes==0);}
 for(auto& t:writers)t.join();
 assert(renderer_lab_v1_request(2)==0);RendererLabBlackbox::ApplyAtIdleBoundary();auto old=Blackbox116::events.next.load();
 Blackbox116::Create(1,999,512);Blackbox116::Address(999,0x60000000);auto r=Blackbox116::Lookup(1,999);assert(r.generation&&r.size==512&&r.address==0x60000000);assert(Blackbox116::events.next.load()==old);
 assert(renderer_lab_v1_request(0)==0);assert(!RendererLabBlackbox::Recording());RendererLabBlackbox::ApplyAtIdleBoundary();assert(RendererLabBlackbox::Recording());
 Blackbox116::Life(2,1,999);assert(Blackbox116::events.next.load()==old+1);r=Blackbox116::Lookup(1,999);assert(r.generation&&r.address==0x60000000);
 std::puts("PASS four writers, 100000 boundaries, live registry OFF/ON/OFF");
}
