// SPDX-License-Identifier: MIT
#include "t3039_sample.h"
#include <array>
#include <atomic>
#include <mutex>
#include <chrono>
#include <cstdio>
#include <string>
#include <inttypes.h>
#ifdef __SWITCH__
#include <switch.h>
#include "lift_2c0.h"
#else
#include <time.h>
#include <unistd.h>
#include <sys/syscall.h>
#endif
namespace {
constexpr unsigned Keys=4*258,Capacity=4096;
struct Reading {uint64_t ticks{},frequency{},wall_before{},wall_after{};uint32_t handle{},rc{};};
struct Border {Reading reading;unsigned frame;};
std::array<Border,3> borders;unsigned border_count{};
#ifndef __SWITCH__
std::atomic<uint32_t> native_cp_handle{};
#endif
struct Bin {std::atomic<uint64_t> seen{},selected{};uint64_t valid{},bad{},boundary{},ticks{};double squares{};};
struct Observation {uint64_t ticket{},ticks{};unsigned key{},frame{},handle{};};
std::array<Bin,Keys> bins;
std::array<Observation,Capacity> observations;
std::mutex mutex;
std::atomic<bool> accepting{},sampling_open{};
std::atomic<uint64_t> generation{},outstanding{},read_calls{},read_failures{},read_wall{},reader_max{},reader_min{},dropped{};
std::atomic<unsigned> frame{},last_rc{};
uint64_t frequency{},seed=0x3039;unsigned log_period=6,used{};
std::string path;
thread_local uint64_t rng{},local_generation{};
#ifdef R0V3_TEST
std::atomic<unsigned> test_reader{},test_packet_reads{};
#endif
uint64_t wall(){return std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count();}
Reading read_cpu(bool border=false){
 Reading r;auto before=wall();r.wall_before=before;
#ifdef R0V3_TEST
 if(test_reader.load()==1)r.rc=0xffff3039;
 else
#endif
 {
#ifdef __SWITCH__
  r.handle=lift_2c0_role_handle(LIFT_2C0_CP);
  r.frequency=armGetSystemTickFreq();
  // Never substitute a different thread or a wall-clock frequency on failure.
  if(!r.handle||(!border&&r.handle!=threadGetCurHandle()))r.rc=0xffff303a;
  else if(!r.frequency)r.rc=0xffff303b;
  else {r.rc=svcGetInfo(&r.ticks,InfoType_ThreadTickCount,r.handle,TickCountInfo_Total);
   if(border&&r.handle!=lift_2c0_role_handle(LIFT_2C0_CP))r.rc=0xffff3050;
  }
#else
  timespec t{};r.frequency=1000000000;
  if(!border)native_cp_handle=uint32_t(syscall(SYS_gettid));
  r.handle=native_cp_handle.load();
  // Linux test equivalent: query the registered CP, even from a presenter thread.
  const clockid_t clock=clockid_t((~r.handle<<3)|6u);
  if(!r.handle||clock_gettime(clock,&t))r.rc=0xffff303c;
  else r.ticks=uint64_t(t.tv_sec)*1000000000+t.tv_nsec;
#endif
 }
#ifdef R0V3_TEST
 // Border queries must not change the packet-pair fault injection phase.
 if(!border&&test_reader.load()==2&&(test_packet_reads.fetch_add(1)&1))r.ticks=0;
 if(test_reader.load()==3)++r.handle;
#endif
 r.wall_after=wall();auto cost=r.wall_after-before;read_calls.fetch_add(1);read_wall.fetch_add(cost);
 auto lo=reader_min.load();while(cost<lo&&!reader_min.compare_exchange_weak(lo,cost)){}
 auto hi=reader_max.load();while(cost>hi&&!reader_max.compare_exchange_weak(hi,cost)){}
 if(r.rc){++read_failures;last_rc=r.rc;}
 return r;
}
bool selected(){
 const auto g=generation.load();if(local_generation!=g){local_generation=g;rng=seed?seed:1;}
 rng^=rng<<13;rng^=rng>>7;rng^=rng<<17;
 return !(rng&((uint64_t(1)<<log_period)-1));
}
}
extern "C" void r0s_configure(unsigned log,uint64_t value) noexcept {if(!sampling_open){log_period=log>16?16:log;seed=value;}}
extern "C" void r0s_begin_capture(const char* p,unsigned enabled) noexcept {
 std::lock_guard<std::mutex> g(mutex);path=std::string(p)+".cpu.json";
 for(auto& b:bins){b.seen=0;b.selected=0;b.valid=b.bad=b.boundary=b.ticks=0;b.squares=0;}
 border_count=0;
#ifdef R0V3_TEST
 test_packet_reads=0;
#endif
#ifndef __SWITCH__
 native_cp_handle=0;
#endif
 used=0;frequency=0;outstanding=read_calls=read_failures=read_wall=reader_max=dropped=0;reader_min=UINT64_MAX;frame=0;last_rc=0;++generation;sampling_open=enabled;accepting=enabled;
}
extern "C" void r0s_start(R0CpuSample* s,unsigned route,unsigned opcode,uint64_t ticket) noexcept {
 if(!accepting||!s||route>=4||opcode>=258)return;
 s->generation=generation.load();s->ticket=ticket;s->key=route*258+opcode;s->frame=frame.load();++bins[s->key].seen;
 if(!selected())return;
 ++bins[s->key].selected;++outstanding;s->flags=1;r0s_resume(s);
}
extern "C" void r0s_resume(R0CpuSample* s) noexcept {
 if(!s||!(s->flags&1)||s->generation!=generation.load()||!sampling_open||s->flags&4)return;
 auto r=read_cpu();if(r.rc){s->flags|=4;return;}
 if(s->frequency&&(s->frequency!=r.frequency||s->handle!=r.handle)){s->flags|=4;return;}
 s->frequency=r.frequency;s->handle=r.handle;s->start=r.ticks;s->flags|=2;
}
extern "C" void r0s_pause(R0CpuSample* s) noexcept {
 if(!s||!(s->flags&2)||s->generation!=generation.load()||!sampling_open)return;
 auto r=read_cpu();s->flags&=~2u;
 if(r.rc||r.frequency!=s->frequency||r.handle!=s->handle||r.ticks<s->start){s->flags|=4;return;}
 s->ticks+=r.ticks-s->start;
}
extern "C" void r0s_stop(R0CpuSample* s) noexcept {
 if(!s||!(s->flags&1)||s->generation!=generation.load())return;
 r0s_pause(s);
 std::lock_guard<std::mutex> g(mutex);--outstanding;
 if(sampling_open){auto& b=bins[s->key];
  if(s->flags&4)++b.bad;
  else if(s->frame!=frame.load())++b.boundary;
  else {++b.valid;b.ticks+=s->ticks;b.squares+=double(s->ticks)*s->ticks;frequency=s->frequency;
   if(used<Capacity)observations[used++]={s->ticket,s->ticks,s->key,s->frame,s->handle};else ++dropped;}
 }
 s->flags=0;
}
extern "C" void r0s_frame() noexcept {
 std::lock_guard<std::mutex> g(mutex);if(!sampling_open)return;
 const auto next=frame.fetch_add(1)+1;
 if(border_count<borders.size())borders[border_count++]={read_cpu(true),next};
 if(next>=3)accepting=false;
}
extern "C" void r0s_end_capture() noexcept {
 accepting=false;std::lock_guard<std::mutex> g(mutex);if(!sampling_open.exchange(false))return;
 // Separate array is directly consumable by T3038 --cpu-snapshots.
 const auto border_path=path.substr(0,path.size()-9)+".cpu-snapshots.json";
 FILE* bf=fopen(border_path.c_str(),"wx");
 if(!bf)fprintf(stderr,"T3050 CPU_BORDERS_WRITE_FAILED %s\n",border_path.c_str());
 else {
  fprintf(bf,"[");for(unsigned i=0;i<border_count;++i){const auto& b=borders[i];const auto& r=b.reading;
   fprintf(bf,"%s{\"frame\":%u,\"handle\":%u,\"frequency_hz\":%" PRIu64 ",\"cp_ticks\":%" PRIu64 ",\"rc\":%u,\"wall_before_ns\":%" PRIu64 ",\"wall_after_ns\":%" PRIu64 "}",i?",":"",b.frame,r.handle,r.frequency,r.ticks,r.rc,r.wall_before,r.wall_after);
  }fprintf(bf,"]\n");if(fclose(bf))fprintf(stderr,"T3050 CPU_BORDERS_CLOSE_FAILED\n");
 }
 FILE* f=fopen(path.c_str(),"wx");if(!f){fprintf(stderr,"T3039 CPU_WRITE_FAILED %s\n",path.c_str());return;}
 fprintf(f,"{\"schema\":1,\"provider\":\"%s\",\"frequency_hz\":%" PRIu64 ",\"period_packets\":%u,\"selection\":\"Bernoulli xorshift64 p=1/period; not a fixed-time sampler\",\"seed\":%" PRIu64 ",\"read_calls\":%" PRIu64 ",\"read_failures\":%" PRIu64 ",\"last_result\":%u,\"reader_wall_ns\":%" PRIu64 ",\"reader_wall_min_ns\":%" PRIu64 ",\"reader_wall_max_ns\":%" PRIu64 ",\"outstanding_samples\":%" PRIu64 ",\"dropped_observation_records\":%" PRIu64 ",\"opcodes\":[",
#ifdef __SWITCH__
 "Horizon svcGetInfo ThreadTickCount CP role all cores",
#else
 "LOCAL CLOCK_THREAD_CPUTIME_ID; not Horizon validation",
#endif
 frequency,1u<<log_period,seed,read_calls.load(),read_failures.load(),last_rc.load(),read_wall.load(),read_calls?reader_min.load():0,reader_max.load(),outstanding.load(),dropped.load());
 bool comma=false;for(unsigned i=0;i<Keys;++i){auto& b=bins[i];if(!b.seen)continue;
 fprintf(f,"%s{\"route\":%u,\"opcode\":%u,\"packets\":%" PRIu64 ",\"selected\":%" PRIu64 ",\"valid\":%" PRIu64 ",\"failed\":%" PRIu64 ",\"cross_frame\":%" PRIu64 ",\"observed_cpu_ticks\":%" PRIu64 ",\"sum_squared_cpu_ticks\":%.17g}",comma?",":"",i/258,i%258,b.seen.load(),b.selected.load(),b.valid,b.bad,b.boundary,b.ticks,b.squares);comma=true;}
 fprintf(f,"],\"observations\":[");for(unsigned i=0;i<used;++i){auto& r=observations[i];fprintf(f,"%s{\"ticket\":%" PRIu64 ",\"frame\":%u,\"route\":%u,\"opcode\":%u,\"cpu_ticks\":%" PRIu64 ",\"thread_handle\":%u}",i?",":"",r.ticket,r.frame,r.key/258,r.key%258,r.ticks,r.handle);}
 fprintf(f,"],\"limits\":[\"Raw observed deltas include reader and instrumentation costs; never subtract a global correction.\",\"Unselected packets have unknown CPU duration; sampled packets crossing a frame are excluded from attributed time.\",\"Opcode counts cover packet hooks, not arbitrary CPU activity or presentation waits.\",\"Observation-buffer overflow preserves per-opcode aggregates but loses individual records.\",\"Reader wall cost includes API and clock scaffolding, excluding subsequent statistics updates; not isolated SVC CPU latency.\"]}\n");
 if(fclose(f))fprintf(stderr,"T3039 CPU_CLOSE_FAILED\n");else fprintf(stderr,"T3039 CPU_CLOSED %s reads=%" PRIu64 " failures=%" PRIu64 "\n",path.c_str(),read_calls.load(),read_failures.load());
}
#ifdef R0V3_TEST
extern "C" void r0s_test_reader(unsigned mode){test_reader=mode;}
#endif
