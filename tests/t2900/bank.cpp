#include "emitted_step.h"
#include "import_ingress.h"
#include <assert.h>
using namespace lift_cpp;
extern void tree_step(GuestContext*);
[[noreturn]] void fail(uint64_t pc){Executor::reject("generated PC",pc);}
extern "C" {extern uint8_t *guest;extern unsigned sleep_hits;void sleep_shim();void run_reference(uint8_t*,uint64_t*);}
static bool step(Executor&e,GuestContext&c){return dispatch_emitted(e,c,tree_step);}
static void observe(const Route&r,const LiftHleCall&call,bool enter){capture_import(stdout,r,call,guest,0x100000,enter);}
int main(int argc,char**){
 guest=(uint8_t*)calloc(0x100000,1);assert(guest);
 uint64_t resume=0x1753e30;memcpy(guest+0x80000-8,&resume,8);
 if(argc>1){uint64_t out[2];run_reference(guest,out);assert(out[0]==0&&out[1]==0x80000&&sleep_hits==1);printf("RESULT rax=%llx rsp=%llx resume=%llx hits=%u\n",(unsigned long long)out[0],(unsigned long long)out[1],(unsigned long long)resume,sleep_hits);return 0;}
 SyntheticImport imp{0x2782100,"sceKernelSleep",sleep_shim};bind_synthetic_imports(&imp,1);
 GuestContext c{};c.mem_base=guest;c.mem_size=0x100000;c.rip=0x1753e2d;c.rsp=0x80000;c.rax=0x10000;c.rdi=0;
 uint64_t target=imp.pc;memcpy(guest+0x10010,&target,8);
 Executor e{c,step,resolve_import,dispatch_import,observe};
 e.run_until(0x1753e32,0x80000);assert(c.rax==0&&sleep_hits==1);
 printf("RESULT rax=%llx rsp=%llx resume=%llx hits=%u\n",(unsigned long long)c.rax,(unsigned long long)c.rsp,(unsigned long long)resume,sleep_hits);
}
