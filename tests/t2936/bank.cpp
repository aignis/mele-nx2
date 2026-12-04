#include "atexit_registry.h"
#include "emitted_step.h"
#include <assert.h>
using namespace lift_cpp;
extern void tree_step(GuestContext*);
[[noreturn]] void fail(uint64_t pc){Executor::reject("generated dispatcher unresolved PC",pc);}
static unsigned char arena[0x2800000];
static constexpr uint64_t A=0x771910,B=0x1753e10;
static uint64_t seen[256];static unsigned calls,phase,steps,allocs,frees;static bool fail_alloc;
static void* reserve(size_t n){++allocs;return fail_alloc?nullptr:malloc(n);}
static void release(void*p){++frees;free(p);}
static bool step(Executor&e,GuestContext&c){
 if(c.rip==A||c.rip==B){assert(phase==2&&calls<256);seen[calls++]=c.rip;printf("CALLBACK pc=%llx ordinal=%u\n",(unsigned long long)c.rip,calls);}
 ++steps;return dispatch_emitted(e,c,tree_step);
}
static AtexitRegistry* registry;
static bool resolve(uint64_t pc,Route&r){
 if(pc==0x300000){r={"callback-leaf-fixture",pc,1};return true;}
 return resolve_atexit(pc,r);
}
static uint64_t provider(Executor&e,const Route&r,const uint64_t*a,LiftHleResult&){
 if(r.site==0x300000)return 1;
 return dispatch_atexit(*registry,r,a);
}
static int32_t add(Executor&e,uint64_t pc){
 e.context.rip=0x1cf6390;e.context.rdi=pc;e.context.rsp=0x90000;
 e.push(0x1234cafe);e.run_until(0x1234cafe,0x90000);
 assert(e.context.rip==0x1234cafe&&e.context.rsp==0x90000&&calls==0);
 int32_t rc=(int32_t)e.context.rax;printf("REGISTER pc=%llx rc=%d\n",(unsigned long long)pc,rc);return rc;
}
int main(int argc,char**argv){
 assert(argc==2);setbuf(stdout,nullptr);
 auto put=[](uint64_t p,uint64_t v){memcpy(arena+p,&v,8);};
 put(0x10000,0x13000);put(0x10018,0x11000);put(0x13010,0x300000);
 GuestContext c{};c.mem_base=arena;c.mem_size=sizeof arena;c.rsp=0x90000;c.fs_base=0x441b331b221b111b;
 Executor e{c,step,resolve,provider,nullptr};e.quota=4096;
 unsigned expected=!strcmp(argv[1],"two")?2:65;
 bool failure=!strcmp(argv[1],"failure");
 {
 AtexitRegistry list{reserve,release};registry=&list;phase=1;
 for(unsigned i=0;i<64&&i<expected;i++)assert(add(e,i%2?B:A)==0);
 assert(allocs==0); // First 64 registrations must use only the static pool.
 if(expected==65){
  unsigned before=allocs;fail_alloc=failure;
  int32_t rc=add(e,A);assert(rc==(failure?-1:0));assert(allocs==before+1);
  if(failure){assert(list.size()==64);fail_alloc=false;assert(add(e,A)==0);}
  assert(list.size()==65);printf("BOUNDARY 64_to_65 size=%zu failure_preserved=%u\n",list.size(),unsigned(failure));
 }
 assert(list.size()==expected&&calls==0);phase=2;
 c.rdi=0x10000;GuestContext saved=c;
 list.drain(e,c.fs_base,0x80000);assert(!memcmp(&c,&saved,sizeof c));
 assert(calls==expected&&list.size()==0);
 for(unsigned i=0;i<expected;i++){unsigned original=expected-1-i;assert(seen[i]==(original%2?B:A));}
 unsigned previous=calls;list.drain(e,c.fs_base,0x80000);assert(calls==previous);
 printf("PASS mode=%s zero_returns=%u calls_at_registration=0 lifo_calls=%u second_drain_calls=0 steps=%u\n",argv[1],expected,calls,steps);
 }
 assert(frees==(allocs-unsigned(failure)));return 0;
}
