// Local deterministic scheduler using production T2004/T2538 ownership code.
#include "t2004_owned_submit.h"
#include "t2538_indirect_owner.h"
#include <cassert>
#include <iostream>
using U=uint32_t;using T=uint64_t;
struct Gpu {
 using CmdBuffer=std::pair<std::span<const U>,std::span<const U>>;
 struct Job{std::vector<CmdBuffer> pairs;T ticket;};
 std::deque<Job> jobs;T requested=0,completed=0;std::vector<U> seen;
 T SubmitOwnedGfx(std::span<const CmdBuffer> p,bool& published){jobs.push_back({{p.begin(),p.end()},++requested});published=true;return requested;}
 bool IsSubmitComplete(T t){return completed>=t;}
 void Consume(std::span<const U> w){if(w.empty())return;assert(w.size()>=2);if(((w[0]>>8)&255)==0x3f){auto ptr=reinterpret_cast<const U*>(T(w[1])|(T(w[2]&0xffff)<<32));Consume(T2538::Resolve(w.data(),{ptr,w[3]}));}else seen.push_back(w[1]);}
 void Step(){auto j=jobs.front();for(auto p:j.pairs){Consume(p.first);Consume(p.second);}completed=j.ticket;jobs.pop_front();}
 bool WaitSubmitTicket(T t){while(completed<t)Step();return true;}
};
static unsigned released=0;
struct Owner {std::shared_ptr<T2538::Commands> commands;~Owner(){++released;}};
static void release(void* p){delete static_cast<Owner*>(p);}
static int share(void* p,LiftVcSpan*,uint32_t,LiftVcSpan*,uint32_t,void** out){*out=new Owner{*static_cast<std::shared_ptr<T2538::Commands>*>(p)};return 0;}
static std::shared_ptr<T2538::Commands> snapshot(U* root){
 auto root_copy=std::make_shared<std::vector<U>>(root,root+4);auto owner=std::make_shared<T2538::Commands>();owner->root_owner=root_copy;owner->bytes=16;
 owner->Scan(*root_copy,[](T addr,size_t n){return std::span<const U>(reinterpret_cast<const U*>(addr),n);});owner->Install();assert(!owner->live);return owner;
}
int main(){
 Gpu gpu;T2004::Queue<Gpu> q;bool fault=false;
 U child[2]={0xc0001000,0};U root[4]={0xc0023f00,U(T(child)),U(T(child)>>32),2};
 // Producer advances three tickets at the same guest addresses while CP is stopped.
 for(U v:{11,22,33}){child[1]=v;auto owner=snapshot(root);auto cp=static_cast<std::vector<U>*>(owner->root_owner.get());LiftVcSpan d{0x500000,cp->data(),4};q.Enqueue(gpu,fault,&d,1,nullptr,0,share,release,&owner,[](T,size_t){return true;});}
 child[1]=99;root[0]=0;assert(released==0 && q.Size()==3 && gpu.seen.empty());
 for(unsigned i=0;i<3;i++){gpu.Step();q.Retire(gpu);assert(released==i+1);assert(gpu.seen[i]==11*(i+1));}
 assert(q.empty() && T2538::registry.edges.empty());
 std::cout<<"PASS three delayed CP tickets: reused root/indirect addresses, immutable 11/22/33, release only after each completion, registry retired\n";
 // A root-only copy cannot make an indirect guest read immutable (negative control).
 U nested[2]={0xc0001000,44};U live_root[4]={0xc0023f00,U(T(nested)),U(T(nested)>>32),2};auto shallow=std::vector<U>(live_root,live_root+4);nested[1]=55;Gpu negative;negative.Consume(shallow);assert(negative.seen[0]!=44);
 std::cout<<"PASS negative control: root-only copy observes reused indirect data\n";
 // Resource lease prototype: writes/free/reuse require last consuming ticket;
 // multiple readers share one generation. No production write interception claimed.
 struct Lease {U value=71;T last=0;bool write(U v,T done){if(done<last)return false;value=v;return true;}} resource;
 resource.last=5;assert(!resource.write(99,3));assert(resource.value==71);assert(!resource.write(99,4));assert(resource.value==71);assert(resource.write(99,5));
 std::cout<<"PASS resource lease model: tickets 4/5 retain one generation; reuse denied until last reader 5\n";
 // Possible producer/unknown dependency is classified live, not speculatively snapshotted.
 T2538::Commands live;U producer[]={0xc0002700,1};live.Audit(producer);assert(live.live);live.Scan(live_root,[](T,size_t)->std::span<const U>{assert(false);return {};});live.Install();assert(live.edges.empty());
 std::cout<<"PASS live producer/indirect: no speculative indirect copy; admission must retain synchronous fallback\n";
}
