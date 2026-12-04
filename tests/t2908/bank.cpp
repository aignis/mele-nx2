#include "emitted_step.h"
#include "import_ingress.h"
#include <assert.h>
using namespace lift_cpp;
extern void tree_step(GuestContext*);
[[noreturn]] void fail(uint64_t pc){Executor::reject("generated PC",pc);}
extern "C" {extern uint8_t *guest;extern unsigned thread_hits;void set_slot(int);void run_reference(uint8_t*,uint64_t*);}
static bool step(Executor&e,GuestContext&c){return dispatch_emitted(e,c,tree_step);}
static void observe(const Route&r,const LiftHleCall&call,bool enter){capture_import(stdout,r,call,guest,0x100000,enter);}
int main(int argc,char**){
 guest=(uint8_t*)calloc(0x100000,1);assert(guest);
 int slots[2]={-1,21};for(int slot: slots){
 set_slot(slot);thread_hits=0;uint64_t pointer=0x20000,dest=0x30000;memcpy(guest+0x90000-16,&pointer,8);memcpy(guest+pointer,&dest,8);memset(guest+dest,0xa5,24);
 uint64_t expected=0x100+slot,rax,rsp,resume;
 if(argc>1){uint64_t out[2];run_reference(guest,out);rax=out[0];rsp=out[1];}
 else {GuestContext c{};c.mem_base=guest;c.mem_size=0x100000;c.rip=0x2042bf;c.rsp=0x80000;c.rbp=0x90000;
 Executor e{c,step,resolve_import,dispatch_import,observe};e.run_until(0x2042d2,0x80000);assert(c.rip==0x2042d2&&c.rsi==dest);rax=c.rax;rsp=c.rsp;}
 uint64_t value,left,right;memcpy(&value,guest+dest+8,8);memcpy(&left,guest+dest,8);memcpy(&right,guest+dest+16,8);memcpy(&resume,guest+0x7fff8,8);
 assert(rax==expected&&value==expected&&rsp==0x80000&&resume==0x2042c4&&thread_hits==1&&left==0xa5a5a5a5a5a5a5a5ULL&&right==left);
 printf("RESULT slot=%d rax=%llx rsp=%llx resume=%llx store=%llx hits=%u\n",slot,(unsigned long long)rax,(unsigned long long)rsp,(unsigned long long)resume,(unsigned long long)value,thread_hits);
 }
}

