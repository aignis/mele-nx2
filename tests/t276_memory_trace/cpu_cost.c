#include "lift_heap_core.h"
#include <stdint.h>
#include <stdio.h>
#include <time.h>
#include <assert.h>
#include <string.h>
#ifdef TRACE_ON
#include "lift_session.h"
#include "lift_memory_trace.h"
#endif
static unsigned char mem[16*1048576];
static uint64_t now(){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return (uint64_t)t.tv_sec*1000000000ull+t.tv_nsec;}
int main(int argc,char**argv){assert(argc==2);
#ifdef TRACE_ON
assert(lift_session_reserve(argv[1],"00000000000000000000000000000276",1,2));
#endif
LiftHeap h;lift_heap_init(&h,mem,4096,sizeof mem);uint64_t started=now();
for(unsigned i=0;i<128;i++){uint64_t n=64+(i*4096)%32768;uint64_t p=i%8?lift_heap_malloc(&h,n):lift_heap_memalign(&h,4096,n);assert(p);memset(mem+p,0x5a,n);uint64_t q=lift_heap_realloc(&h,p,n+1024);assert(q);for(uint64_t j=0;j<n;j++)assert(mem[q+j]==0x5a);assert(lift_heap_free(&h,q));uint64_t z=lift_heap_calloc(&h,4,64);assert(z);for(unsigned j=0;j<256;j++)assert(mem[z+j]==0);assert(lift_heap_free(&h,z));assert(!lift_heap_check(&h));}
printf("elapsed_ns=%llu contents=1 allocs=%llu\n",(unsigned long long)(now()-started),(unsigned long long)h.n_alloc);
#ifdef TRACE_ON
assert(!lift_memory_trace_error());lift_session_end();
#endif
}
