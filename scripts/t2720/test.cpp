#include "video_core/renderer_vulkan/t2720_eop_clock.h"
#include <cassert>
#include <deque>
#include <vector>
#include <cstdio>
#include <stop_token>
struct Harness {
 T2720::Ring<2> ring; T2720::Clock clock;
 struct Op {unsigned slot;uint64_t gen,epoch,raw,ticket;bool available;bool label;};
 std::deque<Op> fifo;std::vector<uint64_t> out;uint64_t done{};
 unsigned record(uint64_t raw,uint64_t epoch,uint64_t ticket) {
  auto i=ring.Reserve(ticket,0x1000+fifo.size()*8,epoch);
  fifo.push_back({i,ring.slots[i].generation,epoch,raw,ticket,false,false}); return i;
 }
 void poll(){while(!fifo.empty()) {auto op=fifo.front();if(done<op.ticket || !op.available)return;
  if(op.label)out.push_back(999);else{ring.Check(op.slot,op.gen,op.epoch);out.push_back(clock.Convert(op.raw,8,2.5));ring.Release(op.slot);}fifo.pop_front();}}
};
int main(){
 for(unsigned delay: {0u,1u,1000u}) {
  Harness h;h.record(250,1,1);h.record(14,1,2);
  h.fifo.push_back({0,0,1,0,2,true,true});
  bool full=false;try{h.ring.Reserve(3,0,1);}catch(...){full=true;}assert(full);
  // Alternating completion/availability: later available must not pass start.
  h.done=2;h.fifo[1].available=true;for(unsigned i=0;i<delay+1;++i)h.poll();assert(h.out.empty());
  h.fifo[0].available=true;h.poll();assert((h.out==std::vector<uint64_t>{0,40,999}));
  auto slot=h.record(24,1,3);assert(h.ring.slots[slot].generation==2);
  bool stale=false;try{h.ring.Check(slot,1,1);}catch(...){stale=true;}assert(stale);
  h.fifo[0].available=true;h.poll();assert(h.out.size()==3);h.done=3;h.poll();assert(h.out.back()==60);
 }
 for(uint64_t epoch=1;epoch<=20;++epoch){Harness h;auto s=h.record(100+epoch,epoch,4);h.done=4;h.poll();assert(h.out.empty()&&h.ring.slots[s].used); // NOT_READY retains slot
  // Cancellation: destroy without publication; no slot recycled before GPU completion.
 }
 for(uint64_t epoch=1;epoch<=20;++epoch){Harness h;h.record(100+epoch,epoch,1);h.record(120+epoch,epoch,2);h.done=2;h.fifo[0].available=h.fifo[1].available=true;h.poll();assert((h.out==std::vector<uint64_t>{0,40}));}
 for(unsigned delay: {0u,1u,1000u}) {
  std::stop_source stop; unsigned polls=0,pauses=0,published=0;
  assert(T2720::Await(stop.get_token(),[&]{return polls++>=delay;},[&]{++published;},[&]{++pauses;}));
  assert(published==1&&pauses==delay);
 }
 {std::stop_source stop;unsigned published=0;assert(!T2720::Await(stop.get_token(),[]{return false;},[&]{++published;},[&]{stop.request_stop();}));assert(!published);}
 T2720::Clock c;assert(c.Convert(1000,64,1)==0);assert(c.Convert(2000,64,1)==800);
 puts("PASS FIFO start/load/end/label; alternating availability; delayed callbacks; slot generations; exhaustion; cancellation; 20 epochs; 8-bit wrap; 800MHz");
}
