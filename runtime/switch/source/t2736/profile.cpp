// SPDX-License-Identifier: MIT
#include "t3018_profile.h"
#include <array>
#include <atomic>
#include <chrono>
#include <cstdio>
#include <mutex>
#include <string>
#include <inttypes.h>
#include <map>
#include <thread>
namespace {
using Clock=std::chrono::steady_clock;
uint64_t now(){return std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now().time_since_epoch()).count();}
struct Row {uint64_t ticket{},ns{},segments{};unsigned frame{},route{},opcode{};bool used{};};
std::array<Row,16384> rows;
std::array<std::pair<uint64_t,uint64_t>,4096> bindings;
std::mutex lock;
std::atomic<bool> enabled{},started{};
std::atomic<unsigned> frame{};
std::atomic<uint64_t> lost{},overflow_ns{},overhead{},calls{};
std::array<std::array<std::atomic<uint64_t>,4>,4> counts;
std::string path;
struct Context {uint64_t ticket{},start{};unsigned frame{},route{},opcode=257;bool active{};};
std::map<std::thread::id,Context> contexts;
Context& context(){return contexts[std::this_thread::get_id()];}
#define ctx context()
void flush_context(Context& c,uint64_t t){
 if(!c.active)return;
 const uint64_t elapsed=t-c.start;
 size_t i=(c.ticket*131+c.frame*1031+c.route*259+c.opcode)%rows.size();
 for(size_t n=0;n<rows.size();++n,i=(i+1)%rows.size()){
  auto& r=rows[i];
  if(!r.used){r={c.ticket,0,0,c.frame,c.route,c.opcode,true};}
  if(r.ticket==c.ticket&&r.frame==c.frame&&r.route==c.route&&r.opcode==c.opcode){r.ns+=elapsed;++r.segments;return;}
 }
 overflow_ns+=elapsed;
}
struct Guard {
 std::lock_guard<std::mutex> guard;uint64_t t;
 Guard():guard(lock),t(now()){flush_context(ctx,t);ctx.start=t;}
 ~Guard(){auto end=now();overhead+=end-t;++calls;ctx.start=end;}
};
}
extern "C" void r0p_begin(const char* p) noexcept {
 std::lock_guard<std::mutex> g(lock);path=std::string(p)+".profile.json";rows={};bindings={};
 for(auto& f:counts)for(auto& c:f)c=0;
 frame=0;lost=overflow_ns=overhead=calls=0;contexts.clear();ctx={};started=true;enabled=true;
}
extern "C" void r0p_active(unsigned active) noexcept {if(!enabled)return;Guard g;ctx.active=enabled.load()&&active;ctx.frame=frame.load();}
extern "C" void r0p_select(uint64_t ticket,unsigned route,unsigned opcode) noexcept {if(!enabled)return;Guard g;ctx.ticket=ticket;ctx.route=route;ctx.opcode=opcode;ctx.frame=frame.load();}
extern "C" void r0p_count(unsigned kind,uint64_t n) noexcept {if(enabled&&kind<4)counts[frame.load()<3?frame.load():3][kind]+=n;}
extern "C" void r0p_frame() noexcept {if(!enabled)return;Guard g;const unsigned next=frame.fetch_add(1)+1;for(auto& [id,c]:contexts){flush_context(c,g.t);c.start=g.t;c.frame=next;if(next>=3)c.active=false;}if(next>=3)enabled=false;}
extern "C" void r0p_loss(uint64_t n) noexcept {lost+=n;}
extern "C" void r0p_end() noexcept {
 if(!started.exchange(false))return;
 {Guard g;for(auto& [id,c]:contexts){flush_context(c,g.t);c.active=false;}enabled=false;}
 std::lock_guard<std::mutex> g(lock);FILE* f=fopen(path.c_str(),"wx");if(!f){fprintf(stderr,"T3018 PROFILE_WRITE_FAILED %s\n",path.c_str());return;}
 fprintf(f,"{\"schema\":1,\"clock\":\"steady_clock_nanoseconds\",\"scope\":\"CP active resume segments; no GPU duration\",\"lost_detail_chunks\":%" PRIu64 ",\"unattributed_table_ns\":%" PRIu64 ",\"instrumentation_ns\":%" PRIu64 ",\"instrumentation_calls\":%" PRIu64 ",\"rows\":[",lost.load(),overflow_ns.load(),overhead.load(),calls.load());
 bool comma=false;for(auto& r:rows)if(r.used){fprintf(f,"%s{\"ticket\":%" PRIu64 ",\"frame\":%u,\"route\":%u,\"opcode\":%u,\"ns\":%" PRIu64 ",\"segments\":%" PRIu64 "}",comma?",":"",r.ticket,r.frame,r.route,r.opcode,r.ns,r.segments);comma=true;}
 fprintf(f,"],\"frames\":[");for(unsigned i=0;i<4;++i)fprintf(f,"%s{\"frame\":%u,\"packets\":%" PRIu64 ",\"draws\":%" PRIu64 ",\"state_changes\":%" PRIu64 ",\"pipelines_created\":%" PRIu64 "}",i?",":"",i,counts[i][0].load(),counts[i][1].load(),counts[i][2].load(),counts[i][3].load());
 fprintf(f,"]}\n");if(fclose(f))fprintf(stderr,"T3018 PROFILE_CLOSE_FAILED\n");else fprintf(stderr,"T3018 PROFILE_CLOSED %s lost=%" PRIu64 "\n",path.c_str(),lost.load());
}

extern "C" void r0p_bind(uint64_t task,uint64_t ticket) noexcept {if(!enabled)return;std::lock_guard<std::mutex> g(lock);for(auto& b:bindings)if(!b.first||b.first==task){b={task,ticket};return;}}
extern "C" uint64_t r0p_ticket(uint64_t task) noexcept {if(!enabled)return 0;std::lock_guard<std::mutex> g(lock);for(auto& b:bindings)if(b.first==task)return b.second;return 0;}
