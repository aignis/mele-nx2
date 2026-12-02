#include <assert.h>
#include <string.h>
#include "heap_abi.h"
extern LiftHeap h;
int lift_heap_dispatch(const char*n,const uint64_t*a,uint64_t*r){assert(!strcmp(n,"malloc"));*r=lift_heap_malloc(&h,a[5]);return 1;}
uint64_t lift_fast_heap_malloc(uint8_t*b,uint64_t n,uint64_t c,uint64_t d){(void)b;(void)c;(void)d;return lift_heap_malloc(&h,n);}
uint64_t lift_fast_heap_calloc(uint8_t*b,uint64_t n,uint64_t c,uint64_t d){(void)b;(void)d;return lift_heap_calloc(&h,n,c);}
uint64_t lift_fast_heap_realloc(uint8_t*b,uint64_t p,uint64_t n,uint64_t d){(void)b;(void)d;return lift_heap_realloc(&h,p,n);}
