#include "contract.h"
#include "import_ingress.h"
extern "C" {
#include "lift_guest_arena.h"
void _shim_unresolved_stub(){}
void host_shim_hit(const void*,uint64_t,LiftHleCall*);
}
#include <assert.h>
using namespace lift_cpp;
extern void tree_step(GuestContext*);
[[noreturn]] void fail(uint64_t pc){Executor::reject("generated dispatcher unresolved PC",pc);}
namespace atexit_contract {
static unsigned count,phase,violations,steps;
static uint64_t observed[8];
static bool step(Executor&e,GuestContext&c){
 if(c.rip==first||c.rip==second){
  if(phase!=2)++violations;
  assert(count<8);observed[count++]=c.rip;
  printf("ENTER_CALLBACK phase=%u pc=%llx\n",phase,(unsigned long long)c.rip);
 }
 ++steps;return dispatch_emitted(e,c,tree_step);
}
void invoke_guest(Executor&e,uint64_t pc){
 GuestContext before=e.context;
 auto r=e.invoke(pc,e.context.fs_base,0x80000,0x10000,0,0);
 assert(!memcmp(&before,&e.context,sizeof before));
 assert(!e.callback_depth&&!e.hle_depth);
 assert(r.integer==(pc==first?0:1));
 printf("CALLBACK phase=%u pc=%llx result=%llx returned=1 steps_total=%u\n",phase,(unsigned long long)pc,(unsigned long long)r.integer,steps);
}
int check(Executor&e,const Candidate&candidate){
 count=phase=violations=steps=0;
 uint64_t rc[2];const uint64_t pcs[]={first,second};
 phase=1;
 for(unsigned i=0;i<2;i++){
  rc[i]=candidate.register_guest(e,pcs[i]);
  printf("REGISTER pc=%llx return=%llx calls=%u\n",(unsigned long long)pcs[i],(unsigned long long)rc[i],count);
  if(rc[i]||count)++violations;
 }
 unsigned during_registration=count;phase=2;
 puts("NORMAL_EXIT boundary=test_driver");candidate.normal_exit(e);phase=3;
 bool ok=!violations&&!during_registration&&count==2&&observed[0]==second&&observed[1]==first;
 printf("CONTRACT %s registrations=2 zero_returns=%u calls_during_registration=%u calls_at_exit=%u violations=%u\n",ok?"PASS":"FAIL",unsigned(!rc[0])+unsigned(!rc[1]),during_registration,count-during_registration,violations);
 return ok?0:2;
}
// Scripted traces exercise the checker, never retain registrations or implement a registry.
static uint64_t scripted_register(Executor&,uint64_t){return 0;}
static void scripted_exit(Executor&e){invoke_guest(e,second);invoke_guest(e,first);}
static void fifo_exit(Executor&e){invoke_guest(e,first);invoke_guest(e,second);}
static void missing_exit(Executor&e){invoke_guest(e,second);}
static void duplicate_exit(Executor&e){invoke_guest(e,second);invoke_guest(e,second);}
static uint64_t early_register(Executor&e,uint64_t pc){invoke_guest(e,pc);return 0;}
static void absent_exit(Executor&){puts("NO_GUEST_EXIT_DRAIN selected_runtime_has_none");}
static uint64_t stub_register(Executor&e,uint64_t pc){
 // The C++ resolver intentionally rejects this binding=1 import. Exercise the
 // real F4 boundary directly for the negative, as captured in T2925.
 LiftHleCall call{};call.args[5]=pc;call.args[7]=0x90000;call.args[18]=e.context.fs_base;
 uint64_t ret=0x1234cafe;memcpy(guest+0x90000,&ret,8);
 host_shim_hit((const void*)_shim_unresolved_stub,0x1cf6390,&call);
 return call.result.value;
}
static uint64_t provider(Executor&e,const Route&r,const uint64_t*a,LiftHleResult&out){
 if(r.site==0x300000)return 1; // Existing emitted parent takes its nonzero epilogue path.
 return dispatch_import(e,r,a,out);
}
static bool resolve(uint64_t pc,Route&r){
 if(pc==0x300000){r={"callback-leaf-fixture",pc,1};return true;}
 return resolve_import(pc,r);
}
}
int main(int argc,char**argv){
 using namespace atexit_contract;
 setbuf(stdout,nullptr);assert(argc==2);assert(!lift_arena_map());
 auto put=[](uint64_t p,uint64_t v){memcpy(guest+p,&v,8);};
 // The two unmodified emitted functions are exercised with controlled fixture registers/memory.
 put(0x10028,0);put(0x10058,0);put(0x10000,0x13000);put(0x10018,0x11000);put(0x13010,0x300000);
 GuestContext c{};c.mem_base=guest;c.mem_size=LIFT_GUEST_SIZE;c.fs_base=0x441b331b221b111b;c.rsp=0x90000;
 Executor e{c,step,resolve,provider,nullptr};e.quota=4096;
 Candidate candidate{scripted_register,scripted_exit};
 if(!strcmp(argv[1],"stub"))candidate={stub_register,absent_exit};
 else if(!strcmp(argv[1],"fifo"))candidate.normal_exit=fifo_exit;
 else if(!strcmp(argv[1],"early"))candidate.register_guest=early_register;
 else if(!strcmp(argv[1],"missing"))candidate.normal_exit=missing_exit;
 else if(!strcmp(argv[1],"duplicate"))candidate.normal_exit=duplicate_exit;
 else assert(!strcmp(argv[1],"scripted"));
 return check(e,candidate);
}
