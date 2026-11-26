#include "lift_memory_trace.h"
#include <stddef.h>
#include <stdint.h>
#include <errno.h>
#include <stdlib.h>
extern void* __real_malloc(size_t);extern void* __real_calloc(size_t,size_t);extern void* __real_realloc(void*,size_t);
extern void* __real_memalign(size_t,size_t);extern void* __real_aligned_alloc(size_t,size_t);
extern size_t malloc_usable_size(void*) __attribute__((weak));
static LiftMemoryAttempt begin_ex(const char* name,size_t n,unsigned known){
 if(!lift_memory_ready()||lift_memory_recording()){lift_memory_unobserved(n);return (LiftMemoryAttempt){0,0};}
 return lift_memory_begin_ex(name,n,known,0,0,-1,0,0,"host_budget_unknown",0);
}
static LiftMemoryAttempt begin(const char* name,size_t n){return begin_ex(name,n,1);}
static void* end(LiftMemoryAttempt a,const char* name,void*p,int empty_ok){
 int saved=errno;if(a.id){lift_memory_note("host_return_pointer_errno",(uintptr_t)p,(uint64_t)(unsigned)saved,empty_ok,0,0,0);uint64_t actual=p&&malloc_usable_size?malloc_usable_size(p):0;lift_memory_end(a,name,p||empty_ok?0:-1,actual,p&&malloc_usable_size,-1,0,0,"host_budget_unknown",0);}errno=saved;return p;
}
void* __wrap_malloc(size_t n){LiftMemoryAttempt a=begin("host.malloc",n);if(a.id)lift_memory_note("host_caller",n,0,0,0,0,(uintptr_t)__builtin_return_address(0));return end(a,"host.malloc",__real_malloc(n),n==0);}
void* __wrap_calloc(size_t n,size_t z){size_t total=z&&n>SIZE_MAX/z?SIZE_MAX:n*z;LiftMemoryAttempt a=begin_ex("host.calloc",total,!(z&&n>SIZE_MAX/z));if(a.id)lift_memory_note("host_caller",n,0,0,0,0,(uintptr_t)__builtin_return_address(0));return end(a,"host.calloc",__real_calloc(n,z),total==0);}
void* __wrap_realloc(void*p,size_t n){LiftMemoryAttempt a=begin("host.realloc",n);if(a.id)lift_memory_note("host_caller",n,0,0,0,0,(uintptr_t)__builtin_return_address(0));return end(a,"host.realloc",__real_realloc(p,n),n==0);}
void* __wrap_memalign(size_t align,size_t n){LiftMemoryAttempt a=begin("host.memalign",n);if(a.id)lift_memory_note("host_caller",n,0,0,0,0,(uintptr_t)__builtin_return_address(0));return end(a,"host.memalign",__real_memalign(align,n),n==0);}
void* __wrap_aligned_alloc(size_t align,size_t n){LiftMemoryAttempt a=begin("host.aligned_alloc",n);if(a.id)lift_memory_note("host_caller",n,0,0,0,0,(uintptr_t)__builtin_return_address(0));return end(a,"host.aligned_alloc",__real_aligned_alloc(align,n),n==0);}
#ifdef __SWITCH__
struct _reent;
extern void* __real__malloc_r(struct _reent*,size_t);extern void* __real__calloc_r(struct _reent*,size_t,size_t);
extern void* __real__realloc_r(struct _reent*,void*,size_t);extern void* __real__memalign_r(struct _reent*,size_t,size_t);
void* __wrap__malloc_r(struct _reent*r,size_t n){LiftMemoryAttempt a=begin("host._malloc_r",n);if(a.id)lift_memory_note("host_caller",n,0,0,0,0,(uintptr_t)__builtin_return_address(0));return end(a,"host._malloc_r",__real__malloc_r(r,n),n==0);}
void* __wrap__calloc_r(struct _reent*r,size_t n,size_t z){size_t total=z&&n>SIZE_MAX/z?SIZE_MAX:n*z;LiftMemoryAttempt a=begin_ex("host._calloc_r",total,!(z&&n>SIZE_MAX/z));if(a.id)lift_memory_note("host_caller",n,0,0,0,0,(uintptr_t)__builtin_return_address(0));return end(a,"host._calloc_r",__real__calloc_r(r,n,z),total==0);}
void* __wrap__realloc_r(struct _reent*r,void*p,size_t n){LiftMemoryAttempt a=begin("host._realloc_r",n);if(a.id)lift_memory_note("host_caller",n,0,0,0,0,(uintptr_t)__builtin_return_address(0));return end(a,"host._realloc_r",__real__realloc_r(r,p,n),n==0);}
void* __wrap__memalign_r(struct _reent*r,size_t align,size_t n){LiftMemoryAttempt a=begin("host._memalign_r",n);if(a.id)lift_memory_note("host_caller",n,0,0,0,0,(uintptr_t)__builtin_return_address(0));return end(a,"host._memalign_r",__real__memalign_r(r,align,n),n==0);}
#endif
