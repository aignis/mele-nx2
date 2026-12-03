// SPDX-License-Identifier: MIT
// Index immutable bytes by identity, never by last value at a reused VA.
#ifndef ME1_FRAME_V2_READER_H
#define ME1_FRAME_V2_READER_H
#include "../../runtime/switch/source/lift_frame_v2.h"
struct FrameV2Index {
 struct Blob {uint64_t id,va,size,version,seq;size_t offset;};
 struct Event {uint32_t type,queue,ordinal;uint64_t seq,thread,submit,thread_prev;std::vector<uint64_t> deps;std::vector<uint8_t> payload;};
 std::map<uint64_t,Blob> blobs;
 std::vector<Event> events;
 uint64_t coverage=0;bool complete=false;
 std::array<uint8_t,32> f4{},backend{};
 template<class Read> void load(Read rd,size_t size,bool diagnostic) {
  auto fail=[](const char *why){throw std::runtime_error(why);};
  auto head=rd(0,128);
  if(fv2_get(head.data()+12,4)!=128||fv2_get(head.data()+16,4)!=64||fv2_get(head.data()+20,4))fail("invalid v2 header sizes/flags");
  coverage=fv2_get(head.data()+24,8);if(coverage&~uint64_t(FV2_ALL))fail("unknown v2 coverage");
  std::copy_n(head.data()+32,32,f4.begin());std::copy_n(head.data()+64,32,backend.begin());
  if(std::any_of(head.begin()+96,head.end(),[](uint8_t b){return b!=0;}))fail("nonzero v2 reserved header");
  if(std::all_of(f4.begin(),f4.end(),[](uint8_t b){return b==0;})||std::all_of(backend.begin(),backend.end(),[](uint8_t b){return b==0;}))fail("missing F4/backend identity");
  Fv2Hash hash;fv2_hash_init(&hash);fv2_hash_add(&hash,head.data(),head.size());
  uint64_t seq=0,nsub=0;size_t off=128;bool ended=false;
  std::map<uint64_t,uint64_t> threads,versions;std::map<uint64_t,uint64_t> submissions;
  auto hash_bytes=[&](size_t pos,size_t n){while(n){size_t k=std::min(n,size_t(65536));auto b=rd(pos,k);fv2_hash_add(&hash,b.data(),b.size());pos+=k;n-=k;}};
  while(off<size){
   if(ended)fail("bytes after v2 END");auto h=rd(off,64);Event e{};
   e.type=fv2_get(h.data(),4);size_t total=fv2_get(h.data()+4,4);e.seq=fv2_get(h.data()+8,8);e.thread=fv2_get(h.data()+16,8);e.submit=fv2_get(h.data()+24,8);e.queue=fv2_get(h.data()+32,4);e.ordinal=fv2_get(h.data()+36,4);
   uint64_t nd=fv2_get(h.data()+40,4),n=fv2_get(h.data()+48,8);
   if(e.seq!=seq+1||!e.thread||nd>1024||fv2_get(h.data()+44,4)||fv2_get(h.data()+56,8)||total<64||total>size-off||n!=total-64-8*nd||total<64+8*nd)fail("invalid v2 event framing/order");
   auto deps=rd(off+64,8*nd);for(size_t i=0;i<nd;++i){uint64_t d=fv2_get(deps.data()+8*i,8);if(!d||d>=e.seq||std::find(e.deps.begin(),e.deps.end(),d)!=e.deps.end())fail("invalid v2 dependency");e.deps.push_back(d);}
   // Every thread transition must explicitly name a predecessor from another thread.
   if(seq&&threads.find(e.thread)==threads.end()&&e.deps.empty())fail("unordered v2 thread transition");
   if(threads.count(e.thread)&&threads[e.thread]>=e.seq)fail("v2 thread order");
   e.thread_prev=threads.count(e.thread)?threads[e.thread]:0;
   auto ordered=[&](uint64_t prior) {
    std::vector<uint64_t> pending=e.deps;if(e.thread_prev)pending.push_back(e.thread_prev);
    std::set<uint64_t> seen;
    while(!pending.empty()){uint64_t d=pending.back();pending.pop_back();if(d==prior)return true;if(!d||!seen.insert(d).second)continue;const auto &v=events.at(d-1);pending.insert(pending.end(),v.deps.begin(),v.deps.end());if(v.thread_prev)pending.push_back(v.thread_prev);}
    return false;
   };
   size_t payload=off+64+8*nd;
   if(e.type==FV2_BLOB){
    if(n<64)fail("short v2 BLOB");auto b=rd(payload,64);Blob blob{fv2_get(b.data(),8),fv2_get(b.data()+8,8),fv2_get(b.data()+16,8),fv2_get(b.data()+24,8),e.seq,payload+64};
    if(!blob.id||!blob.size||blob.size!=n-64||blob.va>UINT64_MAX-blob.size||blobs.count(blob.id)||blob.version<=versions[blob.va])fail("invalid/reused v2 BLOB identity");
    Fv2Hash bh;fv2_hash_init(&bh);size_t pos=blob.offset;uint64_t remain=blob.size;while(remain){size_t k=std::min(remain,uint64_t(65536));auto bytes=rd(pos,k);fv2_hash_add(&bh,bytes.data(),k);pos+=k;remain-=k;}unsigned char digest[32];fv2_hash_end(bh,digest);if(memcmp(digest,b.data()+32,32))fail("v2 BLOB digest mismatch");
    versions[blob.va]=blob.version;blobs.emplace(blob.id,blob);
   }else{
    if(n>16*1024*1024)fail("v2 metadata limit");e.payload=rd(payload,n);auto &p=e.payload;
    auto u=[&](size_t at){if(at>p.size()||p.size()-at<8)fail("short v2 payload");return fv2_get(p.data()+at,8);};
    auto ref=[&](uint64_t id){if(!id||!blobs.count(id))fail("unknown/forward v2 BLOB reference");if(!ordered(blobs.at(id).seq))fail("unordered v2 BLOB read");};
    switch(e.type){
    case FV2_SUBMIT:{if(n<8||!e.submit||submissions.count(e.submit)||u(0)==0||u(0)>256||n!=8+16*u(0))fail("invalid v2 SUBMIT pairs");for(size_t i=0;i<u(0);++i){ref(u(8+16*i));if(u(16+16*i))ref(u(16+16*i));const auto &d=blobs.at(u(8+16*i));if(!d.va||(d.size&3))fail("invalid DCB");if(u(16+16*i)){const auto &c=blobs.at(u(16+16*i));if(!c.va||(c.size&3))fail("invalid CCB");}}submissions[e.submit]=e.seq;++nsub;break;}
    case FV2_READ_VERSION:if(n<24||!e.submit||!submissions.count(e.submit)||!ordered(submissions.at(e.submit))||!u(0)||!u(16)||u(16)>1024||n!=24+8*u(16))fail("invalid v2 READ_VERSION");for(size_t i=0;i<u(16);++i)ref(u(24+8*i));break;
    // INVALIDATE {VA,size,phase(received=0/applied=1),received_seq}; applied explicitly depends on received.
    case FV2_INVALIDATE:{if(n!=32||!u(8)||u(0)>UINT64_MAX-u(8)||u(16)>1)fail("invalid v2 INVALIDATE");if(u(16)){uint64_t d=u(24);if(!d||d>events.size()||std::find(e.deps.begin(),e.deps.end(),d)==e.deps.end())fail("unordered applied invalidation");const auto &r=events[d-1];if(r.type!=FV2_INVALIDATE||r.payload.size()!=32||fv2_get(r.payload.data()+16,8)||memcmp(r.payload.data(),p.data(),16))fail("invalid invalidation receipt");}else if(u(24))fail("invalid receipt sequence");break;}
    case FV2_REGISTER:if(n!=32||!u(8)||u(0)>UINT64_MAX-u(8)||!u(24))fail("invalid v2 REGISTER");break;
    case FV2_FLIP:if(n!=24)fail("invalid v2 FLIP");break;
    case FV2_CP_DONE:if(n!=24||!e.submit||!submissions.count(e.submit)||!ordered(submissions.at(e.submit))||!u(0)||u(16)>1)fail("invalid v2 CP_DONE/timeline");break;
    case FV2_END:{unsigned char digest[32];fv2_hash_end(hash,digest);if(n!=80||u(0)!=seq||u(8)!=blobs.size()||u(16)!=nsub||u(24)!=coverage||u(32)>1||u(40)||memcmp(digest,p.data()+48,32))fail("invalid v2 END/count/digest");for(const auto &t:threads)if(!ordered(t.second))fail("unordered v2 END");complete=u(32)==1;if(complete&&coverage!=FV2_ALL)fail("v2 completeness without coverage");ended=true;break;}
    default:fail("unknown v2 event type");
    }
   }
   if(e.type!=FV2_END)hash_bytes(off,total);
   threads[e.thread]=e.seq;seq=e.seq;events.push_back(std::move(e));off+=total;
  }
  if(!ended)fail("missing v2 END");
  if(!diagnostic&&(!complete||coverage!=FV2_ALL))fail("incomplete v2 coverage/routes/checkpoint");
 }
};
#endif
