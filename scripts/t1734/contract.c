#include <assert.h>
#include <pthread.h>
#include <stdio.h>
#include "lift_threads.c"
void lift_2c0_bind(const char *n,int g){(void)n;(void)g;}
int pf_activate(void *c,uint64_t t){(void)c;(void)t;return -2;}
void pf_reset(void *c){(void)c;}
void pf_event(unsigned k,uint64_t f,uintptr_t s){(void)k;(void)f;(void)s;}
extern LiftGuestContext *asm_context(void);
extern unsigned asm_flags(unsigned);
extern void fixture_guest(void);
extern uint64_t call_guest_cb(void*,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t);
static pthread_barrier_t gate;
static _Thread_local unsigned depth;
static _Thread_local unsigned char arena[4096];
static _Thread_local LiftGuestContext *expected;
static _Thread_local unsigned cookie;
static LiftGuestContext *fallback[8], *main_alias[2];
static int rc[2];
void nested_hook(void){
 assert(asm_context()==expected);
 if(depth<2){++depth;call_guest_cb(fixture_guest,(uintptr_t)arena,0,2048-depth*128,0,0,0);--depth;}
 assert(asm_context()==expected);
 assert(asm_flags(cookie)==cookie);
}
static void *worker(void *v){
 unsigned i=(uintptr_t)v;cookie=10+i;fallback[i]=lift_guest_context_current();
 assert(fallback[i]->fpu_cw==0x37f && fallback[i]->mxcsr==0x1f80);
 assert(asm_context()==fallback[i]);
 assert(me1_threads_bind_current(-1)==-1 && me1_threads_bind_current(48)==-1);
 assert(me1_threads_bind_current(47)==-1);g_hle_depth[0]=1;assert(me1_threads_bind_current(i)==-1);g_hle_depth[0]=0;
 assert(me1_threads_bind_current(i)==0);expected=&g_threads[i].cpu;
 assert(lift_guest_context_current()==expected && asm_context()==expected);
 assert(expected->pf==0 && expected->arm_nzcv==0x20000000u);
 assert(me1_threads_bind_current(i)==-1);
 pthread_barrier_wait(&gate);
 for(unsigned k=0;k<2000;k++){
  assert(asm_flags(cookie)==cookie);
  call_guest_cb(fixture_guest,(uintptr_t)arena,0,2048,0,0,0);
  assert(asm_context()==expected && expected->pf==cookie && expected->af==cookie && expected->df==cookie);
 }
 pthread_barrier_wait(&gate);
 me1_threads_complete_current(0);
 assert(asm_context()==fallback[i]);return NULL;
}
static void *contest(void *v){unsigned i=(uintptr_t)v;pthread_barrier_wait(&gate);rc[i]=me1_threads_bind_current(10);pthread_barrier_wait(&gate);if(!rc[i])me1_threads_complete_current(0);return NULL;}
static void *alias_main(void *v){unsigned i=(uintptr_t)v;me1_threads_activate_main();main_alias[i]=asm_context();pthread_barrier_wait(&gate);lift_guest_context_activate(NULL);return NULL;}
static LiftGuestContext shared;
static LiftGuestContext *shared_alias[2];
static void *alias_raw(void *v){unsigned i=(uintptr_t)v;lift_guest_context_activate(&shared);shared_alias[i]=asm_context();pthread_barrier_wait(&gate);if(!i)assert(asm_flags(77)==77);pthread_barrier_wait(&gate);if(i)assert(asm_context()->pf==77 && asm_context()->af==77);pthread_barrier_wait(&gate);lift_guest_context_activate(NULL);return NULL;}
int main(void){
 pthread_t ts[8];pthread_barrier_init(&gate,NULL,8);
 for(unsigned i=0;i<8;i++){lift_guest_context_reset(&g_threads[i].cpu);g_threads[i].state=TH_RUNNABLE;}
 for(unsigned i=0;i<8;i++)assert(!pthread_create(&ts[i],NULL,worker,(void*)(uintptr_t)i));
 for(unsigned i=0;i<8;i++)assert(!pthread_join(ts[i],NULL));
 for(unsigned i=0;i<8;i++)for(unsigned j=0;j<i;j++)assert(fallback[i]!=fallback[j]);
 pthread_barrier_destroy(&gate);pthread_barrier_init(&gate,NULL,2);
 lift_guest_context_reset(&g_threads[10].cpu);g_threads[10].state=TH_RUNNABLE;
 for(unsigned i=0;i<2;i++)pthread_create(&ts[i],NULL,contest,(void*)(uintptr_t)i);
 for(unsigned i=0;i<2;i++)pthread_join(ts[i],NULL);
 assert((rc[0]==0 && rc[1]==-1)||(rc[1]==0 && rc[0]==-1));
 for(unsigned i=0;i<2;i++)pthread_create(&ts[i],NULL,alias_main,(void*)(uintptr_t)i);
 for(unsigned i=0;i<2;i++)pthread_join(ts[i],NULL);
 assert(main_alias[0]==&g_main_cpu && main_alias[0]==main_alias[1]);
 for(unsigned i=0;i<2;i++)pthread_create(&ts[i],NULL,alias_raw,(void*)(uintptr_t)i);
 for(unsigned i=0;i<2;i++)pthread_join(ts[i],NULL);
 assert(shared_alias[0]==&shared && shared_alias[0]==shared_alias[1]);
 puts("PASS 8 owners x 2000 iterations; real context helper, flag stores and nested call_guest_cb; duplicate bind rejected; main/raw sharing accepted (negative exclusivity evidence)");
 return 0;
}
