// SPDX-License-Identifier: MIT
#include "t3187_ledger.h" // Existing ledger, frozen from a3ea2259 by test.py.
#include "backend_fixture.h"
#include <thread>
#include <semaphore>
#include <chrono>
#include <numeric>
#include <algorithm>
#include <time.h>
#include <cstdio>
static T3187::Ledger ledger;
static std::mutex guard;
static clockid_t main_clock;
static std::thread::id main_thread;
static std::binary_semaphore entered(0);
static bool notify=false;
static std::vector<uint64_t> admitted,waited,lock_ids;
static std::vector<T3187::Totals> cuts;
static uint64_t wall(){return std::chrono::steady_clock::now().time_since_epoch().count();}
static LiftFrameThread point(){timespec ts{};assert(!clock_gettime(main_clock,&ts));LiftFrameThread p{};p.handle=1;p.tid=2;p.generation=3;p.frequency=1000000000;p.wall_begin=p.wall_end=wall();p.ticks=uint64_t(ts.tv_sec)*1000000000+ts.tv_nsec;return p;}
extern "C" uint64_t lift_frame_wait_begin_detail(unsigned kind,uint64_t detail){
 assert(std::this_thread::get_id()==main_thread);std::lock_guard g(guard);
 if(kind==LF_TICKET)waited.push_back(detail);if(kind==LF_LOCK)lock_ids.push_back(detail);
 auto t=ledger.Enter(kind,point());if(notify){notify=false;entered.release();}return t;
}
extern "C" void lift_frame_wait_end(uint64_t t){if(t){std::lock_guard g(guard);ledger.Leave(t,point());}}
extern "C" void lift_joint_admit(uint64_t t){admitted.push_back(t);}
static void cut(){std::lock_guard g(guard);cuts.push_back(ledger.Cut(point()));}
static void contend(std::mutex& target){
 std::binary_semaphore held(0);
 std::thread owner([&]{std::unique_lock lock(target);held.release();entered.acquire();std::this_thread::sleep_for(std::chrono::milliseconds(8));cut();std::this_thread::sleep_for(std::chrono::milliseconds(8));});
 held.acquire();notify=true;{LiftFrameLock lock(target);}owner.join();
}
static uint64_t sum(const auto& a){return std::accumulate(a.begin(),a.end(),uint64_t{});}
int main(){
 main_thread=std::this_thread::get_id();assert(!pthread_getcpuclockid(pthread_self(),&main_clock));auto first=point();ledger.Cut(first);
 // Both production lock classes, real holder contention, cuts during blocking.
 std::mutex submit,presentation;contend(submit);contend(presentation);cut();
 assert(lock_ids==std::vector<uint64_t>({(uintptr_t)&submit,(uintptr_t)&presentation}));
 assert(cuts.size()==3&&cuts[0].wall[LF_LOCK]>0&&cuts[1].wall[LF_LOCK]>0&&cuts[2].wall[LF_LOCK]>0);
 {LiftFrameLock fast(submit);}assert(lock_ids.size()==2); // no contention, no scope.
 FakeGpu gpu;T2004::Queue<FakeGpu> q;bool fault=false;uint32_t word=0x80000000;LiftVcSpan d{0x500000,&word,1};
 auto enqueue=[&]{q.Enqueue(gpu,fault,&d,1,nullptr,0,T2004::CaptureCopy,T2004::ReleaseCopy,nullptr,[](auto,auto){return true;});};
 enqueue();gpu.Step();gpu.Step();q.Retire(gpu);q.Wait(gpu);assert(admitted.size()==1&&waited.empty()); // admitted != waited
 enqueue();q.Wait(gpu);assert(waited==std::vector<uint64_t>({2}));
 for(int i=0;i<5;i++)enqueue();assert(waited.back()==3);q.Wait(gpu); // admission backpressure scope
 enqueue();gpu.device_lost=true;bool rejected=false;try{q.Wait(gpu);}catch(const std::runtime_error&){rejected=true;}assert(rejected&&!q.empty());gpu.Stop();assert(!ledger.depth);
 // Nested scopes are exclusive: inner GPU replaces outer ticket until leave.
 {LiftFrameWaitScope cp(LF_TICKET,999);{LiftFrameWaitScope gpu_scope(LF_GPU);std::this_thread::sleep_for(std::chrono::milliseconds(3));}std::this_thread::sleep_for(std::chrono::milliseconds(3));}
 auto last=point();T3187::Totals tail;{std::lock_guard g(guard);tail=ledger.Cut(last);}cuts.push_back(tail);
 uint64_t total=0,cpu=0,rest=0;for(auto& c:cuts){assert(!c.errors);total+=sum(c.wall);cpu+=sum(c.cpu);rest+=c.wall[LF_REST];}
 assert(total==last.wall_end-first.wall_end&&cpu==last.ticks-first.ticks&&rest>0&&tail.wall[LF_GPU]>0&&tail.wall[LF_TICKET]>0);
 // Existing ledger rejects bad tokens, failed CPU reads and regressing ticks.
 T3187::Ledger bad;bad.Cut(first);bad.Leave(999,last);assert(bad.sums.errors&&bad.broken);
 bad={};bad.Cut(first);auto invalid=last;invalid.rc=77;assert(bad.Cut(invalid).errors);
 bad={};bad.Cut(last);assert(bad.Cut(first).errors);
 printf("PASS real lock contention, crossed cuts, admitted/unwaited, ticket failure retention; exclusive_wall_ns=%llu cpu_ticks=%llu residual_wall_ns=%llu errors=0\n",(unsigned long long)total,(unsigned long long)cpu,(unsigned long long)rest);
}
