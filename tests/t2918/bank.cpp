#include "emitted_step.h"
#include "import_ingress.h"
extern "C" {
#include "lift_guest_arena.h"
}
#include <assert.h>
using namespace lift_cpp;
extern void tree_step(GuestContext*);
[[noreturn]] void fail(uint64_t pc){Executor::reject("generated PC",pc);}
extern "C" {void run_reference(uint8_t*,uint64_t*);}
static bool step(Executor&e,GuestContext&c){return dispatch_emitted(e,c,tree_step);}
int main(int argc,char**argv){
 setbuf(stdout,nullptr);assert(!lift_arena_map());assert(lift_arena_load_image("/mnt/v/masseffect/me1-sw2/out/wt-yield/out/lift/guest_image.bin")>0);lift_arena_init_state();
 uint64_t out[8]={};bool neg=argc>1&&!strcmp(argv[1],"negative");
 if(argc>1&&!neg)run_reference(guest,out);
 else {GuestContext c{};c.mem_base=guest;c.mem_size=LIFT_GUEST_SIZE;c.rip=0x80;c.rsp=LIFT_STACK_OFF;c.fs_base=LIFT_TLS_OFF;c.rdi=LIFT_ARGS_OFF;c.rsi=LIFT_ARGS_OFF+0x40;
 Executor e{c,step,resolve_import,dispatch_import,nullptr};e.run_until(neg?0x99:0x1cf6380,LIFT_STACK_OFF-48);
 uint64_t state[]={c.rsp,c.rbp,c.rbx,c.r14,c.r15,c.rdi,c.rsi,c.rax};memcpy(out,state,sizeof out);assert(e.instructions==10);}
 printf("STATE pc=%s",argc>1&&!neg?"99":"1cf6380");for(unsigned i=0;i<8;i++)printf(" r%u=%llx",i,(unsigned long long)out[i]);
 for(unsigned i=0;i<6;i++){uint64_t v;memcpy(&v,guest+out[0]+i*8,8);printf(" stack%u=%llx",i,(unsigned long long)v);}
 puts("");assert(out[0]==LIFT_STACK_OFF-(argc>1&&!neg?40:48)&&out[1]==LIFT_STACK_OFF-8&&out[3]==1);
}
