// SPDX-License-Identifier: GPL-2.0-or-later
#include "sample.h"
#include <cassert>
#include <cstdio>
#include <stop_token>
using namespace TimestampProbe;
int main(){
 for(uint64_t epoch=1;epoch<=20;++epoch){
  T2720::Ring<2> slots;auto a=slots.Reserve(epoch,0,epoch),b=slots.Reserve(epoch,8,epoch);
  Samples first{250,0,14,1};Interval out{};T2720::Clock clock;
  assert(!Ready(true,true,first));first.start_available=1;assert(!Ready(false,true,first));assert(!Ready(true,false,first));assert(Ready(true,true,first));
  Samples changed=first;changed.end++;
  assert(!CompareAndAdvance(clock,first,changed,8,2.5,out));assert(!clock.started);
  changed=first;changed.end_available=0;assert(!CompareAndAdvance(clock,first,changed,8,2.5,out));
  for(unsigned delay: {0u,1u,1000u}){auto local=clock;unsigned pauses=0,labels=0;std::stop_source stop;
   assert(T2720::Await(stop.get_token(),[&]{return pauses>=delay;},[&]{assert(CompareAndAdvance(local,first,first,8,2.5,out));++labels;},[&]{++pauses;}));assert(labels==1&&out.delta==40&&out.delayed_delta==40);}
  bool full=false;try{slots.Reserve(2,16,epoch);}catch(...){full=true;}assert(full);
  slots.Release(a);slots.Release(b);a=slots.Reserve(epoch+1,0,epoch+1);assert(slots.slots[a].generation==2);
  bool stale=false;try{slots.Check(a,1,epoch);}catch(...){stale=true;}assert(stale);
  std::stop_source stop;unsigned labels=0;assert(!T2720::Await(stop.get_token(),[]{return false;},[&]{++labels;},[&]{stop.request_stop();}));assert(!labels&&slots.slots[a].used);
 }
 T2720::Clock c;Samples x{1000,1,2000,1};Interval out{};assert(CompareAndAdvance(c,x,x,64,1,out));assert(out.delta==800);
 puts("PASS 20 epochs; ticket/availability gates; alternating availability; same-query delayed delta; changed query rejection; cancellation; exhaustion/reuse/generation; synthetic wrap; 800MHz");
}
