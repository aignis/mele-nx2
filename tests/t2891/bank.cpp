// SPDX-License-Identifier: GPL-3.0-or-later
// Directed guest bodies mirror the T2880 probe; these are not emitted game code.
#include "hle_reentry.h"
#include <assert.h>
#include <fenv.h>
using namespace lift_cpp;
extern "C" { extern unsigned char guest[1<<20]; }
unsigned char guest[1<<20];
static unsigned mode,seq,depth,crossings,observations;
static const uint64_t *live[4];
static uint64_t fpcr(){uint64_t x;asm volatile("mrs %0,fpcr":"=r"(x));return x;}
static uint64_t fpsr(){uint64_t x;asm volatile("mrs %0,fpsr":"=r"(x));return x;}
static void fp_env(uint64_t a,uint64_t b){asm volatile("msr fpcr,%0\n msr fpsr,%1"::"r"(a),"r"(b));}
static void trace(const char *event,const char *name,const uint64_t *a,uint64_t v=0,uint64_t set=0,uint64_t bits=0){
 printf("TRACE {\"seq\":%u,\"mode\":%u,\"event\":\"%s\",\"name\":\"%s\",\"depth\":%u,\"rsp\":\"%016llx\",\"fs\":\"%016llx\",\"rdi\":\"%016llx\",\"value\":\"%016llx\",\"fp_set\":%llu,\"fp_bits\":\"%016llx\"}\n",seq++,mode,event,name,depth,(unsigned long long)a[7],(unsigned long long)a[18],(unsigned long long)a[5],(unsigned long long)v,(unsigned long long)set,(unsigned long long)bits);
}
static bool resolve(uint64_t pc,Route &r){
 if(pc==0x1000)r={"outer",pc,1};
 else if(pc==0x10001000)r={"inner",pc,2};
 else if(pc==0x20001000)r={"leaf",pc,me1_math_resolve("sqrt")};
 else return false;
 return true;
}
static bool step(Executor &e,GuestContext &c){
 switch(c.rip){
 case 0x2000:case 0x3000:{
  e.tick();fp_env(0xc00000,0);c.xmm[0].u64[0]=0x4022000000000000;
  bool inner=c.rip==0x2000;
  e.push(c.rip+1);c.rip=inner?0x10001000:0x20001000;return true;
 }
 case 0x2001:case 0x3001:
  c.pf=c.af=c.df=0;e.ret();return true;
 default:return false;
 }
}
static void observer(const Route&r,const LiftHleCall&call,bool enter){
 assert(r.site && r.operation);assert(call.args[18]==0x441b331b221b111b);
 if(enter)assert(call.result.value==0 && call.result.fp_set==0);
 ++observations;
}
static uint64_t provider(Executor &e,const Route &r,const uint64_t *a,LiftHleResult &out){
 unsigned index=depth++;++crossings;assert(depth==e.hle_depth);
 for(unsigned i=0;i<index;i++)assert(live[i]!=a);
 live[index]=a;uint64_t original[38];memcpy(original,a,sizeof original);
 trace("enter",r.name,a);
 uint64_t value=0;
 if(r.operation==1 || r.operation==2){
  bool outer=r.operation==1;
  out.fp_set=outer?mode:1;out.fp_bits=outer?0x400a000000000000:0x4023000000000000;
  const LiftHleResult before=out;
  fp_env(0x800000,0x81);e.quota=1;
  GuestContext caller=e.context;
  auto result=e.invoke(outer?0x2000:0x3000,a[18],(a[7]-1024)&~15ull,outer?0x2222:0x3333,0,0);
  assert(result.integer==(outer?0x6543u:0));
  assert(result.fp_bits==(outer?0x4023000000000000:0x4008000000000000));
  assert(result.fp_high==0);
  assert(!memcmp(&caller,&e.context,sizeof caller));
  assert(!memcmp(original,a,sizeof original));assert(!memcmp(&before,&out,sizeof out));
  assert(fpcr()==0x800000 && fpsr()==0x81);
  trace("callback-return",r.name,a,result.integer);
  value=outer?0x123456789abcdef0:0x6543;
 }else{
  assert(!strcmp(r.name,"leaf"));
  assert(me1_math_dispatch_op(r.operation,a,&value,sizeof guest,&out));
  assert(out.fp_set==1 && out.fp_bits==0x4008000000000000);
 }
 // Verify that semantic state, including all vector/x87/MMX/control fields,
 // survives arbitrary changes made by nested HLE and guest callbacks.
 e.context.rax=e.context.rbx=e.context.fs_base=0xbad;
 memset(e.context.xmm,0xa5,sizeof e.context.xmm);
 memset(e.context.ymmh,0xa5,sizeof e.context.ymmh);
 memset(e.context.fpu_stack,0xa5,sizeof e.context.fpu_stack);
 memset(e.context.mmx,0xa5,sizeof e.context.mmx);
 e.context.fpu_top=7;e.context.fpu_cw=0;e.context.fpu_sw=0;e.context.mxcsr=0;
 e.context.cf=e.context.pf=e.context.af=e.context.df=0;
 fp_env(0,0);
 trace("return",r.name,a,value,out.fp_set,out.fp_bits);
 --depth;return value;
}
int main(int argc,char **argv){
 GuestContext c{};c.mem_base=guest;c.mem_size=sizeof guest;
 Executor e{c,step,resolve,provider,observer};
 if(argc>1){
  c.rsp=0x80000;
  if(!strcmp(argv[1],"missing"))e.invoke(0xdeadbeef,0,c.rsp,0,0,0);
  if(!strcmp(argv[1],"stack"))e.invoke(0x2000,0,4,0,0,0);
  if(!strcmp(argv[1],"quota")){e.quota=0;e.invoke(0x2000,0,c.rsp,0,0,0);}
  return 3;
 }
 for(mode=0;mode<2;mode++){
  memset(&c,0,sizeof c);c.mem_base=guest;c.mem_size=sizeof guest;
  c.rsp=0x80000;c.fs_base=0x441b331b221b111b;c.rdi=0x4418331822181118;
  c.rbx=0x987654321;c.cf=c.pf=c.af=c.df=1;
  for(unsigned i=0;i<16;i++)for(unsigned j=0;j<16;j++)c.xmm[i].u8[j]=1+i*17+j*7;
  c.fpu_top=3;c.fpu_cw=0x37f;c.fpu_sw=0x222;c.mxcsr=0x1f80;
  for(unsigned i=0;i<8;i++){c.fpu_stack[i]=i+0.5;c.mmx[i]=0x7777777700000000+i;}
  GuestContext original=c;fp_env(0x400000,0x9f);e.quota=4096;
  c.rip=0x1000;e.push(0x1234cafe);e.run_until(0x1234cafe,0x80000);
  original.rax=0x123456789abcdef0;original.rip=0x1234cafe;
  if(mode){original.xmm[0].u64[0]=0x400a000000000000;original.xmm[0].u64[1]=0;}
  assert(!memcmp(&original,&c,sizeof c));
  assert(fpcr()==0x400000 && fpsr()==0x9f);assert(!depth && !e.hle_depth && !e.callback_depth);
 }
 assert(seq==16 && crossings==6 && observations==12 && e.skipped_hle==4);
 puts("PASS nested HLE C++ crossings=6 depth=3 events=16 state FP quota hooks");
}

