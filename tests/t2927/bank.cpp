#include "machine.h"
#define _Static_assert static_assert
#define xmm_reg_t LiftXmm
#include "guest_context.h"
#undef xmm_reg_t
#include <assert.h>
#include <stdio.h>
extern void clock_step(GuestContext*);
[[noreturn]] void fail(uint64_t pc){fprintf(stderr,"fail %llx\n",(unsigned long long)pc);abort();}
extern "C" {
LiftGuestContext reference_state;
thread_local LiftGuestContext*lift_host_active_context_v2=&reference_state;
thread_local LiftGuestContext lift_host_main_context_v2;
void reference_run(LiftGuestContext*,uint8_t*);
void reference_single0(LiftGuestContext*,uint8_t*);
void reference_single1(LiftGuestContext*,uint8_t*);
void t2893_write(uint64_t,const void*,size_t){}
}
static unsigned tick;
extern "C" uint64_t cpp_guest_tsc(){assert(tick<2);return tick++?0x100000020ULL:0xfffffff0ULL;}
static LiftGuestContext snap[3];static uint8_t memsnap[3][4096];static uint8_t refmem[4096];static unsigned event;
extern "C" void reference_snapshot(unsigned){
 auto& c=reference_state;uint64_t f=c.arm_nzcv;
 c.cf=1-((f>>29)&1);c.zf=(f>>30)&1;c.sf=f>>31;c.of=(f>>28)&1;
 assert(event<3);snap[event]=c;memcpy(memsnap[event++],refmem,4096);
}
#define GPRS(X) X(rax) X(rcx) X(rdx) X(rbx) X(rsp) X(rbp) X(rsi) X(rdi) X(r8) X(r9) X(r10) X(r11) X(r12) X(r13) X(r14) X(r15) X(rip)
#define FLAGS(X) X(cf) X(zf) X(sf) X(of) X(pf) X(af) X(df)
static unsigned differences;
static void compare(GuestContext&c,unsigned point){auto&r=snap[point];
#define CHECK(n) if(c.n!=r.n){assert(point==1&&!strcmp(#n,"cf")&&c.cf==0&&r.cf==1);differences++;printf("DIFF point=%u " #n " cpp=%llx f4=%llx\n",point,(unsigned long long)c.n,(unsigned long long)r.n);}
 GPRS(CHECK) CHECK(cf) CHECK(zf) CHECK(sf) CHECK(pf) CHECK(af) CHECK(df)
 if(point!=1){CHECK(of)}
#undef CHECK
 assert(!memcmp(c.mem_base,memsnap[point],4096));
 printf("point=%u pc=%llx eax=%llx edx=%llx flags=%u%u%u%u%u%u memory=equal\n",point,(unsigned long long)c.rip,(unsigned long long)c.rax,(unsigned long long)c.rdx,c.cf,c.zf,c.sf,c.of,c.pf,c.af);
}
int main(){
 // T2926: actual instruction entry; same zero result, different last bit out.
 for(unsigned bit=0;bit<2;bit++)for(unsigned flags=0;flags<64;flags++){
  uint8_t mem[4096]={};GuestContext c{};c.mem_base=mem;c.mem_size=sizeof mem;
  c.rip=0x67862;c.rdx=uint64_t(bit)<<32;
  c.cf=flags&1;c.zf=(flags>>1)&1;c.sf=(flags>>2)&1;c.of=(flags>>3)&1;c.pf=(flags>>4)&1;c.af=(flags>>5)&1;
  GuestContext want=c;want.rip=0x67866;want.rdx=0;want.cf=bit;want.zf=1;want.sf=0;want.pf=1;
  clock_step(&c);
  // OF/AF undefined for count 32: compare only defined flags and untouched state.
  want.of=c.of;want.af=c.af;assert(!memcmp(&c,&want,sizeof c));
  for(auto v:mem)assert(v==0);
  if(!flags)printf("SHL pc=67862 rdx_in=%llx count=32 result=%llx cf=%u defined_flags=CF,SF,ZF,PF untouched_state=equal memory=equal\n",(unsigned long long)(uint64_t(bit)<<32),(unsigned long long)c.rdx,c.cf);
 }

 for(unsigned flags=0;flags<64;flags++)for(unsigned site=0;site<2;site++){
  uint8_t mem[4096]={};GuestContext c{};c.mem_base=mem;c.mem_size=4096;c.rip=site?0x6789d:0x67860;
  c.rax=c.rdx=~0ULL;c.cf=flags&1;c.zf=(flags>>1)&1;c.sf=(flags>>2)&1;c.of=(flags>>3)&1;c.pf=(flags>>4)&1;c.af=(flags>>5)&1;
  GuestContext want=c;uint64_t t=site?0x100000020ULL:0xfffffff0ULL;want.rax=uint32_t(t);want.rdx=uint32_t(t>>32);want.rip+=2;
  reference_state={};
#define COPY_SINGLE(n) reference_state.n=c.n;
 GPRS(COPY_SINGLE) FLAGS(COPY_SINGLE)
#undef COPY_SINGLE
 reference_state.arm_nzcv=(uint64_t(c.sf)<<31)|(uint64_t(c.zf)<<30)|(uint64_t(!c.cf)<<29)|(uint64_t(c.of)<<28);
 memcpy(refmem,mem,4096);event=0;
 if(site)reference_single1(&reference_state,refmem);else reference_single0(&reference_state,refmem);
 assert(event==1);
  tick=site;clock_step(&c);assert(!memcmp(&c,&want,sizeof c));compare(c,0);assert(differences==0);for(auto v:mem)assert(v==0);
 }
 for(unsigned flags=0;flags<16;flags++){
  uint8_t mem[4096]={};GuestContext c{};c.mem_base=mem;c.mem_size=4096;c.rip=0x67850;c.rsp=2048;c.rdi=64;c.rax=c.rdx=~0ULL;
  c.rbx=0x1234;c.rbp=0x5678;c.r12=12;c.r13=13;c.r14=14;c.r15=15;
  c.cf=flags&1;c.zf=(flags>>1)&1;c.sf=(flags>>2)&1;c.of=(flags>>3)&1;c.pf=1; // F4 SHL omits PF; AF undefined, held at zero.
  uint64_t dest=0x1234cafe;memcpy(mem+2048,&dest,8);mem[64]=0xa5;memcpy(refmem,mem,4096);reference_state={};
#define COPY(n) reference_state.n=c.n;
 GPRS(COPY) FLAGS(COPY)
#undef COPY
 reference_state.arm_nzcv=(uint64_t(c.sf)<<31)|(uint64_t(c.zf)<<30)|(uint64_t(!c.cf)<<29)|(uint64_t(c.of)<<28);
 event=0;reference_run(&reference_state,refmem);assert(event==3);tick=0;
 unsigned point=0,fences=0;while(c.rip!=dest){auto pc=c.rip;clock_step(&c);if(pc==0x6785d||pc==0x6789a)fences++;if(pc==0x67860||pc==0x6789d)compare(c,point++);}
 compare(c,2);assert(tick==2&&fences==2&&c.rax==48&&c.rsp==2056);
 }
 assert(differences==16);
 assert(cpp_scale_tsc(19200000,19200000)==2130000000ULL);
 assert(cpp_scale_tsc(1920000,19200000)==213000000ULL);
 assert(cpp_scale_tsc(28800000,19200000)==3195000000ULL);
 printf("full_path_field_differences=%u (corrected SHL CF)\n",differences);
 puts("PASS 128 isolated reads all flags; 16 full F4/CPP paths; MFENCE x2; delta=48");
}
