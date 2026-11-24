/* Step3a: real pthreads exercise actual runtime predicates; no guest launcher. */
#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdatomic.h>
#include <pthread.h>
#include <sched.h>
#include <sys/mman.h>
#include "lift_sync.h"
#include "hle_call.h"
uint8_t *guest;
#include "lift_threads.c"
#define CHECK(x) do { if(!(x)){fprintf(stderr,"FAIL %d %s\n",__LINE__,#x);abort();} }while(0)
#define TIMEOUT UINT64_C(0x8002003c)
unsigned me1_trace_budget;
const uint8_t toc_blob_start[1]={0},toc_blob_end[1]={0};
const char filelist_start[1]={0},filelist_end[1]={0};
extern void guest_entry(void),inner_guest(void),single_guest(void),exit_guest(void),gate_guest(void);
void *recomp_lookup_guest(uint64_t x){return x==0x1000?(void*)guest_entry:x==0x1100?(void*)single_guest:x==0x1200?(void*)exit_guest:x==0x1300?(void*)gate_guest:NULL;}
extern uint64_t call_guest_cb(void*,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t);
void me1_log(const char*a,uint64_t b){(void)a;(void)b;}
void me1_puts(const char*a){(void)a;}
void me1_memcpy_note(uint64_t a){(void)a;}
void me1_heapwatch_memcpy(uint64_t a,uint64_t b,uint64_t c){(void)a;(void)b;(void)c;}
int me1_math_dispatch_frame(const char*a,const uint64_t*b,uint64_t*c,uint64_t d,LiftHleResult*e){(void)a;(void)b;(void)c;(void)d;(void)e;return 0;}
int me1_gnm_dispatch(const char*a,const uint64_t*b,uint64_t*c){(void)a;(void)b;(void)c;return 0;}
int64_t host_sh_call(uint64_t op,uint64_t*b){(void)op;(void)b;return -1;}
int lift_videoout_port_ok(int32_t h){return h==1;}
uint64_t lift_videoout_vblank_count(void){return 0;}
uint64_t lift_videoout_tsc(void){return 0;}
extern int lift_equeue_dispatch(const char*,const uint64_t*,uint64_t*);
static uint64_t call(const char*n,uint64_t d,uint64_t s,uint64_t x,uint64_t c,uint64_t r8){
 uint64_t a[38]={0},out;a[5]=d;a[4]=s;a[3]=x;a[2]=c;a[10]=r8;
 if(lift_equeue_dispatch(n,a,&out))return out;
 return hle_dispatch(n,a);
}
static uint64_t g64(uint64_t p){uint64_t v;memcpy(&v,guest+p,8);return v;}
static void p32(uint64_t p,uint32_t v){memcpy(guest+p,&v,4);}
static void delay(void){struct timespec t={0,10000000};nanosleep(&t,NULL);}
static void ready(atomic_int *p){uint64_t until=lift_wait_clock_ns(0)+2000000000;while(!atomic_load(p)){CHECK(lift_wait_clock_ns(0)<until);sched_yield();}}

static _Atomic unsigned entered;
static atomic_uint parallel_progress[2];
static int allowed_guest_cpu[2], observed_guest_cpu[2];
static LiftGuestContext *contexts[2];
static _Thread_local unsigned depth;
extern void lift_spin_yield_asm(void);
uint64_t inner_body(uint64_t fs,uint64_t base,uint64_t sp,uint64_t arg) {
 CHECK(base==(uint64_t)(uintptr_t)guest && fs==g_tls_base+(uint64_t)(me1_current_slot()+1)*0x200);
 CHECK(g64(fs)==fs && lift_guest_context_current()==contexts[arg&1]);
 CHECK(++depth<=3);
 uint64_t value=depth==3?arg:call_guest_cb(inner_guest,base,fs,sp-0x100,arg,0,0);
 CHECK(value==arg);depth--;return value;
}
uint64_t native_body(uint64_t fs,uint64_t base,uint64_t sp,uint64_t arg) {
 cpu_set_t selected;CPU_ZERO(&selected);CPU_SET(allowed_guest_cpu[arg&1],&selected);
 CHECK(!pthread_setaffinity_np(pthread_self(),sizeof(selected),&selected));
 observed_guest_cpu[arg&1]=sched_getcpu();
 int slot=me1_current_slot();CHECK(slot>=0 && slot<THREAD_MAX);
 CHECK(base==(uint64_t)(uintptr_t)guest && fs==g_tls_base+(uint64_t)(slot+1)*0x200);
 CHECK(g64(fs)==fs && g64(fs+0x70)==fs);
 CHECK(sp==GUEST_STACK_BASE+(uint64_t)slot*GUEST_STACK_SIZE+GUEST_STACK_SIZE-0x200);
 LiftGuestContext *cpu=lift_guest_context_current();contexts[arg&1]=cpu;cpu->rax=arg;
 atomic_fetch_add(&entered,1);while(atomic_load(&entered)<2)me1_yield();
 for(unsigned i=0;i<10000 || atomic_load_explicit(&parallel_progress[(arg^1)&1],memory_order_acquire)<10000;i++) {
  atomic_fetch_add_explicit(&parallel_progress[arg&1],1,memory_order_release);
  CHECK(cpu->rax==arg);
 }
 CHECK(contexts[0]!=contexts[1] && cpu->rax==arg);
 CHECK(call_guest_cb(inner_guest,base,fs,sp-0x100,arg,0,0)==arg && !depth);
 int key=me1_key_create();CHECK(key>0);me1_key_set(key,arg);CHECK(me1_key_get(key)==arg);
 for(unsigned i=0;i<512;i++)lift_spin_yield_asm();
 return UINT64_C(0x12345678abc00000)|arg;
}
/* Double join: two joiners on one thread, released while both may be waiting, then slot reuse. */
static atomic_int gate_open;
uint64_t gate_body(uint64_t arg){while(!atomic_load(&gate_open))me1_yield();return arg;}
typedef struct { int idx,rc; uint64_t value; atomic_int *started; } Joiner;
static void *joiner(void *p){Joiner *j=p;atomic_fetch_add(j->started,1);j->rc=me1_thread_join_value(j->idx,&j->value);return NULL;}
static void double_join_round(unsigned round){
 atomic_store(&gate_open,0);
 CHECK(!call("scePthreadCreate",0x2100,0,0x1300,0x500+round,0));int idx=(int)g64(0x2100)-1;
 atomic_int started=0;Joiner a={idx,99,0,&started},b={idx,99,0,&started};pthread_t ta,tb;
 CHECK(!pthread_create(&ta,NULL,joiner,&a));CHECK(!pthread_create(&tb,NULL,joiner,&b));
 while(atomic_load(&started)<2)sched_yield();
 if(round%3)delay();             /* both usually blocked in the wait; round%3==0 races the release */
 atomic_store(&gate_open,1);
 CHECK(!pthread_join(ta,NULL));CHECK(!pthread_join(tb,NULL));
 int ok=(a.rc==0)+(b.rc==0);CHECK(ok==1);
 Joiner *w=a.rc==0?&a:&b,*l=a.rc==0?&b:&a;CHECK(w->value==0x500+round && l->rc==-1);
 CHECK(__atomic_load_n(&g_threads[idx].state,__ATOMIC_ACQUIRE)==TH_FREE && !g_threads[idx].native_joining && !g_threads[idx].native_created);
 /* reuse: next create may take the same slot and must join normally */
 CHECK(!call("scePthreadCreate",0x2100,0,0x1200,0x900+round,0));
 CHECK(!call("scePthreadJoin",g64(0x2100),0x2300,0,0,0));CHECK(g64(0x2300)==0x900+round);
}
int main(void) {
 guest=mmap(NULL,LIFT_GUEST_SIZE,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);CHECK(guest!=MAP_FAILED);
 cpu_set_t allowed;CHECK(!sched_getaffinity(0,sizeof(allowed),&allowed));unsigned ncpu=0;
 for(unsigned c=0;c<CPU_SETSIZE && ncpu<2;c++)if(CPU_ISSET(c,&allowed))allowed_guest_cpu[ncpu++]=c;
 CHECK(ncpu==2);
 me1_threads_init(0x5000000);CHECK(native_enabled && !me1_native_main_start());
 uint64_t attr=0x2000;CHECK(!call("scePthreadAttrInit",attr,0,0,0,0));p32(0x2010,400);
 CHECK(!call("scePthreadAttrSetschedparam",attr,0x2010,0,0,0));CHECK(!call("scePthreadAttrSetaffinity",attr,3,0,0,0));
 CHECK(!call("scePthreadCreate",0x2100,attr,0x1000,0,0));
 CHECK(!call("scePthreadCreate",0x2110,attr,0x1000,1,0));
 uint64_t h[2]={g64(0x2100),g64(0x2110)};CHECK(h[0] && h[1] && h[0]!=h[1]);
 CHECK(!call("scePthreadGetprio",h[0],0x2200,0,0,0));CHECK(*(int*)(guest+0x2200)==400);
 CHECK(!call("scePthreadGetaffinity",h[0],0x2210,0,0,0));CHECK(g64(0x2210)==3);
 for(unsigned i=0;i<2;i++){CHECK(!call("scePthreadJoin",h[i],0x2300+8*i,0,0,0));CHECK(g64(0x2300+8*i)==(UINT64_C(0x12345678abc00000)|i));}
 CHECK(observed_guest_cpu[0]!=observed_guest_cpu[1]);
 printf("NATIVE_TWO_CPU_PROGRESS_PASS cpu=%d,%d progress=%u,%u\n",observed_guest_cpu[0],observed_guest_cpu[1],atomic_load(&parallel_progress[0]),atomic_load(&parallel_progress[1]));
 CHECK(!call("scePthreadCreate",0x2100,0,0x1200,7,0));
 CHECK(!call("scePthreadJoin",g64(0x2100),0x2300,0,0,0));CHECK(g64(0x2300)==7);
 for(unsigned i=0;i<64;i++) {
  CHECK(!call("scePthreadCreate",0x2100,0,0x1100,7,0));int idx=(int)g64(0x2100)-1;
  CHECK(!call("scePthreadDetach",(uint64_t)idx+1,0,0,0,0));
  uint64_t until=lift_wait_clock_ns(0)+2000000000ull;
  while(__atomic_load_n(&g_threads[idx].state,__ATOMIC_ACQUIRE)!=TH_DONE){CHECK(lift_wait_clock_ns(0)<until);me1_yield();}
  native_reap_detached();CHECK(__atomic_load_n(&g_threads[idx].state,__ATOMIC_ACQUIRE)==TH_FREE);
 }
 CHECK(!call("scePthreadAttrSetdetachstate",attr,1,0,0,0));
 for(unsigned i=0;i<8;i++) {
  CHECK(!call("scePthreadCreate",0x2100,attr,0x1100,7,0));int idx=(int)g64(0x2100)-1;
  uint64_t until=lift_wait_clock_ns(0)+2000000000ull;
  while(__atomic_load_n(&g_threads[idx].state,__ATOMIC_ACQUIRE)!=TH_DONE){CHECK(lift_wait_clock_ns(0)<until);me1_yield();}
  CHECK(g_threads[idx].detached);native_reap_detached();
 }
 for(unsigned r=0;r<24;r++)double_join_round(r);
 puts("NATIVE_DOUBLE_JOIN_REUSE_PASS");
 unsigned long long before_sleep=lift_native_sleeps;
 for(unsigned i=0;i<32;i++){lift_hle_enter();me1_yield();lift_hle_leave();}
 CHECK(lift_native_sleeps>before_sleep); /* HLE entry must not erase persistent-yield streaks. */
 CHECK(lift_native_yields>0 && lift_native_sleeps>0);
 CHECK(!me1_thread_count());CHECK(!call("scePthreadAttrDestroy",attr,0,0,0,0));
 CHECK(!munmap(guest,LIFT_GUEST_SIZE));puts("NATIVE_LAUNCH_FS_CONTEXT_NESTED_CALLBACK_JOIN64_PASS");return 0;
}
