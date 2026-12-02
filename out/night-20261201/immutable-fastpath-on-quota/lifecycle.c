
#include "lift_threads.c"
#include <assert.h>
#include <limits.h>
struct Capture { uint64_t x[31], nzcv, fpcr, fpsr; unsigned char q[32][16]; } captured;
uint64_t expected_lr,test_context[128];
unsigned lift_fast_diag_block;extern int recomp_sample_enabled;
static _Thread_local unsigned diag_calls;
extern void cache_call(uint64_t),cache_jump(uint64_t);
uint64_t lift_diag_block(uint64_t x){diag_calls++;lift_quota_tick();return x;}
void recomp_note_target(uint64_t x,unsigned long n){(void)x;(void)n;}
void _recomp_dispatch_external(void){abort();}
/* Unreached guest launch/context switch boundary: fail rather than simulate success. */
void ctx_switch(ThreadCtx *a,ThreadCtx *b){(void)a;(void)b;abort();}
uint64_t call_guest_thread(uint64_t a,uint64_t b,uint64_t c,uint64_t d,uint64_t e){abort();}
void pf_event(unsigned k,uint64_t f,uintptr_t s){(void)k;(void)f;(void)s;}
void lift_2c0_bind(const char *n,int g){(void)n;(void)g;}
static pthread_mutex_t fixture_lock=PTHREAD_MUTEX_INITIALIZER;
static void baseline_latch(void){
 pthread_mutex_lock(&fixture_lock);
 assert(lift_preemptive_mode==1);
 lift_quota_left=2;cache_call(0x20); /* populate; may be cold */
 lift_quota_left=4096;unsigned start=diag_calls;
 for(unsigned i=0;i<4095;i++)cache_jump(0x20);
 assert(lift_quota_left==1 && diag_calls==start);
 cache_call(0x20);assert(lift_quota_left==1 && diag_calls==start+1);
 lift_quota_left=2;unsigned d=diag_calls;cache_call(0x20);
 assert(lift_quota_left==1 && diag_calls==d);
 for(unsigned i=0;i<32;i++){cache_call(0x20);cache_jump(0x20);}
 assert(lift_quota_left==1 && diag_calls==d+64);
 lift_hle_enter();lift_hle_enter();cache_jump(0x20);lift_hle_leave();lift_hle_leave();
 assert(lift_quota_left==1 && diag_calls==d+65);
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
int main(void){
 native_enabled=1;lift_yield_quota=4096;me1_threads_activate_main();
 assert(lift_preemptive_mode==1 && lift_quota_left==4096);baseline_latch();
 lift_yield_quota=0;me1_threads_activate_main();assert(lift_quota_left==UINT_MAX);baseline_latch();
 /* Publish two reserved runnable slots under the same production lock as the creator. */
 lift_mutex_lock(&thread_lock);g_threads[0].state=TH_RUNNABLE;g_threads[1].state=TH_RUNNABLE;lift_mutex_unlock(&thread_lock);
 pthread_barrier_init(&barrier,NULL,3);pthread_t a,b;pthread_create(&a,NULL,worker,(void*)0);pthread_create(&b,NULL,worker,(void*)1);
 pthread_barrier_wait(&barrier);assert(lift_quota_left==1);pthread_barrier_wait(&barrier);
 pthread_join(a,NULL);pthread_join(b,NULL);pthread_barrier_destroy(&barrier);
 assert(lift_preemptive_mode==1 && lift_quota_left==1);
 puts("PRODUCTION_LIFECYCLE_BASELINE_LATCH_PASS main Q4096/Q0 worker bind/complete nested callbacks two OS threads isolated TLS");
}
