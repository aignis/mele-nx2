#include "emitted_step.h"
#include "atexit_registry.h"
#include "import_ingress.h"
#include "guest_provider.h"
extern "C" {
#include "lift_guest_arena.h"
void _shim_unresolved_stub(){}
}
#include "initial.h"
#include <assert.h>
using namespace lift_cpp;
extern void tree_step(GuestContext*);
[[noreturn]] void fail(uint64_t pc){Executor::reject("generated PC",pc);}
static AtexitRegistry registry;static unsigned highs,steps;
static const GuestImport imports[]={{0x1cf6380,{"bzQExy189ZI","libc","libc",1}}};
static const GuestExport exports[]={{{"bzQExy189ZI","libc","libc",1},0x400a71b0}};
static bool step(Executor&e,GuestContext&c){
 uint64_t before=c.rip;auto link=link_guest_import(c.rip,imports,1,exports,1);
 if(link==GuestLinkResult::Unresolved)Executor::reject("unresolved provider",before);
 if(link==GuestLinkResult::Resolved){printf("LINK from=%llx to=%llx\n",(unsigned long long)before,(unsigned long long)c.rip);return true;}
 assert((c.rip>=0x80&&c.rip<=0xad)||c.rip==0x400a71b0);++steps;
 printf("STEP pc=%llx rsp=%llx rdi=%llx\n",(unsigned long long)c.rip,(unsigned long long)c.rsp,(unsigned long long)c.rdi);
 return dispatch_emitted(e,c,tree_step);
}
static bool resolve(uint64_t pc,Route&r){if(pc==0x1cf6380)return false;return resolve_atexit(pc,r)||resolve_import(pc,r);}
static uint64_t provider(Executor&,const Route&r,const uint64_t*a,LiftHleResult&){
 const uint64_t expected[]={0x2f00040,0x1cf4860},returns[]={0xa1,0xad};
 assert(highs<2&&a[5]==expected[highs]&&a[7]==0x2faffd0);
 uint64_t resume;memcpy(&resume,guest+a[7],8);assert(resume==returns[highs]);
 uint64_t rc=dispatch_atexit(registry,r,a);assert(rc==0&&registry.size()==highs+1);
 uint64_t stored;assert(registry.registered_callback(highs,stored)&&stored==a[5]);
 printf("REGISTER ordinal=%u site=%llx rdi=%llx rc=%llx resume=%llx stored=%llx\n",highs,(unsigned long long)r.site,(unsigned long long)a[5],(unsigned long long)rc,(unsigned long long)resume,(unsigned long long)stored);++highs;return rc;
}
int main(int argc,char**argv){
 setbuf(stdout,nullptr);assert(argc==2);bool capture=!strcmp(argv[1],"capture");
 printf("MODE %s\n",capture?"T2918_F4_FALLBACK_CAPTURE_AT_99_NOT_FULL_BOOT":"ELF_ENTRY_80_NO_INTERMEDIATE_INJECTION");
 assert(!lift_arena_map());assert(lift_arena_load_image("/mnt/v/masseffect/me1-sw2/out/wt-yield/out/lift/guest_image.bin")>0);lift_arena_init_state();
 GuestContext c{};c.mem_base=guest;c.mem_size=LIFT_GUEST_SIZE;c.fs_base=LIFT_TLS_OFF;
 c.rip=0x80;c.rsp=LIFT_STACK_OFF;c.rdi=LIFT_ARGS_OFF;c.rsi=LIFT_ARGS_OFF+0x40;
 if(capture){c.rip=0x99;c.rsp=captured[0];c.rbp=captured[1];c.rbx=captured[2];c.r14=captured[3];c.r15=captured[4];c.rdi=captured[5];c.rsi=captured[6];c.rax=captured[7];}
 Executor e{c,step,resolve,provider,nullptr};e.quota=64;
 e.run_until(0x20,0x2faffd0);
 uint64_t a,b;assert(registry.registered_callback(0,a)&&registry.registered_callback(1,b));
 assert(highs==2&&a==0x2f00040&&b==0x1cf4860&&registry.size()==2&&!e.callback_depth);
 printf("PASS stopped_before_constructors pc=%llx rsp=%llx registrations=%u callbacks=0 order=%llx,%llx steps=%u\n",(unsigned long long)c.rip,(unsigned long long)c.rsp,highs,(unsigned long long)a,(unsigned long long)b,steps);
}
