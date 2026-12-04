#include <assert.h>
#include <stdatomic.h>
#include <pthread.h>
#include <sched.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include "lift_frame_accounting.h"
#include "lift_heap.c"
static unsigned char memory[1<<20];uint8_t *guest=memory;
static pthread_t main_thread;static _Atomic int phase,collector_allocations;
static _Thread_local int inside_collector;
uint64_t __real_lift_frame_wait_begin_detail(unsigned,uint64_t);
void __real_lift_frame_wait_end(uint64_t);
uint64_t __wrap_lift_frame_wait_begin_detail(unsigned k,uint64_t p){inside_collector++;uint64_t t=__real_lift_frame_wait_begin_detail(k,p);inside_collector--;return t;}
void __wrap_lift_frame_wait_end(uint64_t t){inside_collector++;__real_lift_frame_wait_end(t);inside_collector--;}
void* __real_malloc(size_t);void* __real_calloc(size_t,size_t);void* __real_realloc(void*,size_t);
void* __wrap_malloc(size_t s){if(inside_collector)atomic_fetch_add(&collector_allocations,1);return __real_malloc(s);}
void* __wrap_calloc(size_t n,size_t s){if(inside_collector)atomic_fetch_add(&collector_allocations,1);return __real_calloc(n,s);}
void* __wrap_realloc(void* p,size_t s){if(inside_collector)atomic_fetch_add(&collector_allocations,1);return __real_realloc(p,s);}
static uint64_t clock_ns(void){struct timespec t;assert(!clock_gettime(CLOCK_MONOTONIC,&t));return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
const char* lift_session_build(void){return "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";}
const char* lift_session_run(void){return "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb";}
static char output[1024];int lift_session_path(char* p,size_t n,const char* ignored){(void)ignored;snprintf(p,n,"%s",output);return 1;}
int lift_threads_frame_main(LiftFrameThread* p,int own){if(own&&!pthread_equal(pthread_self(),main_thread))return 0;uint64_t n=clock_ns();memset(p,0,sizeof *p);p->handle=1;p->tid=1;p->generation=1;p->slot=-1;p->frequency=1000000000;p->ticks=n;p->wall_begin=n;p->wall_end=n;if(atomic_load(&phase)==1)atomic_store(&phase,2);return 1;}
int lift_threads_frame_all(LiftFrameThread* p,size_t n){assert(n);return lift_threads_frame_main(p,0);}
int lift_threads_frame_one(uint32_t h,int32_t s,int32_t r,uint64_t g,LiftFrameThread* p){(void)h;(void)s;(void)r;(void)g;return lift_threads_frame_main(p,0);}
static void* worker(void* ignored){(void)ignored;lift_mutex_lock(&g_heap_lock);atomic_store(&phase,1);while(atomic_load(&phase)!=2)sched_yield();struct timespec delay={0,20000000};nanosleep(&delay,NULL);lift_mutex_unlock(&g_heap_lock);return NULL;}
int main(int argc,char** argv){assert(argc==3);snprintf(output,sizeof output,"%s",argv[1]);main_thread=pthread_self();lift_heap_init(&g_heap,memory,4096,sizeof memory);g_ready=1;g_heap_zero=0;int enabled=strcmp(argv[2],"off")!=0;
 if(enabled){lift_frame_begin(99);lift_frame_cut(99,0);} // OFF is default without any explicit begin.
 uint64_t first=lift_fast_heap_malloc(memory,64,0,0);assert(first&&first!=UINT64_MAX);assert(!lift_heap_check(&g_heap));
 pthread_t t;assert(!pthread_create(&t,NULL,worker,NULL));while(atomic_load(&phase)!=1)sched_yield();if(!enabled)atomic_store(&phase,2);
 uint64_t second=lift_fast_heap_malloc(memory,96,0,0);assert(second&&second!=first&&second!=UINT64_MAX);assert(!pthread_join(t,NULL));assert(!lift_heap_check(&g_heap));
 if(enabled){lift_frame_cut(99,1);lift_frame_cut(99,2);lift_frame_cut(99,3);lift_frame_end();}
 assert(!collector_allocations);assert(lift_heap_free(&g_heap,first));assert(lift_heap_free(&g_heap,second));assert(!lift_heap_check(&g_heap));puts("PASS real guest malloc, uncontended and blocked heap mutex, collector OFF/ON, no recursive malloc/calloc/realloc");}
