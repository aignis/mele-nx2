/* SPDX-License-Identifier: GPL-2.0-or-later. One isolated T2217 ring instance. */
#include "t2624_trace.h"
#if T2624_TRACE
#define T2217_TRACE 1
#include "t2624_private/t2217_trace.h"
#include <cstddef>
#ifdef __SWITCH__
#include <switch.h>
static uint64_t clock_ns(){return armTicksToNs(armGetSystemTick());}
#else
static uint64_t clock_ns(){return T2217::Now();}
#endif
static_assert(sizeof(T2624Event)==64 && offsetof(T2624Event,value)==56);
static_assert(sizeof(T2217::Event)==sizeof(T2624Event));
namespace {
std::atomic<uint64_t> spans{},submitted{},completed{},unmapped{};
std::atomic<bool> boundary{};
std::array<std::atomic<bool>,121> finished{};
thread_local LiftFlipProbeToken context{};
struct Observer {std::atomic<uint64_t> version{},first{},second{};};
Observer gpu_observer,fifo_observer;
struct Lease {bool held{T2217::ring.Enter()};~Lease(){if(held)T2217::ring.Leave();}};
struct Ticket {std::atomic<uint64_t> version{},object{},ticket{},frame{};};
std::array<Ticket,4096> tickets;
void emit(unsigned kind,uint64_t frame,uint64_t id,uint64_t object,uint64_t value){
 if(!T2217::Armed())return;
 T2217::ring.Push({0,clock_ns(),T2217::Tid(),kind,id,frame,object,value});
}
void publish(Observer& p,uint64_t a,uint64_t b){
 auto v=p.version.load(std::memory_order_relaxed);if((v&1)||!p.version.compare_exchange_strong(v,v+1,std::memory_order_acquire)){++unmapped;return;}
 p.first.store(a,std::memory_order_relaxed);p.second.store(b,std::memory_order_relaxed);p.version.store(v+2,std::memory_order_release);
}
void observe(Observer& p,unsigned kind,uint64_t frame,uint64_t span){
 auto v=p.version.load(std::memory_order_acquire);auto a=p.first.load(),b=p.second.load();
 if((v&1)||p.version.load(std::memory_order_acquire)!=v){++unmapped;emit(LIFT_FLIP_OBSERVER_UNSTABLE,frame,0,span,kind);return;}
 emit(kind,frame,a,span,b);
}
void remember(uint64_t object,uint64_t ticket,uint64_t frame){
 auto& p=tickets[ticket%tickets.size()];auto v=p.version.load(std::memory_order_relaxed);
 if((v&1)||!p.version.compare_exchange_strong(v,v+1,std::memory_order_acquire)){++unmapped;return;}
 p.object.store(object,std::memory_order_relaxed);p.ticket.store(ticket,std::memory_order_relaxed);p.frame.store(frame,std::memory_order_relaxed);p.version.store(v+2,std::memory_order_release);
}
uint64_t find(uint64_t object,uint64_t ticket){
 auto& p=tickets[ticket%tickets.size()];auto v=p.version.load(std::memory_order_acquire);
 if(!(v&1) && p.object.load()==object && p.ticket.load()==ticket){auto f=p.frame.load();if(p.version.load(std::memory_order_acquire)==v)return f;}
 ++unmapped;return 0;
}
}
extern "C" uint64_t t2624_trace_clock(){return clock_ns();}
extern "C" uint64_t t2624_trace_status(uint64_t* out,uint64_t count){
 if(!out||count<11)return 0;
 out[0]=2;out[1]=1;out[2]=sizeof(T2624Event);out[3]=T2217::Capacity;out[4]=T2217::Attempts();out[5]=T2217::Lost();out[6]=T2217::Armed();out[7]=T2217::Consumed();out[8]=T2217::Reserved();out[9]=T2217::Inflight();out[10]=T2217::Sealed();return 11;
}
extern "C" int t2624_trace_arm(){return T2217::Arm();}
extern "C" void t2624_trace_stop(){T2217::Stop();}
extern "C" uint64_t t2624_trace_frames(){return completed.load(std::memory_order_acquire);}
extern "C" int t2624_trace_complete(){return completed.load(std::memory_order_acquire)==120 && boundary.load(std::memory_order_acquire);}
extern "C" uint64_t t2624_trace_unmapped(){return unmapped.load();}
extern "C" int t2624_trace_read(uint64_t cursor,T2624Event* out){
 if(!out)return 0;T2217::Event e;if(!T2217::Read(cursor,e))return 0;
 *out={e.serial,e.ns,e.tid,e.kind,e.batch,e.frame,e.object,e.value};return 1;
}
extern "C" LiftFlipProbeToken lift_flip_probe_current(){
 if(!T2217::Armed())return {};
 return context;
}
extern "C" LiftFlipProbeToken lift_flip_probe_submission_context(){
 auto c=lift_flip_probe_current();if(!c.frame)c.frame=submitted.load(std::memory_order_acquire);return c;
}
extern "C" LiftFlipProbeToken lift_flip_probe_swap(LiftFlipProbeToken value){auto old=context;context=value;return old;}
extern "C" LiftFlipProbeToken lift_flip_probe_begin(unsigned kind,uint64_t object,uint64_t value){
 if(!T2217::Armed())return {};
 Lease lease;if(!lease.held)return {};
 auto previous=context;auto frame=lift_flip_probe_current().frame;
 if(kind==LIFT_FLIP_SUBMIT_BEGIN){frame=submitted.fetch_add(1,std::memory_order_acq_rel)+1;if(frame>121)return {};}
 if(frame>121)return {};
 LiftFlipProbeToken token{spans.fetch_add(1)+1,frame,previous.id,previous.frame};context=token;emit(kind,frame,token.id,object,value);
 if(kind==LIFT_FLIP_WAIT_BEGIN){observe(gpu_observer,LIFT_FLIP_OBSERVER_TICKETS,frame,token.id);observe(fifo_observer,LIFT_FLIP_OBSERVER_FIFO,frame,token.id);}
 return token;
}
extern "C" void lift_flip_probe_end(unsigned kind,LiftFlipProbeToken token,uint64_t object,uint64_t value){
 if(!token.id)return;
 Lease lease;if(!lease.held){context={token.previous_id,token.previous_frame,0,0};return;}
 emit(kind,token.frame,token.id,object,value);
 if(kind==LIFT_FLIP_WAIT_END){observe(gpu_observer,LIFT_FLIP_OBSERVER_TICKETS,token.frame,token.id);observe(fifo_observer,LIFT_FLIP_OBSERVER_FIFO,token.frame,token.id);}
 if(kind==LIFT_FLIP_JOB_END && token.frame && token.frame<=120 && value!=UINT64_MAX && !finished[token.frame].exchange(true,std::memory_order_acq_rel))completed.fetch_add(1,std::memory_order_release);
 context={token.previous_id,token.previous_frame,0,0};
}
extern "C" void lift_flip_probe_pair(unsigned kind,uint64_t object,uint64_t first,uint64_t second){
 if(!T2217::Armed())return;
 Lease lease;if(!lease.held)return;
 auto frame=lift_flip_probe_current().frame;
 if(kind==LIFT_FLIP_ENQUEUED)remember(object,first,frame);
 if(kind==LIFT_FLIP_ENQUEUED||kind==LIFT_FLIP_TICKETS){publish(gpu_observer,first,second);}
 if(kind==LIFT_FLIP_COMPLETED){publish(gpu_observer,second,first);}
 if(kind==LIFT_FLIP_FIFO_STATE){publish(fifo_observer,first,second);}
 if(kind==LIFT_FLIP_COMPLETED)frame=find(object,first); // explicit owner-published mapping, never CP TLS
 emit(kind,frame,first,object,second);
 if(kind==LIFT_FLIP_TICKETS && completed.load(std::memory_order_acquire)==120)boundary.store(true,std::memory_order_release);
}
#else
extern "C" uint64_t t2624_trace_clock(){return 0;}
extern "C" uint64_t t2624_trace_status(uint64_t*,uint64_t){return 0;}
extern "C" int t2624_trace_arm(){return 0;}
extern "C" void t2624_trace_stop(){}
extern "C" uint64_t t2624_trace_frames(){return 0;}
extern "C" int t2624_trace_complete(){return 0;}
extern "C" uint64_t t2624_trace_unmapped(){return 0;}
extern "C" int t2624_trace_read(uint64_t,T2624Event*){return 0;}
#endif
