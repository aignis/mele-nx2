#include "machine.h"
#include "guest_provider.h"
#include "identity.h"
#include <assert.h>
#include <stdio.h>
using namespace lift_cpp;
extern void startup_step(GuestContext*);
[[noreturn]] void fail(uint64_t pc){fprintf(stderr,"UNRESOLVED pc=%llx\n",(unsigned long long)pc);exit(2);}
static void step(GuestContext&c,bool negative){
 auto pc=c.rip;auto r=link_guest_import(c.rip,imports,1,exports,negative?0:1);
 if(r==GuestLinkResult::Unresolved)fail(pc);
 if(r==GuestLinkResult::NotImport)startup_step(&c);
}
int main(int argc,char**argv){
 setbuf(stdout,nullptr);bool negative=argc>1;
 // Provider alone: compare every context byte and every memory byte.
 for(unsigned flags=0;flags<128;flags++){
  uint8_t mem[4096],old[4096];for(unsigned i=0;i<sizeof mem;i++)mem[i]=i*37;
  GuestContext c{};c.mem_base=mem;c.mem_size=sizeof mem;c.rip=exports[0].entry;c.rsp=2048;c.rax=0x123456789abcdef0ULL;
  c.rbx=0x111;c.rcx=0x222;c.rdx=0x333;c.rdi=0x444;c.rsi=0x555;c.rbp=0x666;c.r8=8;c.r9=9;c.r10=10;c.r11=11;c.r12=12;c.r13=13;c.r14=14;c.r15=15;
  c.cf=flags&1;c.zf=(flags>>1)&1;c.sf=(flags>>2)&1;c.of=(flags>>3)&1;c.pf=(flags>>4)&1;c.af=(flags>>5)&1;c.df=(flags>>6)&1;
  c.mxcsr=0x1f80;c.fs_base=0x777;c.gs_base=0x888;
  memset(c.xmm,0xa5,sizeof c.xmm);memset(c.ymmh,0x5a,sizeof c.ymmh);memset(c.fpu_stack,0x31,sizeof c.fpu_stack);memset(c.mmx,0x42,sizeof c.mmx);
  uint64_t ret=0x99;memcpy(mem+c.rsp,&ret,8);memcpy(old,mem,sizeof mem);
  GuestContext want=c;want.rsp+=8;want.rip=ret;step(c,false);
  assert(!memcmp(&c,&want,sizeof c)&&!memcmp(mem,old,sizeof mem));
 }
 puts("RET_PASS cases=128 rax=123456789abcdef0 rsp_delta=8 pc=99 all_context=equal memory=unchanged");
 // Negative identity cases cannot bind merely by NID or by the import site.
 uint64_t entry=0;GuestSymbol wrong=imports[0].identity;wrong.module="other";assert(!resolve_guest_export(wrong,exports,1,entry));wrong=imports[0].identity;wrong.library="other";assert(!resolve_guest_export(wrong,exports,1,entry));wrong=imports[0].identity;wrong.version++;assert(!resolve_guest_export(wrong,exports,1,entry));wrong=imports[0].identity;wrong.nid="missing";assert(!resolve_guest_export(wrong,exports,1,entry));GuestExport duplicate[]={exports[0],exports[0]};assert(!resolve_guest_export(imports[0].identity,duplicate,2,entry));
 puts("IDENTITY_PASS missing_nid wrong_module wrong_library wrong_version duplicate_export");
 const size_t size=0x3000000;auto mem=(uint8_t*)calloc(1,size);assert(mem);GuestContext c{};c.mem_base=mem;c.mem_size=size;c.rip=0x80;c.rsp=0x2fb0000;c.rdi=0x2f00000;c.rsi=0x2f00040;c.rax=0x123456789abcdef0ULL;
 uint32_t count=1;memcpy(mem+c.rdi,&count,4);unsigned n=0;bool provider=false,resumed=false;
 while(c.rip!=0x1cf6390){assert(n++<32);uint64_t pc=c.rip;printf("STEP pc=%llx rsp=%llx rax=%llx\n",(unsigned long long)pc,(unsigned long long)c.rsp,(unsigned long long)c.rax);if(pc==exports[0].entry)provider=true;if(pc==0x99)resumed=true;step(c,negative);}
 uint64_t ret;memcpy(&ret,mem+c.rsp,8);assert(n==14&&provider&&resumed&&ret==0xa1&&c.rsp==0x2faffd0&&c.rax==0x123456789abcdef0ULL&&c.rdi==0x2f00040&&c.r14==1&&c.r15==0x2f00008);
 printf("CONTINUOUS_PASS entry=80 provider=%llx resume=99 stop=1cf6390 stacked=a1 transitions=%u guest_instructions=13 rax=preserved\n",(unsigned long long)exports[0].entry,n);
 free(mem);
}
