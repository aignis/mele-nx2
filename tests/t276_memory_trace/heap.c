#include "lift_memory_trace.h"
#include "lift_session.h"
#include "lift_heap_core.h"
#include <assert.h>
#include <stdint.h>
#include <stdlib.h>
static uint8_t arena[1048576];
int main(int c,char**v){assert(c==2);assert(lift_session_reserve(v[1],"00000000000000000000000000000276",1,2));LiftHeap h;lift_heap_init(&h,arena,4096,sizeof arena);uint64_t a=lift_heap_malloc(&h,128),b=lift_heap_memalign(&h,4096,256);assert(a&&b&&!(b&4095));a=lift_heap_realloc(&h,a,1024);assert(a);uint64_t z=lift_heap_calloc(&h,32,64);assert(z&&arena[z]==0);assert(!lift_heap_malloc(&h,2*1048576));assert(lift_heap_free(&h,a));assert(lift_heap_free(&h,b));assert(lift_heap_free(&h,z));assert(!lift_heap_check(&h)&&!lift_memory_current()&&!lift_memory_trace_error());lift_session_end();}
