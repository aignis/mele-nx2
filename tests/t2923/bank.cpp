#include "machine.h"
#define _Static_assert static_assert
#define xmm_reg_t LiftXmm
#include "guest_context.h"
#undef xmm_reg_t
#include <assert.h>
#include <stdio.h>
extern void insert_step(GuestContext*);
[[noreturn]] void fail(uint64_t pc){fprintf(stderr,"fail %llx\n",(unsigned long long)pc);abort();}
static unsigned writes;
extern "C" {
LiftGuestContext reference_state;
thread_local LiftGuestContext*lift_host_active_context_v2=&reference_state;
thread_local LiftGuestContext lift_host_main_context_v2;
void reference0(LiftGuestContext*,uint8_t*);void reference1(LiftGuestContext*,uint8_t*);void reference2(LiftGuestContext*,uint8_t*);
void t2893_write(uint64_t,const void*,size_t){writes++;}
void reference_snapshot(unsigned){auto&c=reference_state;uint64_t f=c.arm_nzcv;c.cf=1-((f>>29)&1);c.zf=(f>>30)&1;c.sf=f>>31;c.of=(f>>28)&1;}
}
#define GPRS(X) X(rax) X(rcx) X(rdx) X(rbx) X(rsp) X(rbp) X(rsi) X(rdi) X(r8) X(r9) X(r10) X(r11) X(r12) X(r13) X(r14) X(r15) X(rip) X(fs_base) X(gs_base)
#define FLAGS(X) X(cf) X(zf) X(sf) X(of) X(pf) X(af) X(df)
static uint64_t expected(uint64_t original,unsigned length,unsigned index){
 // Independent bit-by-bit oracle: always read original, including overlapping fields.
 uint64_t result=original;for(unsigned bit=0;bit<length;bit++){uint64_t mask=1ULL<<(index+bit);result=(result&~mask)|(((original>>bit)&1ULL)<<(index+bit));}return result;
}
int main(){
 static_assert(offsetof(LiftGuestContext,xmm)==0xa0);static_assert(offsetof(LiftGuestContext,ymmh)==0x1a0);
 const uint64_t patterns[]={0,~0ULL,0x0123456789abcdefULL,0xfedcba9876543210ULL,0xababcdcd1234a55aULL,0xff00,0x00ff,0xa55ac33cf00f9669ULL};
 const unsigned mxcsrs[]={0x1f80,0x1fbf,0x3f80,0x5f80,0x7f80,0x9fc0};
 const uint64_t pcs[]={0xe03efa,0xe50c01,0xe50d42};void(*fns[])(LiftGuestContext*,uint8_t*)={reference0,reference1,reference2};
 unsigned cases=0;
 for(unsigned site=0;site<3;site++)for(unsigned flags=0;flags<128;flags++)for(unsigned mx:mxcsrs)for(uint64_t pattern:patterns){
 uint8_t mem[4096],other[4096];for(unsigned n=0;n<4096;n++)mem[n]=other[n]=uint8_t(n*17+flags);
 GuestContext c{};c.mem_base=mem;c.mem_size=sizeof mem;c.rip=pcs[site];
 unsigned n=0;
#define INIT(name) c.name=0x1234567800000000ULL+(++n);
 GPRS(INIT)
#undef INIT
 c.rip=pcs[site];c.cf=flags&1;c.zf=(flags>>1)&1;c.sf=(flags>>2)&1;c.of=(flags>>3)&1;c.pf=(flags>>4)&1;c.af=(flags>>5)&1;c.df=(flags>>6)&1;c.mxcsr=mx;
 for(unsigned j=0;j<16;j++){c.xmm[j].u64[0]=pattern^j;c.xmm[j].u64[1]=0x1122334455667788ULL+j;c.ymmh[j].u64[0]=0xabcdef0123456789ULL+j;c.ymmh[j].u64[1]=~uint64_t(j);}
 GuestContext want=c;want.xmm[0].u64[0]=expected(pattern,8,8);want.rip+=6;
 reference_state={};
#define COPY(name) reference_state.name=c.name;
 GPRS(COPY) FLAGS(COPY)
#undef COPY
 reference_state.mxcsr=c.mxcsr;memcpy(reference_state.xmm,c.xmm,sizeof c.xmm);memcpy(reference_state.ymmh,c.ymmh,sizeof c.ymmh);
 reference_state.arm_nzcv=(uint64_t(c.sf)<<31)|(uint64_t(c.zf)<<30)|(uint64_t(!c.cf)<<29)|(uint64_t(c.of)<<28);
 fns[site](&reference_state,other);writes=0;insert_step(&c);assert(!memcmp(&c,&want,sizeof c));assert(!writes);assert(!memcmp(mem,other,sizeof mem));
#define CHECK(name) assert(reference_state.name==want.name);
 GPRS(CHECK) FLAGS(CHECK) CHECK(mxcsr)
#undef CHECK
 assert(!memcmp(reference_state.xmm,want.xmm,sizeof want.xmm));assert(!memcmp(reference_state.ymmh,want.ymmh,sizeof want.ymmh));
 if(flags==0&&mx==0x1f80)printf("pc=%llx original=%016llx expected=%016llx cpp=%016llx f4=%016llx high64=preserved YMMH=preserved flags/MXCSR/GPR/memory=equal\n",(unsigned long long)pcs[site],(unsigned long long)pattern,(unsigned long long)want.xmm[0].u64[0],(unsigned long long)c.xmm[0].u64[0],(unsigned long long)reference_state.xmm[0].u64[0]);cases++;
 }
 for(unsigned shape=0;shape<3;shape++)for(uint64_t p:patterns){uint8_t m[8]={};GuestContext c{};c.mem_base=m;c.mem_size=8;c.rip=0x1000+shape*16;c.xmm[0].u64[0]=p;c.xmm[0].u64[1]=~p;GuestContext e=c;e.rip+=6;e.xmm[0].u64[0]=expected(p,shape==0?4:shape==1?12:64,shape==0?12:shape==1?4:0);insert_step(&c);assert(!memcmp(&c,&e,sizeof c));}
 printf("PASS sites=3 cases=%u synthetic=24 flags=128 MXCSR=6 patterns=8 high64_policy=preserve_F4\n",cases);
}
