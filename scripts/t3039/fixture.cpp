// SPDX-License-Identifier: MIT
#include "t3018_profile.h"
#include "t2736_hooks.h"
#include <cassert>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <thread>
#include <time.h>
extern "C" int r0v3_begin(const char*,uint64_t,uint64_t);
extern "C" void r0s_test_reader(unsigned);
extern "C" void r0v3_test_hold(int);
uint64_t cpu(){timespec t{};assert(!clock_gettime(CLOCK_THREAD_CPUTIME_ID,&t));return uint64_t(t.tv_sec)*1000000000+t.tv_nsec;}
uint64_t checksum{};
void work(unsigned n){for(unsigned j=0;j<n;++j)checksum=(checksum*1664525+1013904223)^j;}
int main(int argc,char** argv){
 assert(argc==5);std::string mode=argv[2];auto log=unsigned(strtoul(argv[3],nullptr,10));auto seed=strtoull(argv[4],nullptr,10);
 r0p_configure(mode=="off"?5:6);r0s_configure(log,seed);
 if(mode=="failure")r0s_test_reader(1);if(mode=="regression")r0s_test_reader(2);
 assert(!r0v3_begin(argv[1],3039,64*1024*1024));
 if(mode=="crossframe"){
  T3018::Enter(1);{T3018::Packet p(0,0xc0002700);std::thread closer([]{std::this_thread::sleep_for(std::chrono::milliseconds(5));for(int i=0;i<3;++i){R0V3Event e{};e.kind=RV_FRAME;lift_r0v3_event(&e,nullptr,0);}});std::this_thread::sleep_for(std::chrono::milliseconds(30));closer.join();}T3018::Leave();lift_r0v3_stop();printf("{\"checksum\":0}\n");return 0;
 }
 uint64_t truth[2]{};unsigned packets=mode=="blocking"?12:mode=="overflow"?6000:2000;
 if(mode=="overflow")r0v3_test_hold(1);
 auto w0=std::chrono::steady_clock::now();auto c0=cpu();
 for(unsigned f=0;f<3;++f){
  R0V3Event bind{};bind.kind=RV_BIND;bind.task=3039;bind.ticket=f+1;lift_r0v3_event(&bind,nullptr,0);T3018::Enter(r0p_ticket(3039));
  for(unsigned i=0;i<packets;++i){
   auto k=i%2;T3018::Packet p(0,k?0xc0006900:0xc0002700);auto begin=cpu();
   if(mode=="blocking"&&k)std::this_thread::sleep_for(std::chrono::milliseconds(3));else work((mode=="overflow"?100:20000)*(k?4:1));
   truth[k]+=cpu()-begin;r0p_count(1,1);
   if(mode=="blocking"&&i==0){auto* saved=T3018::Pause();std::this_thread::sleep_for(std::chrono::milliseconds(5));T3018::Resume(saved);}
  }
  T3018::Leave();R0V3Event frame{};frame.kind=RV_FRAME;lift_r0v3_event(&frame,nullptr,0);
 }
 auto c1=cpu();auto w1=std::chrono::steady_clock::now();if(mode=="overflow")r0v3_test_hold(0);lift_r0v3_stop();
 printf("{\"thread_cpu_ns\":%llu,\"work_wall_ns\":%llu,\"truth_cpu_ns\":[%llu,%llu],\"packets\":%u,\"checksum\":%llu}\n",(unsigned long long)(c1-c0),(unsigned long long)std::chrono::duration_cast<std::chrono::nanoseconds>(w1-w0).count(),(unsigned long long)truth[0],(unsigned long long)truth[1],packets*3,(unsigned long long)checksum);
}
