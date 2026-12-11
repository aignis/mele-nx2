// SPDX-License-Identifier: MIT
#include "t2736_hooks.h"
#include "t3018_profile.h"
#include <cassert>
#include <chrono>
#include <thread>
#include <string>
#include <cstdio>
extern "C" int r0v3_begin(const char*,uint64_t,uint64_t);
extern "C" void r0v3_test_hold(int);
int main(int argc,char** argv){
 assert(argc==3);std::string mode=argv[2];
 if(mode!="off")assert(r0v3_begin(argv[1],3018,64*1024*1024)==0);
 auto start=std::chrono::steady_clock::now();uint64_t sum=0;
 if(mode=="crossframe"){
  T3018::Enter(1);T3018::Packet packet(0,0xc0002700);
  std::thread closer([]{std::this_thread::sleep_for(std::chrono::milliseconds(5));for(int i=0;i<3;++i){R0V3Event e{};e.kind=RV_FRAME;lift_r0v3_event(&e,nullptr,0);}});
  std::this_thread::sleep_for(std::chrono::milliseconds(30));closer.join();T3018::Leave();lift_r0v3_stop();printf("{\"ns\":0,\"checksum\":0}\n");return 0;
 }
 if(mode=="saturation")r0v3_test_hold(1);
 for(unsigned f=0;f<3;++f){
  R0V3Event bind{};bind.kind=RV_BIND;bind.task=3018;bind.ticket=f+1;lift_r0v3_event(&bind,nullptr,0);
  T3018::Enter(r0p_ticket(3018));
  for(unsigned i=0;i<1000;++i){
   T3018::Packet packet(0,0xc0002700);
   for(unsigned j=0;j<1000;++j)sum=(sum*1664525+1013904223)^j;
   r0p_count(1,1);if(i%2==0)r0p_count(2,1);if(i==0)r0p_count(3,1);
   R0V3Event e{};e.kind=RV_PACKET;e.task=3018;e.aux=0xc0002700;e.count=2;uint32_t words[]={0xc0002700,i};
   lift_r0v3_event(&e,words,sizeof words);
   if(mode=="timing"&&i==0){auto* p=T3018::Pause();std::this_thread::sleep_for(std::chrono::milliseconds(20));T3018::Resume(p);std::this_thread::sleep_for(std::chrono::milliseconds(4));}
  }
  T3018::Leave();R0V3Event frame{};frame.kind=RV_FRAME;lift_r0v3_event(&frame,nullptr,0);
  if(mode=="saturation")assert(lift_r0v3_enabled()==(f<2));
 }
 if(mode=="saturation")r0v3_test_hold(0);
 lift_r0v3_stop();
 auto ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-start).count();
 printf("{\"ns\":%lld,\"checksum\":%llu}\n",(long long)ns,(unsigned long long)sum);
}
