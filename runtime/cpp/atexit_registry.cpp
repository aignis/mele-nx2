// SPDX-License-Identifier: GPL-3.0-or-later
#include "atexit_registry.h"
namespace lift_cpp {
bool AtexitRegistry::pooled(Node*n)const{
 for(const auto &slot:pool)if(n==&slot)return true;
 return false;
}
AtexitRegistry::Node *AtexitRegistry::take(){
 Node*n=head;if(!n)return nullptr;
 head=n->older;if(head)head->newer=nullptr;--pending;return n;
}
AtexitRegistry::~AtexitRegistry(){while(Node*n=take())if(!pooled(n))release(n);}
int32_t AtexitRegistry::add(uint64_t pc){
 Node*n=nullptr;
 for(auto &slot:pool)if(!slot.type){n=&slot;break;}
 if(!n){n=(Node*)reserve(sizeof(Node));if(!n)return -1;}
 // Publish only after successful allocation. Descriptor matches atexit: tag=1, fn=RDI, arg/dso=0.
 *n={head,nullptr,1,pc,0,0};if(head)head->newer=n;head=n;++pending;return 0;
}
bool AtexitRegistry::registered_callback(size_t ordinal,uint64_t &pc)const{
 if(ordinal>=pending)return false;
 const Node*n=head;for(size_t i=pending-1;i>ordinal;--i)n=n->older;
 pc=n->pc;return true;
}
void AtexitRegistry::drain(Executor&e,uint64_t fs,uint64_t top){
 if(draining)return;draining=true;
 while(Node*n=take()){
  const uint64_t pc=n->pc;
  if(pooled(n))*n={};else release(n);
  e.invoke(pc,fs,top,e.context.rdi,e.context.rsi,e.context.rdx);
 }
 draining=false;
}
bool resolve_atexit(uint64_t pc,Route&r){
 if(pc!=0x1cf6390)return false;
 r={"atexit",pc,19};return true;
}
uint64_t dispatch_atexit(AtexitRegistry&registry,const Route&r,const uint64_t *args){
 if(r.site!=0x1cf6390||r.operation!=19||!r.name||strcmp(r.name,"atexit"))Executor::reject("atexit route",r.site);
 return (uint32_t)registry.add(args[5]); // libc writes EAX (int), including 0xffffffff on allocation failure.
}
}
