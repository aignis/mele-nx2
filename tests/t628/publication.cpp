#include <atomic>
#include <thread>
#include <cassert>
#include <memory>
#include <string>
static std::atomic<int> stop_stage{-1},stage_seen{-1};
static std::atomic<bool> resume{};
static void hook(int stage,unsigned long long){if(stage==stop_stage.load()){stage_seen=stage;while(!resume.load())std::this_thread::yield();}}
#define T628_PUBLISH_HOOK(stage,seq) hook(stage,seq)
#include "t55_cpu_trace.h"
using namespace T55;
static std::string dump(Trace& t){std::string s;t.Dump([&](const char* p,int n){s.append(p,n);});return s;}
static unsigned rows(const std::string& s){unsigned n=0;size_t p=0;while((p=s.find("T55_ROW ",p))!=std::string::npos){++n;++p;}return n;}
int main(){
 for(int stage=0;stage<4;++stage){
  auto t=std::make_unique<Trace>();Row r{};r.name="published";r.count=Words;r.words.fill(UINT64_MAX);
  for(unsigned i=0;i<Capacity*2;++i)t->Record(r);
  stop_stage=stage;stage_seen=-1;resume=false;
  std::thread producer([&]{t->Record(r);});while(stage_seen!=stage)std::this_thread::yield();
  t->Freeze();auto s=dump(*t);assert(rows(s)==Capacity);assert(s.find("output_omitted=0")!=std::string::npos);assert(s.find("incomplete=1")!=std::string::npos);assert(s.find("ordinal=4096 ")!=std::string::npos);assert(s.find("ordinal=2049 ")!=std::string::npos);assert(s.find("ordinal=4097 ")==std::string::npos);assert(s.find("unavailable=0")!=std::string::npos);
  std::string parallel;std::thread reader([&]{parallel=dump(*t);});reader.join();assert(parallel==s);
  bool reentered=false;t->Dump([&](const char*,int){if(!reentered){reentered=true;assert(dump(*t)==s);}});
  resume=true;producer.join();stop_stage=-1;
  auto after=dump(*t);assert(rows(after)==Capacity);assert(after.find("incomplete=0")!=std::string::npos);assert(after.find("ordinal=4097 ")!=std::string::npos);
 }
 // Reader of an invalidated bank cannot interpret a partial payload or name.
 PublishedRow slot;Row r{};r.name="safe";r.ordinal=1;slot.Store(r);Row copy{};assert(slot.Read(1,copy));slot.sequence=0;slot.data[12]=UINT64_MAX;assert(!slot.Read(1,copy));
 // Continuous concurrent fatal snapshots race publication, never raw producer state.
 for(unsigned run=0;run<100;++run){auto t=std::make_unique<Trace>();std::atomic<bool> go{};std::thread w([&]{Row v{};v.name="racing";while(!go.load()){}for(unsigned i=0;i<5000;++i)t->Record(v);});go=true;auto s=dump(*t);w.join();assert(s.find("unavailable=0")!=std::string::npos);}
 puts("T628_PUBLICATION_PASS stages=4 retained=2048 wrap reentrant concurrent partial_payload rejected no_busy_total_loss");
}
