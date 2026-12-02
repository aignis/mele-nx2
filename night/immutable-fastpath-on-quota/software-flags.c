
#include "lift_threads.c"
#include <assert.h>
#include <limits.h>
struct Capture { uint64_t x[31], nzcv, fpcr, fpsr; unsigned char q[32][16]; } captured;
uint64_t expected_lr,test_context[128];
unsigned lift_fast_diag_block;extern int recomp_sample_enabled;
static _Thread_local unsigned diag_calls;
extern void cache_call(uint64_t),cache_jump(uint64_t);
uint64_t lift_diag_block(uint64_t x){diag_calls++;lift_quota_tick();return x;}
static unsigned callbacks;
void recomp_note_target(uint64_t x,unsigned long n){assert(n==65536);callbacks++;cache_jump(0x20);(void)x;}
void _recomp_dispatch_external(void){abort();}
/* Unreached guest launch/context switch boundary: fail rather than simulate success. */

uint64_t call_guest_thread(uint64_t a,uint64_t b,uint64_t c,uint64_t d,uint64_t e){abort();}
void pf_event(unsigned k,uint64_t f,uintptr_t s){(void)k;(void)f;(void)s;}
void lift_2c0_bind(const char *n,int g){(void)n;(void)g;}
static pthread_mutex_t fixture_lock=PTHREAD_MUTEX_INITIALIZER;

extern unsigned long recomp_lookup_calls;
extern void _fn_0x20(void);
static void inspect(void){
 assert(captured.x[0]==0x20);
 for(unsigned i=1;i<30;i++)if(i!=16)assert(captured.x[i]==i*101u);
 assert(captured.x[16]==(uintptr_t)_fn_0x20 && captured.x[30]==expected_lr);
 assert(captured.nzcv==0xa0000000 && captured.fpcr==0x400000 && captured.fpsr==0x10);
 for(unsigned q=0;q<32;q++)for(unsigned b=0;b<16;b++)assert(captured.q[q][b]==q+1);
}
static void inspect_slow(void){
 for(unsigned i=8;i<30;i++)if(i!=16 && i!=17)assert(captured.x[i]==i*101u);
 assert(captured.nzcv==0xa0000000 && captured.fpcr==0x400000 && captured.fpsr==0x10);
 for(unsigned q=0;q<32;q++)for(unsigned b=0;b<16;b++)assert(captured.q[q][b]==q+1);
}

extern uint64_t recomp_indirect_cache[];
static unsigned forced;
static void force_miss(uint64_t k){uint64_t *e=recomp_indirect_cache+((k^(k>>12))&4095)*4; switch(forced++%3){case 0:e[0]=0;e[1]=0;e[2]=0;break;case 1:e[2]=1;break;default:e[0]=k;e[1]=0;e[2]=2;}}
#define cache_call(k) (force_miss(k),cache_call(k))
#define cache_jump(k) (force_miss(k),cache_jump(k))
static void baseline_latch(void){
 pthread_mutex_lock(&fixture_lock);
 assert(lift_preemptive_mode==1);
 const unsigned values[]={0,1,2,4096,UINT_MAX};
 lift_quota_left=2;cache_call(0x20); /* populate */
 for(unsigned i=0;i<5;i++){
  lift_quota_left=values[i];lift_quota_tick();assert(lift_quota_left==values[i]);
  unsigned d=diag_calls;uint64_t saved[128];memcpy(saved,test_context,sizeof saved);
  for(unsigned j=0;j<16;j++){cache_call(0x20);inspect();cache_jump(0x20);inspect();}
  assert(lift_quota_left==values[i] && diag_calls==d && !memcmp(saved,test_context,sizeof saved));
  lift_hle_enter();lift_hle_enter();cache_jump(0x20);inspect();lift_hle_leave();lift_hle_leave();
  assert(lift_quota_left==values[i] && diag_calls==d && !memcmp(saved,test_context,sizeof saved));
  lift_fast_diag_block=1;cache_call(0x20);inspect_slow();lift_fast_diag_block=0;
  assert(diag_calls==d+1 && lift_quota_left==values[i]);
  recomp_sample_enabled=1;cache_jump(0x20);inspect_slow();recomp_sample_enabled=0;
  assert(diag_calls==d+2 && lift_quota_left==values[i]);
 }
 pthread_mutex_unlock(&fixture_lock);
}
static pthread_barrier_t barrier;
static void *worker(void *arg){
 int idx=(int)(uintptr_t)arg;assert(lift_preemptive_mode==0 && lift_quota_left==UINT_MAX);
 assert(me1_threads_bind_current(idx)==0);assert(lift_preemptive_mode==1 && lift_quota_left==UINT_MAX);
 pthread_barrier_wait(&barrier);baseline_latch();pthread_barrier_wait(&barrier);
 me1_threads_complete_current(0x1234);assert(!lift_preemptive_mode && lift_quota_left==UINT_MAX && g_current_idx==-1);
 assert(g_threads[idx].state==TH_DONE && g_threads[idx].result==0x1234);
 return NULL;
}
static volatile int cooperative_ran;
static void cooperative_peer(void){cooperative_ran=1;g_threads[0].state=TH_DONE;me1_yield();abort();}
int main(void){
 native_enabled=1;lift_yield_quota=4096;me1_threads_activate_main();
 assert(lift_preemptive_mode==1 && lift_quota_left==4096);baseline_latch();
 lift_yield_quota=0;me1_threads_activate_main();assert(lift_quota_left==UINT_MAX);baseline_latch();
 /* Publish two reserved runnable slots under the same production lock as the creator. */
 lift_mutex_lock(&thread_lock);g_threads[0].state=TH_RUNNABLE;g_threads[1].state=TH_RUNNABLE;lift_mutex_unlock(&thread_lock);
 pthread_barrier_init(&barrier,NULL,3);pthread_t a,b;pthread_create(&a,NULL,worker,(void*)0);pthread_create(&b,NULL,worker,(void*)1);
 pthread_barrier_wait(&barrier);assert(lift_quota_left==UINT_MAX);pthread_barrier_wait(&barrier);
 pthread_join(a,NULL);pthread_join(b,NULL);pthread_barrier_destroy(&barrier);
 assert(lift_preemptive_mode==1 && lift_quota_left==UINT_MAX);

 recomp_lookup_calls=65535;recomp_sample_enabled=1;unsigned olddiag=diag_calls;unsigned qsave=lift_quota_left;cache_call(0x20);recomp_sample_enabled=0;assert(callbacks==1 && recomp_lookup_calls==65537 && diag_calls==olddiag+2 && lift_quota_left==qsave);
 /* Actual cooperative helper; scheduler entry is trapped, so guards must prevent yield. */
 lift_preemptive_mode=0;g_started=0;lift_yield_quota=4096;
 for(unsigned q=0;q<3;q++){lift_quota_left=q;cache_call(0x20);assert(lift_quota_left==(q>1?q-1:4096));}
 g_started=1;lift_quota_left=0;lift_hle_enter();unsigned long long skipped=lift_quota_skipped_hle;
 cache_jump(0x20);assert(lift_quota_left==4096 && lift_quota_skipped_hle==skipped+1);lift_hle_leave();
 /* All worker slots DONE: no other runnable context. */
 lift_quota_left=1;cache_call(0x20);assert(lift_quota_left==4096);
 lift_yield_quota=0;lift_quota_left=0;cache_jump(0x20);assert(lift_quota_left==UINT_MAX);
 lift_yield_quota=4096;lift_quota_left=1;g_current_idx=-1;g_main_state=TH_RUNNING;g_threads[0].state=TH_RUNNABLE;memset(&g_threads[0].ctx,0,sizeof(ThreadCtx));g_threads[0].ctx.sp=(uintptr_t)(g_threads[0].host_stack+HOST_STACK_SIZE);g_threads[0].ctx.gpr[11]=(uintptr_t)cooperative_peer;unsigned long long yields=lift_quota_yields;cache_call(0x20);assert(cooperative_ran && lift_quota_yields==yields+1 && g_current_idx==-1 && lift_quota_left==4096);
 puts("COOPERATIVE_REAL_HELPER_GUARDS_PASS no-start/HLE/no-runnable/disabled");
 puts("NATIVE_LIMITS_ABI_GATES_LIFECYCLE_PASS main Q4096/Q0 worker bind/complete nested callbacks two OS threads isolated TLS");
}
