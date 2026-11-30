#include "profiler.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <setjmp.h>
#include <pthread.h>
#include <stdatomic.h>
#include <time.h>
static int context[2];static jmp_buf jb;
static uint64_t tick;
static void sample(unsigned coverage,uint64_t fn) {
 const PfSample *s;pf_sample(++tick);size_t n=pf_records(&s);assert(n);s+=n-1;
 if(s->coverage!=coverage)fprintf(stderr,"tick=%llu expected=%u actual=%llu fn=%llu\n",(unsigned long long)tick,coverage,(unsigned long long)s->coverage,(unsigned long long)s->function);
 assert(s->coverage==coverage);assert(s->function==fn);
}
void _recomp_call_shim(void){pf_event(PF_HLE_IN,0,0);sample(PF_HLE,0);pf_event(PF_HLE_OUT,0,0);sample(PF_VALID,0x100);}
static unsigned fixture_expected=PF_VALID;
void fixture_sample(void){sample(fixture_expected,fixture_expected==PF_VALID?0x200:0);}
extern void fixture_raw_indirect(void) __asm__("_fn_0x600");
extern void fixture_run(void);
static void root(void){pf_event(PF_ROOT,0,0);}
static void enter(uint64_t fn,uintptr_t sp){pf_event(PF_ENTER,fn,sp);}
static void leave(uint64_t fn,uintptr_t sp){pf_event(PF_RETURN,fn,sp);}
void fixture_escape(void){sample(PF_EXIT,0);longjmp(jb,1);}
extern void fixture_nonlocal(void) __asm__("_fn_0x500");
static atomic_int stop;
static void *sampling(void *unused){(void)unused;while(!atomic_load(&stop))pf_sample(123);return 0;}
int main(int argc,char **argv){
 int enabled=argc<2 || atoi(argv[1]);assert(!pf_configure(enabled));assert(pf_configure(enabled)==-1);
 pf_activate(&context[0],77);
 if(!enabled){for(unsigned i=0;i<100000;i++){enter(1,100);leave(1,100);}const PfSample *s;pf_sample(1);assert(!pf_records(&s));puts("PASS default OFF produces no samples");return 0;}
 enter(1,1000);sample(PF_UNROOTED,0);root();fixture_run();sample(PF_UNROOTED,0);
 root();enter(1,1000);enter(2,900);sample(PF_VALID,2);leave(2,900);sample(PF_VALID,1);
 // Cooperative fiber A -> B -> A retains independent stacks and generations.
 pf_activate(&context[1],77);sample(PF_UNROOTED,0);root();enter(3,800);sample(PF_VALID,3);
 pf_activate(&context[0],77);
 // sampler emits both fibers; last record is inactive B. Inspect active A explicitly.
 const PfSample *s;pf_sample(++tick);size_t n=pf_records(&s);assert(s[n-2].function==1 && s[n-2].coverage==PF_VALID);
 // Owner-filtered sampling emits exactly one identified fiber, including inactive.
 size_t before=n;pf_sample_thread(++tick,77);n=pf_records(&s);assert(n==before+2); /* A and B share owner77 here */
 before=n;pf_sample_thread(++tick,999);assert(pf_records(&s)==before);
 // Unknown transfer is latched; entry and apparently matching returns cannot repair it.
 pf_event(PF_UNKNOWN,0,0);enter(4,700);leave(4,700);pf_sample(++tick);n=pf_records(&s);assert(!s[n-2].function && s[n-2].coverage==PF_EXIT);
 pf_activate(0,77);
 // Use B for last-record assertions from here.
 pf_activate(&context[1],88);root();enter(1,1000);
 pf_event(PF_HLE_IN,0,0);sample(PF_HLE,0);
 // Explicit callback boundary is required; nested HLE returns to callback then parent.
 pf_event(PF_CALLBACK,0,0);enter(2,900);sample(PF_VALID,2);
 pf_event(PF_HLE_IN,0,0);sample(PF_HLE,0);pf_event(PF_HLE_OUT,0,0);leave(2,900);sample(PF_HLE,0);
 pf_event(PF_HLE_OUT,0,0);sample(PF_VALID,1);
 pf_event(PF_HLE_IN,0,0);enter(3,900);sample(PF_MISMATCH,0);
 PfFailure failure[2];size_t failures=pf_failures(failure,2);assert(failures==1 && failure[0].thread==88 && failure[0].kind==PF_ENTER && failure[0].function==3 && failure[0].hle==1 && failure[0].top_hle==0);
 root();if(!setjmp(jb))fixture_nonlocal();sample(PF_EXIT,0);enter(2,900);sample(PF_EXIT,0);
 root();enter(1,1000);pf_event(PF_TAIL,2,1000);sample(PF_PENDING,0);
 enter(2,1000);sample(PF_VALID,2);leave(2,1000);sample(PF_UNROOTED,0);
 root();enter(1,1000);pf_event(PF_TAIL,2,1000);enter(2,900);sample(PF_MISMATCH,0);
 root();enter(1,1000);pf_event(PF_TAIL,2,1000);leave(1,1000);sample(PF_PENDING,0);
 root();enter(1,1000);pf_event(PF_TAIL,2,900);sample(PF_MISMATCH,0);
 root();enter(1,1000);leave(2,1000);sample(PF_MISMATCH,0);
 root();enter(1,1000);enter(2,1100);sample(PF_MISMATCH,0);
 root();for(unsigned i=0;i<PF_DEPTH+1;i++)enter(i+1,10000-16*i);sample(PF_OVERFLOW,0);
 pf_reset(&context[1]);sample(PF_UNROOTED,0);
 root();fixture_expected=PF_EXIT;fixture_raw_indirect();sample(PF_EXIT,0);fixture_expected=PF_VALID;
 // Publication race test: every valid sample must be an exact coherent leaf or parent.
 root();pthread_t thread;assert(!pthread_create(&thread,0,sampling,0));
 for(unsigned i=0;i<100000;i++){enter(10,1000);enter(20,900);leave(20,900);leave(10,1000);root();}
 atomic_store(&stop,1);pthread_join(thread,0);n=pf_records(&s);
 for(size_t i=0;i<n;i++){if(s[i].coverage==PF_BUSY)assert(s[i].thread==77 || s[i].thread==88);assert(s[i].coverage!=PF_VALID || s[i].function);assert(s[i].coverage==PF_VALID || !s[i].function);}
 for(unsigned i=0;i<PF_RECORDS;i++)pf_sample(++tick);
 assert(pf_lost());
 puts("PASS integrated direct indirect recursion tail fibers HLE callback longjmp negatives overflow publication");
 return 0;
}
