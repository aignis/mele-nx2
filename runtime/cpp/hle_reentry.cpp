// SPDX-License-Identifier: GPL-3.0-or-later
#include "hle_reentry.h"
#include <fenv.h>
namespace lift_cpp {
[[noreturn]] void Executor::reject(const char *why,uint64_t pc){
 fprintf(stderr,"CPP_REENTRY_REJECT %s pc=%llx\n",why,(unsigned long long)pc);abort();
}
uint64_t Executor::load(uint64_t p) const {
 if(p>context.mem_size || context.mem_size-p<8)reject("stack read",p);
 uint64_t v;memcpy(&v,context.mem_base+p,8);return v;
}
void Executor::push(uint64_t v){
 if(context.rsp<8 || context.rsp>context.mem_size)reject("stack push",context.rsp);
 context.rsp-=8;memcpy(context.mem_base+context.rsp,&v,8);
}
void Executor::ret(){uint64_t pc=load(context.rsp);context.rsp+=8;context.rip=pc;}
void Executor::tick(){
 if(hle_depth){++skipped_hle;return;}
 if(!quota)reject("quota exhausted",context.rip);
 --quota;
}
// Only architectural fields are restored. Platform memory/thread/mutex members
// are never overwritten by a stale snapshot; GuestContext is not LiftGuestContext.
static void restore_cpu(GuestContext &c,const GuestContext &s){
#define COPY(n) c.n=s.n
 COPY(rax);COPY(rcx);COPY(rdx);COPY(rbx);COPY(rsp);COPY(rbp);COPY(rsi);COPY(rdi);
 COPY(r8);COPY(r9);COPY(r10);COPY(r11);COPY(r12);COPY(r13);COPY(r14);COPY(r15);
 COPY(rip);COPY(fs_base);COPY(gs_base);COPY(cf);COPY(zf);COPY(sf);COPY(of);COPY(pf);COPY(af);COPY(df);
 COPY(fpu_top);COPY(fpu_cw);COPY(fpu_sw);COPY(mxcsr);
#undef COPY
 memcpy(c.xmm,s.xmm,sizeof c.xmm);memcpy(c.ymmh,s.ymmh,sizeof c.ymmh);
 memcpy(c.fpu_stack,s.fpu_stack,sizeof c.fpu_stack);memcpy(c.mmx,s.mmx,sizeof c.mmx);
}
void Executor::run_until(uint64_t sentinel,uint64_t expected_rsp){
 for(uint64_t budget=1000000;context.rip!=sentinel;){
  if(!budget--)reject("instruction budget",context.rip);
  ++instructions;Route route{};
  if(resolve(context.rip,route))enter_hle(route);
  else if(!step(*this,context))reject("unresolved target/instruction",context.rip);
 }
 if(context.rsp!=expected_rsp)reject("unbalanced return",context.rsp);
}
void Executor::enter_hle(const Route &route){
 if(!provider || !route.name)reject("missing HLE provider",context.rip);
 const GuestContext saved=context;
 fenv_t host; if(fegetenv(&host))reject("save FP environment",context.rip);
 LiftHleCall call{};
 auto *a=call.args;
 a[0]=context.rax;a[1]=context.rbx;a[2]=context.rcx;a[3]=context.rdx;
 a[4]=context.rsi;a[5]=context.rdi;a[6]=context.rbp;a[7]=context.rsp;
 // Slot8 is the former host LR: use the actual guest return PC for the typed path.
 a[8]=load(context.rsp);
 a[10]=context.r8;a[11]=context.r9;a[12]=context.r10;a[13]=context.r11;
 a[14]=context.r12;a[15]=context.r13;a[16]=context.r14;a[17]=context.r15;
 a[18]=context.fs_base;a[19]=(uint64_t)context.mem_base;
 memcpy(a+22,context.xmm,8*sizeof context.xmm[0]);
 ++hle_depth;
 if(observe)observe(route,call,true);
 call.result.value=provider(*this,route,call.args,call.result);
 if(observe)observe(route,call,false);
 --hle_depth;
 restore_cpu(context,saved);
 if(fesetenv(&host))reject("restore FP environment",context.rip);
 context.rax=call.result.value;
 if(call.result.fp_set){context.xmm[0].u64[0]=call.result.fp_bits;context.xmm[0].u64[1]=0;}
 ret(); // Exactly one word belongs to this HLE CALL.
}
Result Executor::invoke(uint64_t target,uint64_t fs,uint64_t top,uint64_t di,uint64_t si,uint64_t dx){
 if(callback_depth>=64)reject("callback depth",target);
 const GuestContext saved=context;
 fenv_t host;if(fegetenv(&host))reject("save callback FP environment",target);
 ++callback_depth;
 // Distinct per activation; never a valid guest code address.
 const uint64_t sentinel=UINT64_MAX-callback_depth;
 context.rip=target;context.fs_base=fs;context.rsp=top;
 context.rdi=di;context.rsi=si;context.rdx=dx;
 push(sentinel);
 run_until(sentinel,top);
 Result result{context.rax,context.xmm[0].u64[0],context.xmm[0].u64[1]};
 restore_cpu(context,saved);--callback_depth;
 if(fesetenv(&host))reject("restore callback FP environment",target);
 return result;
}
}
