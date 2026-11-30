#include "profiler.h"
#include "guest_context.h"
#include "lift_cpu_fault.h"
#include <assert.h>
#include <setjmp.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static LiftGuestContext a,b;
static jmp_buf escape;
static unsigned mode,helper,observations,valid,invalid;
static uintptr_t buffer;
static unsigned char arena[4096],snapshot[4096];
static const char *names[]={"_recomp_guest_setjmp","_recomp_guest_do_longjmp","_recomp_save_jmp_record"};
extern void guest_run(void *fn,uintptr_t buffer);
extern void leaf(void) __asm__("_fn_0x100");
extern void reentry(void) __asm__("_fn_0x300");
extern void recovered(void) __asm__("_fn_0x400");
extern void other(void) __asm__("_fn_0x500");
extern unsigned lift_cpu_fault_state;
extern uint64_t call_guest_cb(void *,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t);
static void observe(unsigned coverage,uint64_t fn){
 const PfSample *p;pf_sample(++observations);size_t n=pf_records(&p);int found=0;
 for(size_t i=0;i<n;i++)assert(p[i].coverage==PF_VALID || p[i].function==0);
 for(size_t i=0;i<n;i++)if(p[i].ns==observations && p[i].coverage!=PF_INACTIVE){
  assert(!found++);assert(p[i].coverage==coverage);assert(p[i].function==fn);
 }
 assert(found);if(coverage==PF_VALID)valid++;else invalid++;
}
unsigned observe_leaf(void){observe(PF_VALID,0x200);return helper;}
void observe_reentry(void){observe(PF_MISMATCH,0);}
void observe_recovered(void){observe(PF_VALID,0x400);}
void observe_other(void){observe(PF_VALID,0x500);}
void lift_cpu_fault_notify(const LiftCpuFault *f){
 assert(f->kind==LIFT_CPU_INCOMPLETE_HELPER);assert(!strcmp(f->helper,names[helper]));
 observe(PF_EXIT,0);assert(!memcmp(arena,snapshot,sizeof arena));
 /* Test-only exit injection at the actual fault observer. No guest implementation. */
 if(mode)longjmp(escape,1);
}
__attribute__((noreturn)) void svcExitProcess(void){observe(PF_EXIT,0);puts("PASS actual stub terminates after invalidation");fflush(stdout);_Exit(86);}
static void root(void){pf_event(PF_ROOT,0,0);} /* Exact runtime_lift guest lifecycle. */
static void run_a(void){
 lift_guest_context_activate(&a);root();lift_cpu_fault_state=0;
 if(!setjmp(escape)){guest_run(leaf,buffer);assert(0);}
 observe(PF_EXIT,0);
 /* Exact effective call_guest_cb overlay, including its PF_CALLBACK bridge. */
 call_guest_cb(reentry,(uintptr_t)arena,0,2048,0,0,0);observe(PF_MISMATCH,0);
 /* No root: ordinary guest reentry must not resurrect the abandoned leaf. */
 guest_run(reentry,buffer);observe(PF_MISMATCH,0);
 /* Real context reset changes generation; it does not restore an old stack. */
 lift_guest_context_reset(&a);observe(PF_UNROOTED,0);root();guest_run(recovered,buffer);
 observe(PF_UNROOTED,0);assert(!memcmp(arena,snapshot,sizeof arena));
}
void run_other_fiber(void){LiftGuestContext saved=b;run_a();assert(!memcmp(&b,&saved,sizeof b));lift_guest_context_activate(&b);}
int main(int argc,char **argv){
 assert(argc==2 || argc==3);mode=atoi(argv[1]);assert(!pf_configure(1));
 if(!mode && argc==3)helper=(unsigned)atoi(argv[2]);
 unsigned first=helper;
 memset(arena,0x5a,sizeof arena);memset(arena+2040,0,8);memcpy(snapshot,arena,sizeof arena);
 lift_guest_context_reset(&a);lift_guest_context_reset(&b);
 for(helper=first;helper<3;helper++)for(unsigned v=0;v<3;v++){
  /* These opaque values reach the actual helper; it must never dereference them. */
  buffer=v==0?(uintptr_t)(arena+128):v==1?0xdeadbeef:(uintptr_t)&b;
  lift_guest_context_activate(&b);root();guest_run(other,0);
 }
 assert(!pf_lost());printf("PASS exact bridge/stubs/fault nonlocal reentry unknown-buffer other-fiber: valid=%u withheld=%u observations=%u\n",valid,invalid,observations);
}
