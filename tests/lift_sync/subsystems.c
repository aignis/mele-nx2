/* SPDX-License-Identifier: MIT */
#define _GNU_SOURCE
#include "lift_sync.h"
#include "lift_guest_arena.h"
#include "lift_pm4_queue.h"
#include "lift_render_job.h"
#include <sys/mman.h>
#include <stdatomic.h>
#include <string.h>
#include <stdio.h>
#include <sched.h>
#define CHECK(x) do { if(!(x)) { fprintf(stderr,"FAIL line%d: %s\n",__LINE__,#x); abort(); } } while(0)
uint8_t *guest;
unsigned long long lift_tier2_counts[7];
extern uint64_t lift_fast_heap_calloc(uint8_t*,uint64_t,uint64_t,uint64_t);
extern uint64_t lift_fast_heap_realloc(uint8_t*,uint64_t,uint64_t,uint64_t);
extern int lift_heap_dispatch(const char*,const uint64_t*,uint64_t*);
extern uint64_t lift_fast_heap_malloc(uint8_t*,uint64_t,uint64_t,uint64_t);
extern uint64_t lift_fast_heap_free(uint8_t*,uint64_t,uint64_t,uint64_t);
extern int lift_equeue_dispatch(const char*,const uint64_t*,uint64_t*);
extern int lift_videoout_dispatch(const char*,const uint64_t*,uint64_t*);
extern int lift_videoout_port_ok(int32_t);
static atomic_uint yields,executed,sink_count,hook;
static atomic_ullong spans_seen;
static int nested_sink;
static uint64_t eq;
static uint64_t get64(uint64_t p){uint64_t x;memcpy(&x,guest+p,8);return x;}
static void put64(uint64_t p,uint64_t v){memcpy(guest+p,&v,8);}
static void put32(uint64_t p,uint32_t v){memcpy(guest+p,&v,4);}
static uint64_t call(const char *n,uint64_t d,uint64_t s,uint64_t x,uint64_t c,uint64_t r8){
 uint64_t a[38]={0},out=~0ull;a[5]=d;a[4]=s;a[3]=x;a[2]=c;a[10]=r8;
 CHECK(lift_videoout_dispatch(n,a,&out)||lift_equeue_dispatch(n,a,&out));return out;
}
extern uint64_t lift_heap_top(void);
uint64_t me1_heap_top(void){uint64_t p=lift_heap_top();return p ? p : 0x10001000;}
uint64_t hle_dispatch(const char*n,const uint64_t*a){(void)n;(void)a;abort();}
int me1_has_runnable_other(void){return 1;}
void me1_yield(void){
 lift_sync_assert_unlocked();atomic_fetch_add(&yields,1);
 unsigned h=atomic_exchange(&hook,0);
 if(h==1 || h==2) {
  if(h==2) CHECK(!lift_pm4_enqueue(0x22000,2)); /* enqueue while pump owner is suspended */
  __atomic_store_n((uint32_t*)(guest+0x21000),0,__ATOMIC_RELEASE);
 } else if(h==3) {
  CHECK(!call("sceKernelDeleteEqueue",eq,0,0,0,0));
  CHECK(!call("sceKernelCreateEqueue",0x1000,0x1100,0,0,0));CHECK(get64(0x1000)==eq);
 } else if(h==4) CHECK(!call("sceKernelTriggerUserEvent",eq,42,99,0,0));
 lift_pm4_resume();sched_yield();
}
int me1_gnm_dispatch(const char*n,const uint64_t*a,uint64_t*out){
 (void)n;(void)a;lift_sync_assert_unlocked();CHECK(lift_videoout_port_ok(1));
 lift_pm4_resume();*out=0;return 1;
}
void lift_pm4_execute_packet(uint64_t p,uint64_t n){
 (void)p;(void)n;lift_sync_assert_unlocked();CHECK(lift_videoout_port_ok(1));atomic_fetch_add(&executed,1);
}
static void sink(const LiftRenderJob *j,void*unused){
 (void)unused;lift_sync_assert_unlocked();atomic_fetch_add(&sink_count,1);atomic_fetch_add(&spans_seen,j->span_count);
 CHECK(j->span_count<=256);if(j->buffer_index>=0) CHECK(j->buffer_addr==0x40000000ull+4096u*(unsigned)j->buffer_index);
 if(nested_sink==1) {
  nested_sink=2;CHECK(j->span_count==1);LiftRenderSpan saved=j->spans[0];
  lift_render_note_pm4(0x33000,7);lift_render_flip_at(-1,0,0);
  CHECK(j->spans[0].addr==saved.addr && j->spans[0].dwords==saved.dwords);
 }
}
#define NTHREADS 3
#define LOOPS 300
static void *stress(void *opaque){
 unsigned id=(unsigned)(uintptr_t)opaque;
 for(unsigned i=0;i<LOOPS;i++){
  uint64_t size=32+(i%17)*16,p=lift_fast_heap_malloc(guest,size,0,0);CHECK(p && p!=UINT64_MAX);
  memset(guest+p,(int)(id+1),(size_t)size);
  CHECK(!lift_pm4_enqueue(0x22000,2));
  CHECK(!call("sceVideoOutSubmitFlip",1,i%2,0,i,0));
  CHECK(!call("sceKernelTriggerUserEvent",eq,42,i,0,0));
  CHECK(!call("sceKernelWaitEqueue",eq,0x5000+id*0x1000,1,0x5040+id*0x1000,0x1800));
  for(unsigned k=0;k<size;k++)CHECK(guest[p+k]==id+1);
  uint64_t q=lift_fast_heap_calloc(guest,2,size,0);CHECK(q && q!=UINT64_MAX);
  for(unsigned k=0;k<2*size;k++)CHECK(!guest[q+k]);
  q=lift_fast_heap_realloc(guest,q,4*size,0);CHECK(q && q!=UINT64_MAX);
  CHECK(lift_heap_top()>q);
  CHECK(!lift_fast_heap_free(guest,q,0,0));
  CHECK(!lift_fast_heap_free(guest,p,0,0));
 }
 return NULL;
}
int main(void){
 guest=mmap(NULL,LIFT_GUEST_SIZE,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);CHECK(guest!=MAP_FAILED);
 CHECK(call("sceVideoOutOpen",0,0,0,0,0)==1);
 put32(0x1210,1080);put32(0x120c,1920);put32(0x1214,1920);put64(0x1300,0x40000000);put64(0x1308,0x40001000);
 CHECK(!call("sceVideoOutRegisterBuffers",1,0,0x1300,2,0x1200));
 strcpy((char*)guest+0x1100,"lock-contract");CHECK(!call("sceKernelCreateEqueue",0x1000,0x1100,0,0,0));eq=get64(0x1000);
 CHECK(!call("sceKernelAddUserEvent",eq,42,0,0,0));
 atomic_store(&hook,4);CHECK(!call("sceKernelWaitEqueue",eq,0x5000,1,0x5040,0));
 CHECK(get64(0x5018)==99);
 CHECK(!call("sceVideoOutWaitVblank",1,0,0,0,0));
 lift_render_set_guest(guest,LIFT_GUEST_SIZE);lift_render_set_sink(sink,NULL);
 lift_render_note_pm4(0x32000,3);nested_sink=1;lift_render_flip_at(-1,0,0);CHECK(nested_sink==2);nested_sink=0;
 put32(0x22000,0xc0001000);put32(0x22004,0);
 put32(0x20000,0xc0053c00);put32(0x20004,0x13);put32(0x20008,0x21000);put32(0x2000c,0);put32(0x20010,0);put32(0x20014,~0u);put32(0x20018,10);put32(0x2001c,0xc0001000);put32(0x20020,0);
 put32(0x21000,1);atomic_store(&hook,2);CHECK(!lift_pm4_enqueue(0x20000,9));CHECK(atomic_load(&executed)==2);
 lift_render_flip_at(-1,0,0);
 uint64_t before=lift_render_flips(),span0=atomic_load(&spans_seen),drop0=lift_render_dropped_spans();
 pthread_t threads[NTHREADS];for(unsigned i=0;i<NTHREADS;i++)CHECK(!pthread_create(&threads[i],NULL,stress,(void*)(uintptr_t)i));
 for(unsigned i=0;i<NTHREADS;i++)CHECK(!pthread_join(threads[i],NULL));
 lift_render_flip_at(-1,0,0);CHECK(lift_render_flips()==before+NTHREADS*LOOPS+1);
 CHECK(atomic_load(&executed)==2+NTHREADS*LOOPS);
 CHECK(atomic_load(&spans_seen)-span0+lift_render_dropped_spans()-drop0==NTHREADS*LOOPS);
 CHECK(!call("sceKernelDeleteUserEvent",eq,42,0,0,0));
 atomic_store(&hook,3);CHECK(call("sceKernelWaitEqueue",eq,0x5000,1,0x5040,0)==0x80020009u);
 CHECK(!call("sceKernelDeleteEqueue",eq,0,0,0,0));
 CHECK(!call("sceVideoOutClose",1,0,0,0,0));
 CHECK(!munmap(guest,LIFT_GUEST_SIZE));
 printf("SUBSYSTEM_LOCKS threads=%u loops=%u PM4=%u sinks=%u yields=%u PASS\n",NTHREADS,LOOPS,atomic_load(&executed),atomic_load(&sink_count),atomic_load(&yields));return 0;
}
