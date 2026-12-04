#include "emitted_step.h"
#include "import_ingress.h"
extern "C" {
#include "lift_guest_arena.h"
void __real_host_shim_hit(const void*,uint64_t,LiftHleCall*);
void run_reference(uint8_t*,uint64_t*,const uint64_t*);
void _shim_unresolved_stub(){}
void _shim_scePthreadMutexattrInit(){}
void _shim_scePthreadMutexattrSettype(){}
void _shim_strncpy(){}
void _shim_scePthreadMutexInit(){}
void _shim_scePthreadMutexattrDestroy(){}
}
#include <assert.h>
using namespace lift_cpp;
extern void tree_step(GuestContext*);
[[noreturn]] void fail(uint64_t pc){Executor::reject("generated PC",pc);}
static unsigned calls;
static constexpr uint64_t attr=0x80010,object=0x2645c80,desc=0x110000,name=0x80018;
static uint64_t word(uint64_t p){uint64_t x;memcpy(&x,guest+p,8);return x;}
extern "C" void __wrap_host_shim_hit(const void*shim,uint64_t site,LiftHleCall*frame){
 static const uint64_t pcs[]={0x1cf49a0,0x1cf4a20,0x1cf4a20,0x1cf4d80,0x1cf4a50,0x1cf4a10};
 static const uint64_t returns[]={0x2ca80,0x2ca8d,0x2ca97,0x2caa9,0x2cada,0x2cae5};
 auto a=frame->args;unsigned i=calls++;assert(i<6&&site==pcs[i]&&word(a[7])==returns[i]);
 uint64_t di=i==3?name:i==4?object:attr;assert(a[5]==di);
 if(i==1)assert(a[4]==2);if(i==2)assert(a[4]==0);
 if(i==3)assert(a[4]==desc+1&&a[3]==31);
 if(i==4)assert(a[4]==attr&&a[3]==0);
 __real_host_shim_hit(shim,site,frame);
 assert(frame->result.value==(i==3?name:0));
 assert(word(attr)==0x41545452);
 if(i==4)assert(word(object)==0x5359000000000001ULL);
 printf("CALL ordinal=%u site=%llx rdi=%llx",i,(unsigned long long)site,(unsigned long long)a[5]);
 if(i==1||i==2||i==3||i==4)printf(" rsi=%llx",(unsigned long long)a[4]);
 if(i==3||i==4)printf(" rdx=%llx",(unsigned long long)a[3]);
 printf(" return=%llx resume=%llx attr=%llx handle=%llx\n",(unsigned long long)frame->result.value,(unsigned long long)returns[i],(unsigned long long)word(attr),(unsigned long long)word(object));
}
static bool step(Executor&e,GuestContext&c){return dispatch_emitted(e,c,tree_step);}
int main(int argc,char**argv){
 setbuf(stdout,nullptr);assert(argc==2);bool f4=!strcmp(argv[1],"f4");
 puts("DIRECTED_FIXTURE_NOT_CAPTURE_NOT_ELF_BOOT");assert(!lift_arena_map());assert(lift_arena_load_image("/mnt/v/masseffect/me1-sw2/out/wt-yield/out/lift/guest_image.bin")>0);lift_arena_init_state();
 memset(guest+0x80000,0xa5,0x80);memset(guest+object,0,16);guest[desc]=1;guest[desc+1]=0;
 uint64_t ret=0x2ca80;memcpy(guest+0x80000,&ret,8);
 uint64_t initial[]={0x80000,0x80068,desc,object,attr,attr,0,0},out[8]{};
 if(f4)run_reference(guest,out,initial);
 else{GuestContext c{};c.mem_base=guest;c.mem_size=LIFT_GUEST_SIZE;c.fs_base=LIFT_TLS_OFF;c.rip=0x1cf49a0;c.rsp=initial[0];c.rbp=initial[1];c.rbx=desc;c.r14=object;c.r15=attr;c.rdi=attr;
 Executor e{c,step,resolve_import,dispatch_import,nullptr};e.quota=128;e.run_until(0x2cae5,0x80008);
 uint64_t values[]={c.rsp,c.rbp,c.rbx,c.r14,c.r15,c.rdi,c.rsi,c.rax};memcpy(out,values,sizeof out);}
 assert(calls==6&&word(attr)==0x41545452&&word(object)==0x5359000000000001ULL&&word(object+8)==0);
 for(unsigned i=0;i<32;i++)assert(guest[name+i]==0);
 printf("STATE pc=2cae5");for(unsigned i=0;i<8;i++)printf(" r%u=%llx",i,(unsigned long long)out[i]);
 printf(" handle=%llx object8=%llx attr=%llx name_zero_bytes=32\n",(unsigned long long)word(object),(unsigned long long)word(object+8),(unsigned long long)word(attr));
}

