#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <pthread.h>
#include "guest_context.h"
extern uint64_t call_guest_thread(void*,uint64_t,uint64_t,uint64_t,uint64_t);
extern void test_guest(void);
static _Thread_local LiftGuestContext a,b;
static _Thread_local unsigned step,in_fiber;
static _Thread_local LiftGuestContext fiber_cpu;
static _Thread_local uint64_t main_ctx[80] __attribute__((aligned(16))),fiber_ctx[80] __attribute__((aligned(16)));
static _Thread_local unsigned char fiber_stack[65536] __attribute__((aligned(16)));
extern void ctx_switch(void*,void*);
static void fiber_entry(void);

static _Thread_local unsigned char arena[4096];
static _Thread_local unsigned count;
void host_shim_hit(void *x,void *y,void *frame) {
 (void)x;(void)y;(void)frame;
 if(in_fiber){count++;return;}
 if(step==3){
  lift_guest_context_activate(&fiber_cpu);ctx_switch(main_ctx,fiber_ctx);
 }else if(step==0)lift_guest_context_activate(&b);
 else if(step==1)lift_guest_context_activate(NULL);
 else lift_guest_context_activate(&a);
 step++;count++;
 __asm__ volatile("mov x18,#0xdead":::"x18");
}
void me1_dispatch_external_c(void*a,void*b,void*c){host_shim_hit(a,b,c);}
static void fiber_entry(void) {
 in_fiber=1;
 if(call_guest_thread(test_guest,(uint64_t)arena,3072,0,0)!=789)abort();
 in_fiber=0;lift_guest_context_activate(&a);ctx_switch(fiber_ctx,main_ctx);abort();
}
static void *worker(void *opaque) {
 (void)opaque;lift_guest_context_reset(&a);lift_guest_context_reset(&b);
 lift_guest_context_reset(&fiber_cpu);fiber_cpu.mxcsr=789;
 fiber_ctx[11]=(uint64_t)fiber_entry;fiber_ctx[12]=(uint64_t)(fiber_stack+sizeof fiber_stack);
 a.mxcsr=123;b.mxcsr=456;lift_guest_context_activate(&a);
 for(unsigned i=0;i<4;i++) {
  uint64_t v=call_guest_thread(test_guest,(uint64_t)arena,2048,0,0);
  unsigned want=i==0?456:i==1?0x1f80:123;
  if(v!=want)abort();
 }
 if(count!=5 || step!=4)abort();
 return NULL;
}
int main(void){pthread_t t[4];for(int i=0;i<4;i++)if(pthread_create(t+i,0,worker,0))abort();for(int i=0;i<4;i++)pthread_join(t[i],0);puts("CONTEXT_PASS rebind=4 NULL=4 threads=4 crossings=20 fibers=4 yields=4");}
