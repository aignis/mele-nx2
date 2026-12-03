// SPDX-License-Identifier: GPL-3.0-or-later
// Extends T2559 A/B/root/task fixture with real T2004 ownership and nested IB/CE.
#include "t2004_owned_submit.h"
#include <cassert>
#include <cstring>
#include <cstdio>
#include <thread>
#include <chrono>
extern "C" void r0v3_test_hold(int);
extern "C" int r0v3_begin(const char*,uint64_t,uint64_t);
struct Gpu {
 using CmdBuffer=std::pair<std::span<const uint32_t>,std::span<const uint32_t>>;
 std::vector<std::vector<CmdBuffer>> batches;int tasks[16]{};bool done{};
 uint64_t SubmitOwnedGfx(std::span<const CmdBuffer> p,bool& published){
  size_t i=batches.size();batches.emplace_back(p.begin(),p.end());published=true;
  T2736::Emit(RV_BIND,this,&tasks[i],nullptr,i+1);
  for(auto& [d,c]:p){T2736::Emit(RV_BIND,this,&tasks[i],nullptr,i+1,d.data(),d.size(),0,0);if(!c.empty())T2736::Emit(RV_BIND,this,&tasks[i],nullptr,i+1,c.data(),c.size(),0,1);}return i+1;
 }
 bool IsSubmitComplete(uint64_t){return done;}bool WaitSubmitTicket(uint64_t){return done;}
 void consume(unsigned i,uint32_t* leaf,uint32_t value){
  T2736::Enter(this,&tasks[i]);
  for(auto& [d,c]:batches[i]){
   if(!c.empty()){
    const void* stream=&c;T2736::Emit(RV_STREAM,this,nullptr,stream,0,c.data(),c.size(),0,1);T2736::Packet(this,stream,c.data(),c.size(),1);
    T2736::Packet(this,stream,c.data()+2,c.size()-2,1);
    auto ca=uint64_t(c[3])|(uint64_t(c[4]&0xffff)<<32);auto* cc=reinterpret_cast<const uint32_t*>(ca);
    T2736::Emit(RV_EDGE,this,nullptr,stream,0,cc,c[5],ca,1);
    int ce_child;T2736::Emit(RV_STREAM,this,nullptr,&ce_child,0,cc,c[5],0,1);T2736::Packet(this,&ce_child,cc,c[5],1);
    // Controlled CE DumpConstRam producer: does not freeze the GPU's IB input.
    leaf[1]=value;T2736::Emit(RV_CPU_WRITE,this,nullptr,&ce_child,0,leaf+1,4,0,1,2,leaf+1,4);
   }
   const void* stream=&d;T2736::Emit(RV_STREAM,this,nullptr,stream,0,d.data(),d.size(),0,0);T2736::Packet(this,stream,d.data(),d.size(),0);
   auto address=uint64_t(d[1])|(uint64_t(d[2]&0xffff)<<32);auto* child=reinterpret_cast<const uint32_t*>(address);
   T2736::Emit(RV_EDGE,this,nullptr,stream,0,child,d[3],address,0);
   int child_stream;T2736::Emit(RV_STREAM,this,nullptr,&child_stream,0,child,d[3],0,0);T2736::Packet(this,&child_stream,child,d[3],0);
   uint64_t pattern=value;
   T2736::GpuCall(this,&child_stream,0,1,[&](auto,auto,auto actual_pattern,auto){assert(actual_pattern==value);pattern=0;},address,uint64_t(4),pattern,false);
   assert(pattern==0);
   assert(child[1]==value); // Observed current descendant, not send-time bytes.
  }
  T2736::Leave(this,&tasks[i]);T2736::Emit(RV_CP_DONE,this,nullptr,nullptr,i+1);
 }
};
int main(int argc,char** argv){assert(argc==3);assert(!lift_r0v3_enabled());
 const std::string mode=argv[2];uint64_t budget=mode=="budget"?1024:8*1024*1024;
 assert(!r0v3_begin(argv[1],42,budget));
 if(mode=="source_bound"){R0V3Event e{};e.kind=RV_SEND;lift_r0v3_event(&e,(void*)1,16*1024*1024+1);}
 else if(mode=="external"){
  uint32_t packet[]={0xc0001000,123};int source,task,stream;
  T2736::Emit(RV_EXTERNAL_ROOT,&source,&task,nullptr,0,packet,2,0,2,3,packet,sizeof packet);
  T2736::Emit(RV_BIND,&source,&task);T2736::Enter(&source,&task,3);T2736::Emit(RV_STREAM,&source,nullptr,&stream,0,packet,2,0,2);T2736::Packet(&source,&stream,packet,2,2);T2736::Leave(&source,&task);
 }
 else if(mode=="budget"){uint32_t payload[1024]{};T2736::Emit(RV_SEND,nullptr,nullptr,nullptr,0,payload,1024,0,0,0,payload,sizeof payload);}
 else if(mode=="invalid"){uint32_t bad=0x40000000;int stream;T2736::Enter((void*)1,(void*)2);T2736::Emit(RV_BIND,(void*)1,(void*)2,nullptr,7);T2736::Emit(RV_STREAM,(void*)1,nullptr,&stream,0,&bad,1,0,0);T2736::Packet((void*)1,&stream,&bad,1,0);}
 else if(mode=="overflow"){
  static unsigned char payload[16*1024*1024];r0v3_test_hold(1);
  R0V3Event e{};e.kind=RV_SEND;lift_r0v3_event(&e,payload,sizeof payload);lift_r0v3_event(&e,payload,sizeof payload);
  assert(!lift_r0v3_enabled());r0v3_test_hold(0);
 }
 else {
  Gpu g;T2004::Queue<Gpu> q;bool fault=false;
  uint32_t leaf[]={0xc0001000,0xdead};auto addr=reinterpret_cast<uintptr_t>(leaf);
  uint32_t root[]={0xc0023f00,uint32_t(addr),uint32_t(addr>>32),2};
  uint32_t ce_child[]={0xc0001000,0xdead};auto ce_addr=reinterpret_cast<uintptr_t>(ce_child);
  uint32_t ce[]={0xc0001000,0x1111,0xc0023300,uint32_t(ce_addr),uint32_t(ce_addr>>32),2};
  LiftVcSpan d{0x500,root,4},c{0x600,ce,6};auto range=[](uint64_t,uint64_t){return true;};
  q.Enqueue(g,fault,&d,1,&c,1,T2004::CaptureCopy,T2004::ReleaseCopy,nullptr,range);
  ce[1]=0x2222;q.Enqueue(g,fault,&d,1,&c,1,T2004::CaptureCopy,T2004::ReleaseCopy,nullptr,range);
  root[0]=0;leaf[1]=0xbeef;ce_child[1]=0x3333;g.consume(0,leaf,0xaaaa);ce_child[1]=0x4444;g.consume(1,leaf,0xbbbb);assert(!fault);
  g.done=true;q.Wait(g);assert(q.empty());
 }
 if(lift_r0v3_enabled()){T2736::Emit(RV_FRAME);T2736::Emit(RV_FRAME);T2736::Emit(RV_FRAME);}
 lift_r0v3_stop();assert(!lift_r0v3_enabled());
 T2736::Packet(nullptr,nullptr,reinterpret_cast<const uint32_t*>(1),SIZE_MAX,0); // OFF no dereference.
 puts("PASS fixture observation only; original roots/leaf unchanged by observer; OFF no dereference");
}
