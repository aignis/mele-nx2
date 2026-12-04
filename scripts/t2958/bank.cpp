#include "emitted_step.h"
#include <assert.h>
#include <stdlib.h>
using namespace lift_cpp;
extern void tree_step(GuestContext*);
extern "C" uint64_t candidate_budget(GuestContext*,uint64_t);
[[noreturn]] void fail(uint64_t pc){Executor::reject("fixture PC",pc);}
static unsigned offered,consumed,calls;
static uint64_t counted_budget(GuestContext*c,uint64_t q){++calls;return consumed=candidate_budget(c,q);}
static void block_bridge(GuestContext*c){++calls;consumed=candidate_budget(c,offered);}
static void run_block(Executor&e,GuestContext&c){
#ifdef USE_BUDGET_INTERFACE
 dispatch_emitted(e,c,counted_budget);
#else
 dispatch_emitted(e,c,block_bridge);
#endif
}
int main(int argc,char**argv){
 setbuf(stdout,nullptr);assert(argc==4);uint64_t pc=strtoull(argv[1],0,16);unsigned q=atoi(argv[2]);bool block=atoi(argv[3]);
 constexpr size_t size=0x4000000;auto*m=(uint8_t*)calloc(1,size);auto*n=(uint8_t*)calloc(1,size);assert(m&&n);
 GuestContext a{},b{};a.mem_base=m;a.mem_size=size;a.rip=pc;a.rsp=pc==0x80?0x2fb0000:0x2faffd8;a.rdi=0x2f00000;a.rsi=0x2f00040;a.rbx=0x2f00040;
 uint64_t ret=0x300000;memcpy(m+a.rsp,&ret,8);memcpy(n,m,size);b=a;b.mem_base=n;
 Executor e{a,nullptr,nullptr,nullptr,nullptr};e.quota=q;offered=q;
 if(!q){printf("ZERO before pc=%llx quota=0 mode=%u\n",(unsigned long long)pc,block);if(block)run_block(e,a);else dispatch_emitted(e,a,tree_step);puts("UNEXPECTED_ZERO_RETURN");return 2;}
 if(block)run_block(e,a);else {dispatch_emitted(e,a,tree_step);consumed=1;}
 assert(consumed>0&&consumed<=q);
 Executor reference{b,nullptr,nullptr,nullptr,nullptr};reference.quota=q;
 for(unsigned i=0;i<consumed;i++)dispatch_emitted(reference,b,tree_step);
 auto*saved=a.mem_base;a.mem_base=b.mem_base;bool state=!memcmp(&a,&b,sizeof a);a.mem_base=saved;bool memory=!memcmp(m,n,size);
 assert(state&&memory);
 printf("CASE mode=%u pc=%llx quota=%u consumed=%u actual_quota=%u expected_quota=%u next_pc=%llx rsp=%llx rdi=%llx registers=PASS memory=PASS quota=%s\n",block,(unsigned long long)pc,q,consumed,e.quota,reference.quota,(unsigned long long)a.rip,(unsigned long long)a.rsp,(unsigned long long)a.rdi,e.quota==reference.quota?"PASS":"MISMATCH");
 free(m);free(n);return 0;
}
