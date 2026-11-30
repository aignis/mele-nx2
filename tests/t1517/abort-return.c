#include "lift_safe_dispatch.h"
#include <assert.h>
#include <pthread.h>
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
struct State{uint64_t r[16];uint8_t v[32][16];uint64_t flags,fpcr,fpsr;}input,output;
uint64_t before_sp,after_sp,canary,request_target=0x1011;
extern void safe_test_run(void),test_owner(void),test_local(void);
static LiftSafeState state;static _Atomic unsigned closed;
static void returns_badly(void*unused){(void)unused;lift_safe_unbind();}
static void*worker(void*unused){(void)unused;assert(lift_safe_bind(&state,1,returns_badly,0));safe_test_run();abort();}
static int close_resources(void*unused){(void)unused;atomic_fetch_add(&closed,1);return 1;}
int main(void){static const LiftSafeRow rows[]={{0x1000,0x1000,(uintptr_t)test_owner,1,1},{0x1010,0x1000,(uintptr_t)test_local,2,2}};assert(lift_safe_init(&state,rows,2,3));assert(lift_safe_register(&state,0));assert(lift_safe_register(&state,1));assert(lift_safe_arm(&state));assert(lift_safe_bind(&state,0,returns_badly,0));input.r[4]=UINT64_MAX;pthread_t t;assert(!pthread_create(&t,0,worker,0));LiftSafeFrame orphan;unsigned spins=0;while(!lift_safe_orphan_snapshot(&orphan)){assert(++spins<10000000);sched_yield();}assert(orphan.error==LIFT_SAFE_ABORT_RETURNED && orphan.target==0x1011 && orphan.gpr[4]==UINT64_MAX);lift_safe_unbind();assert(atomic_load(&state.unwinding)==1);assert(lift_safe_poll(&state,0)==LIFT_SAFE_PARTIAL);assert(!lift_safe_close_once(&state,close_resources,0));assert(!atomic_load(&closed));puts("PASS returning abort callback parks worker, retains unwind barrier and terminal PARTIAL; no resources closed (test process exits without claiming clean stop)");return 0;}
