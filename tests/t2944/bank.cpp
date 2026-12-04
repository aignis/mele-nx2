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
static unsigned calls;static bool tracing_tail;static bool saw_tail;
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
static bool step(Executor&e,GuestContext&c){
 if(tracing_tail){printf("TAIL_STEP pc=%llx rsp=%llx\n",(unsigned long long)c.rip,(unsigned long long)c.rsp);
 if(c.rip==0x24b23){saw_tail=true;assert(c.rsp==0x80140&&word(c.rsp)==0x74);}}
 bool ok=dispatch_emitted(e,c,tree_step);
 if(tracing_tail&&saw_tail){assert(c.rip==0x1cf4a40&&c.rsp==0x80140&&word(c.rsp)==0x74);}
 return ok;
}
int main(int argc,char**argv){
 setbuf(stdout,nullptr);assert(argc==2);bool f4=!strcmp(argv[1],"f4");
 puts("DIRECTED_FIXTURE_NOT_CAPTURE_NOT_ELF_BOOT");assert(!lift_arena_map());assert(lift_arena_load_image("/mnt/v/masseffect/me1-sw2/out/wt-yield/out/lift/guest_image.bin")>0);lift_arena_init_state();
 memset(guest+0x80000,0xa5,0x80);memset(guest+object,0,16);guest[desc]=1;guest[desc+1]=0;
 uint64_t ret=0x2ca80;memcpy(guest+0x80000,&ret,8);
 uint64_t initial[]={0x80000,0x80068,desc,object,attr,attr,0,0},out[8]{};
 if(f4)run_reference(guest,out,initial);
 else{GuestContext c{};c.mem_base=guest;c.mem_size=LIFT_GUEST_SIZE;c.fs_base=LIFT_TLS_OFF;c.rip=0x1cf49a0;c.rsp=initial[0];c.rbp=initial[1];c.rbx=desc;c.r14=object;c.r15=attr;c.rdi=attr;
 Executor e{c,step,resolve_import,dispatch_import,nullptr};e.quota=128;e.run_until(0x2cae5,0x80008);
 if(!strcmp(argv[1],"tail")){
  // Extra fixture frames are explicit test input, not a T2941 capture.
  auto put=[](uint64_t p,uint64_t v){memcpy(guest+p,&v,8);};
  constexpr uint64_t guard=0x12345678abcdef00ULL;
  c.r12=0x120000;put(0x120000,guard);put(0x80040,guard);
  put(0x80048,0x120000);put(0x80050,0x120000);put(0x80058,0);put(0x80060,0);
  put(0x80068,0x80118);put(0x80070,0x2ca1d);
  put(0x80108,guard);put(0x80110,object);put(0x80118,0x80138);put(0x80120,0x24b0c);
  put(0x80130,0x777);put(0x80138,0x888);put(0x80140,0x74);
  tracing_tail=true;e.run_until(0x1cf4a40,0x80140);
  assert(saw_tail&&c.rdi==0x248d0&&c.rsi==object&&c.rdx==0x2600080&&word(c.rsp)==0x74&&calls==6);
  printf("TAIL_PASS pc=1cf4a40 rdi=%llx rsi=%llx rdx=%llx rsp=%llx stacked=%llx no_cxa_execution=1\n",(unsigned long long)c.rdi,(unsigned long long)c.rsi,(unsigned long long)c.rdx,(unsigned long long)c.rsp,(unsigned long long)word(c.rsp));
  return 0;
 }
 uint64_t values[]={c.rsp,c.rbp,c.rbx,c.r14,c.r15,c.rdi,c.rsi,c.rax};memcpy(out,values,sizeof out);}
 assert(calls==6&&word(attr)==0x41545452&&word(object)==0x5359000000000001ULL&&word(object+8)==0);
 for(unsigned i=0;i<32;i++)assert(guest[name+i]==0);
 printf("STATE pc=2cae5");for(unsigned i=0;i<8;i++)printf(" r%u=%llx",i,(unsigned long long)out[i]);
 printf(" handle=%llx object8=%llx attr=%llx name_zero_bytes=32\n",(unsigned long long)word(object),(unsigned long long)word(object+8),(unsigned long long)word(attr));
}


