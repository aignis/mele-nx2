#include "t961_progress.h"
#include <cassert>
#include <string>
#include <stdexcept>
int main(){
 using namespace T961;T791::Progress p{};char text[384];
 assert(Classify(p,"identity")==State::Searching);
 Text(text,sizeof text,p,"identity");assert(!std::strchr(text,'/') && !std::strchr(text,'%'));
 assert(Classify(p,"uncovered_no_profile")==State::Empty);
 assert(Classify(p,"uncovered_no_keys")==State::Empty);
 assert(Classify(p,"uncovered_unavailable")==State::Error);
 p.total=45;assert(Classify(p,"pipelines")==State::Preparing);
 p.done=12;p.prepared=10;p.rejected=1;p.failed=1;
 Text(text,sizeof text,p,"pipelines");assert(std::strstr(text,"12/45"));
 assert(Classify(p,"complete")==State::Partial);
 p.done=p.total;p.prepared=43;assert(Classify(p,"complete")==State::Partial);
 p.failed=0;p.rejected=0;p.prepared=45;assert(Classify(p,"complete")==State::Complete);
 p={};p.rejected=1;assert(Classify(p,"rejected_profile")==State::Error);
 p={};p.failed=1;assert(Classify(p,"failed_enumeration")==State::Error);
 p.total=8;p.done=3;p.prepared=3;assert(Classify(p,"failed_enumeration")==State::Partial);
 // Real Emit callback passes the exact local context, with no ABI/global Context lookup.
 int calls=0;
 {T791::Observe observe([](void* ctx,const T791::Progress& v,const char* phase) noexcept {
   ++*static_cast<int*>(ctx);assert(v.total==8);assert(!std::strcmp(phase,"pipelines"));
  },&calls);p.Emit("pipelines");}
 assert(calls==1 && T791::observer==nullptr && T791::observer_context==nullptr);
 p.Emit("complete");assert(calls==1);
 // Exception unwinding also disconnects the local callback.
 try{T791::Observe observe(nullptr,&calls);throw std::runtime_error("test");}catch(...){}
 assert(!T791::observer && !T791::observer_context);
}
