#include "t55_cpu_trace.h"
#include <cassert>
#include <thread>
#include <atomic>
using namespace T55;
int main(){
 for(unsigned i=0;i<Lifetimes+2;++i){trace.Life(1,77,64,true);trace.Life(1,77,0,false);}
 assert(trace.lifetime_used==Lifetimes && trace.lifetime_full==2);
 Row r{};assert(trace.lifetime[0].Read(r) && r.generation==1 && !r.words[2]);assert(trace.lifetime[Lifetimes-1].Read(r) && r.generation==Lifetimes);
 for(unsigned i=0;i<SemanticCapacity*2+1;++i){Row v{};v.kind=Kind::Submit;v.name="submit";trace.Record(v);}
 assert(trace.semantic_end==SemanticCapacity*2+1);
 for(unsigned i=0;i<SemanticCapacity;++i){auto seq=trace.semantic_end.load()-i;assert(trace.semantic[(seq-1)%SemanticCapacity][((seq-1)/SemanticCapacity)%2].Read(seq,r));}
 Snapshot snapshot;std::atomic<bool> ready{},done{};
 std::thread writer([&]{ready=true;for(unsigned i=1;i<20000;++i){Row v{};v.generation=i;std::array<uint64_t,8> links;links.fill(i);snapshot.Store(v,links);}done=true;});
 while(!ready){}unsigned reads=0;while(!done){Row v{};if(snapshot.ReadLinks(v)){for(unsigned j=0;j<8;++j)assert(v.words[j]==v.generation);++reads;}}writer.join();
 trace.Freeze();unsigned lines=0;trace.Dump([&](const char*,int){++lines;});
 printf("PASS capacity lifetime_retained=%u full=2 semantic_retained=%u semantic_overwritten=%u concurrent_atomic_links_reads=%u dump_lines=%u\n",Lifetimes,SemanticCapacity,SemanticCapacity+1,reads,lines);
}
