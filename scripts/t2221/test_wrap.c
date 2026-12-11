#include "lift_runtime_trace.h"
#include <switch.h>
#include <assert.h>
static unsigned created,before,after,closed;
static Result create_rc,close_rc;
static void *wanted_arg,*wanted_stack;
static ThreadFunc wanted_entry;
uint64_t lift_rt_native_created(uint64_t h,uint64_t t,uint64_t e){assert(h==81 && t==7001 && e==(uintptr_t)wanted_entry);return ++created;}
void lift_rt_native_before_close(uint64_t h){assert(h==81);++before;}
void lift_rt_native_after_close(uint64_t h,int rc){assert(h==81 && (Result)rc==close_rc);++after;}
void lift_rt_emit(uint64_t k,uint64_t i,uint64_t g,uint64_t o,uint64_t v){(void)k;(void)i;(void)g;(void)o;(void)v;assert(0);}
Result svcGetThreadId(u64 *t,uint32_t h){assert(h==81);*t=7001;return 0;}
Result __real_threadCreate(Thread *t,ThreadFunc e,void *a,void *s,size_t n,int p,int c){assert(e==wanted_entry && a==wanted_arg && s==wanted_stack && n==16384 && p==44 && c==2);t->handle=81;return create_rc;}
Result __real_threadClose(Thread *t){assert(t->handle==81);++closed;return close_rc;}
Result __wrap_threadCreate(Thread*,ThreadFunc,void*,void*,size_t,int,int);
Result __wrap_threadClose(Thread*);
static void entry(void *p){(void)p;}
int main(void){
 Thread t={0};wanted_entry=entry;wanted_arg=&t;wanted_stack=&created;
 create_rc=17;assert(__wrap_threadCreate(&t,entry,&t,&created,16384,44,2)==17 && !created);
 create_rc=0;assert(!__wrap_threadCreate(&t,entry,&t,&created,16384,44,2) && created==1);
 close_rc=9;assert(__wrap_threadClose(&t)==9);
 close_rc=0;assert(!__wrap_threadClose(&t));
 assert(before==2 && after==2 && closed==2);
}
