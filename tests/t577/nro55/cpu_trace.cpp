#include "t55_cpu_trace.h"
#include <cassert>
#include <memory>
#include <string>
#include <thread>
#include <vector>
using namespace T55;
static std::string dump(Trace& t,unsigned budget=64){std::string s;t.Dump([&](const char* p,int n){s.append(p,n);},budget);return s;}
int main(){
 auto t=std::make_unique<Trace>();
 auto gen=t->Life(1,0x123,64,true);
 assert(gen==1);
 t->Use(1,0x123,gen,63,2,7,10);
 assert(t->rows[1].fault==Range);
 t->Life(1,0x123,0,false);
 assert(t->rows[2].fault==Pending);
 t->Use(1,0x123,gen,0,1,7,10);
 assert(t->rows[3].fault==Dead);
 auto gen2=t->Life(1,0x123,64,true);
 assert(gen2==2 && (t->rows[4].fault&Pending));
 t->Use(1,0x123,gen,0,1,7,10);
 assert(t->rows[5].fault==Generation);
 t->Complete(7,10);
 t->Life(1,0x123,0,false);
 assert(t->rows[7].fault==None);
 t->Use(1,0x999,1,0,1,7,11);assert(t->rows[8].fault==Unknown);
 t->Use(1,0x123,gen2,UINT64_MAX,2,7,12);assert(t->rows[9].fault==(Dead|Range));
 puts("PASS injected range overflow / use-after-destroy / generation reuse / destroy-pending / unknown handle");
 auto before=t->total;t->Freeze();t->Life(1,0x888,0,true);assert(t->total==before);
 puts(dump(*t).c_str());
 auto busy=std::make_unique<Trace>();busy->lock.test_and_set();busy->Freeze();assert(dump(*busy).find("snapshot=unavailable")!=std::string::npos);busy->lock.clear();
 puts("PASS fatal busy producer finite / no mutable read / post-freeze publication rejected");
 auto concurrent=std::make_unique<Trace>();std::atomic<bool> start{};
 std::vector<std::thread> threads;
 for(unsigned i=0;i<8;++i)threads.emplace_back([&]{while(!start.load()){};for(unsigned j=0;j<20000;++j){Row v{};v.name="synthetic_internal_dispatch";concurrent->Record(v);}});
 start=true;for(auto& thread:threads)thread.join();
 assert(concurrent->total+concurrent->lost==160000);assert(concurrent->total<=160000);
 concurrent->Freeze();auto s=dump(*concurrent);assert(s.find("gpu_prefix_proof=0")!=std::string::npos);puts(s.substr(0,s.find('\n')).c_str());
 puts("PASS concurrent producers exact accounting / bounded wrap / CPU freeze");
 auto full=std::make_unique<Trace>();for(unsigned i=1;i<=Resources+1;++i)full->Life(1,i,8,true);assert(full->table_full==1);assert(full->rows[(full->total-1)%Capacity].fault==(Unknown|TableFull));
 puts("PASS fixed resource capacity reports exhaustion without aliasing");
}
