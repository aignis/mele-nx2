#include "emitted_step.h"
#include "import_ingress.h"
extern "C" {
#include "lift_guest_arena.h"
void run_reference(uint8_t*,uint64_t*,const uint64_t*);
void writes_begin();void writes_end();
}
#include "initial.h"
#include <assert.h>
using namespace lift_cpp;
extern void tree_step(GuestContext*);
[[noreturn]] void fail(uint64_t pc){Executor::reject("generated PC",pc);}
static bool step(Executor&e,GuestContext&c){return dispatch_emitted(e,c,tree_step);}
int main(int argc,char**argv){
 setbuf(stdout,nullptr);puts("DIRECTED_FROM_T2918_F4_FALLBACK_CAPTURE not_full_boot");assert(!lift_arena_map());assert(lift_arena_load_image("/mnt/v/masseffect/me1-sw2/out/wt-yield/out/lift/guest_image.bin")>0);lift_arena_init_state();
 bool neg=argc>1&&!strcmp(argv[1],"negative");GuestContext c{};c.mem_base=guest;c.mem_size=LIFT_GUEST_SIZE;c.fs_base=LIFT_TLS_OFF;
 Executor e{c,step,resolve_import,dispatch_import,nullptr};
 if(neg){c.rip=0x80;c.rsp=LIFT_STACK_OFF;c.rdi=LIFT_ARGS_OFF;c.rsi=LIFT_ARGS_OFF+0x40;e.run_until(0x99,LIFT_STACK_OFF-40);abort();}
 c.rip=0x99;c.rsp=captured[0];c.rbp=captured[1];c.rbx=captured[2];c.r14=captured[3];c.r15=captured[4];c.rdi=captured[5];c.rsi=captured[6];c.rax=captured[7];
 uint64_t old_return=0x99;memcpy(guest+captured[0]-8,&old_return,8);
 uint64_t out[8]={};writes_begin();
 if(argc>1)run_reference(guest,out,captured);
 else{e.quota=2;e.run_until(0x1cf6390,captured[0]-8);assert(e.instructions==2&&e.quota==0);uint64_t values[]={c.rsp,c.rbp,c.rbx,c.r14,c.r15,c.rdi,c.rsi,c.rax};memcpy(out,values,sizeof out);}
 writes_end();printf("STATE pc=1cf6390");for(unsigned i=0;i<8;i++)printf(" r%u=%llx",i,(unsigned long long)out[i]);uint64_t resume;memcpy(&resume,guest+out[0],8);printf(" resume=%llx\n",(unsigned long long)resume);
 assert(resume==0xa1&&out[0]==captured[0]-8&&out[5]==captured[2]);
 for(unsigned i=1;i<8;i++)if(i!=5)assert(out[i]==captured[i]);
}
