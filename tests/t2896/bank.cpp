// SPDX-License-Identifier: GPL-3.0-or-later
// Calls the unchanged T2873 generated dispatcher; no guest instruction bodies here.
#include "emitted_step.h"
#include <assert.h>
using namespace lift_cpp;
extern void tree_step(GuestContext *);
[[noreturn]] void fail(uint64_t pc){Executor::reject("generated dispatcher unresolved PC",pc);}
static unsigned char arena[0x2800000];
static unsigned seq,enters,returns,callbacks,steps;
static bool missing;
static const uint64_t FS=0x441b331b221b111b;
static void record(const char *event,const Executor &e,uint64_t pc,uint64_t value=0,uint64_t next=0){
 printf("TRACE {\"seq\":%u,\"event\":\"%s\",\"pc\":\"%016llx\",\"next\":\"%016llx\",\"rsp\":\"%016llx\",\"fs\":\"%016llx\",\"value\":\"%016llx\",\"callback_depth\":%u,\"hle_depth\":%u}\n",seq++,event,(unsigned long long)pc,(unsigned long long)next,(unsigned long long)e.context.rsp,(unsigned long long)e.context.fs_base,(unsigned long long)value,e.callback_depth,e.hle_depth);
}
static bool step(Executor &e,GuestContext &c){
 uint64_t pc=c.rip;
 bool ok=dispatch_emitted(e,c,tree_step);
 ++steps;record("guest-step",e,pc,c.rax,c.rip);return ok;
}
static bool resolve(uint64_t pc,Route &r){
 if(pc==0x400000)r={"outer",pc,1};
 else if(pc==0x300000)r={"inner",pc,2};
 else if(pc==0x500000)r={"leaf",pc,3};
 else return false;
 return true;
}
static uint64_t provider(Executor &e,const Route &r,const uint64_t *a,LiftHleResult &out){
 ++enters;assert(e.hle_depth==r.operation);assert(a[18]==FS);
 record("hle-enter",e,r.site);
 uint64_t value=0x6543;
 if(r.operation<3){
  GuestContext caller=e.context;
  uint64_t arguments[38];memcpy(arguments,a,sizeof arguments);
  const uint64_t expected=r.operation==1?1:0x6543;
  // The second callback uses another object/vtable, so its HLE call reaches leaf.
  const uint64_t object=r.operation==1?0x10000:0x20000;
  const uint64_t target=missing?0xdeadbeef:0x1753e10;
  auto result=e.invoke(target,a[18],(a[7]-1024)&~15ull,object,0,0);
  ++callbacks;
  assert(result.integer==expected);
  assert(!memcmp(&caller,&e.context,sizeof caller));
  assert(!memcmp(arguments,a,sizeof arguments));
  assert(e.hle_depth==r.operation && e.callback_depth==r.operation-1);
  record("callback-return-to-hle",e,r.site,result.integer,e.context.rip);
  value=r.operation==1?0x123456789abcdef0:1;
 }
 // Distinct per activation: leaf, inner, outer return FP channels.
 out.fp_set=1;out.fp_bits=r.operation==1?0x400a000000000000:r.operation==2?0x4023000000000000:0x4008000000000000;
 record("hle-return",e,r.site,value);++returns;return value;
}
static void put(uint64_t p,uint64_t v){memcpy(arena+p,&v,8);}
int main(int argc,char **){
 missing=argc>1;
 // Parent checks busy=0 then invokes vtable[0x10]. Its HLE result is nonzero,
 // so the emitted TEST/JNE reaches the generated POP/RET epilogue directly.
 put(0x10000,0x13000);put(0x10018,0x11000);put(0x13010,0x300000);
 put(0x20000,0x23000);put(0x20018,0x21000);put(0x23010,0x500000);
 GuestContext c{};c.mem_base=arena;c.mem_size=sizeof arena;
 c.rsp=0x80000;c.rip=0x400000;c.fs_base=FS;c.rbx=0xabcdef;c.rbp=0x987654;c.pf=c.af=c.df=1;
 Executor e{c,step,resolve,provider,nullptr};e.quota=4096;
 e.push(0x1234cafe);e.run_until(0x1234cafe,0x80000);
 assert(c.rax==0x123456789abcdef0 && c.xmm[0].u64[0]==0x400a000000000000 && c.xmm[0].u64[1]==0);
 assert(c.rbx==0xabcdef && c.rbp==0x987654 && c.fs_base==FS && c.pf && c.af && c.df);
 assert(enters==3 && returns==3 && callbacks==2 && !e.hle_depth && !e.callback_depth);
 assert(e.quota==4096 && e.skipped_hle==steps);
 record("root-return",e,c.rip,c.rax);
 printf("PASS generated_dispatch callbacks=%u HLE_frames=%u guest_steps=%u skipped_hle=%u\n",callbacks,enters,steps,e.skipped_hle);
}
