#define _GNU_SOURCE
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include "heap_abi.h"
uint8_t *guest;
unsigned long long lift_tier2_counts[7];
uint64_t me1_heap_top(void){return 0x10001000;}
extern int lift_heap_dispatch(const char*,const uint64_t*,uint64_t*);
extern uint64_t lift_fast_heap_malloc(uint8_t*,uint64_t,uint64_t,uint64_t);
extern uint64_t lift_fast_heap_free(uint8_t*,uint64_t,uint64_t,uint64_t);
extern uint64_t lift_fast_heap_realloc(uint8_t*,uint64_t,uint64_t,uint64_t);
extern uint64_t lift_fast_heap_calloc(uint8_t*,uint64_t,uint64_t,uint64_t);
extern int lift_heap_stats_on;
extern void t1964_cut(const char *);
static uint64_t dispatch(const char*n,uint64_t p,uint64_t z){uint64_t a[8]={0},r;a[5]=p;a[4]=z;a[7]=0x1000;assert(lift_heap_dispatch(n,a,&r));return r;}
int main(void){
 guest=mmap(0,0x140000000ull,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);assert(guest!=MAP_FAILED);
 *(uint64_t*)(guest+0x1000)=0x123456;__asm__ volatile("mov x26,%0"::"r"(0x1000ull):"x26");
 t1964_cut("entry");uint64_t p=dispatch("malloc",64,0);assert(p);t1964_cut("malloc");
 uint64_t guard=lift_fast_heap_malloc(guest,64,0,0);assert(guard!=UINT64_MAX&&guard);memset(guest+p,0x57,64);
 uint64_t q=lift_fast_heap_realloc(guest,p,4096,0);assert(q&&q!=UINT64_MAX&&q!=p);for(int i=0;i<64;i++)assert(guest[q+i]==0x57);t1964_cut("moved");
 assert(lift_fast_heap_realloc(guest,q,32,0)==q);t1964_cut("shrink");
 assert(!lift_fast_heap_realloc(guest,q,0x140000000ull,0));t1964_cut("failed_preserved");
 assert(!lift_fast_heap_free(guest,q,0,0));dispatch("free",guard,0);t1964_cut("freed");
 dispatch("free",q,0);t1964_cut("bad_free");
 uint64_t c=lift_fast_heap_calloc(guest,8,16,0);assert(c&&c!=UINT64_MAX);for(int i=0;i<128;i++)assert(!guest[c+i]);t1964_cut("calloc");assert(lift_fast_heap_realloc(guest,c,0,0)==c);t1964_cut("zero_size_keeps_block");assert(!lift_fast_heap_free(guest,c,0,0));
 *(uint64_t*)(guest+0x1000)=0x164a28b;*(uint64_t*)(guest+0x1010)=0xabcdef;uint64_t w=dispatch("malloc",77,0);assert(w);t1964_cut("checked_wrapper_parent");dispatch("free",w,0);
 uint64_t big=dispatch("malloc",0x40000000ull,0);assert(big);guest[big]=0x57;guest[big+0x3fffffff]=0x78;assert(guest[big]==0x57);dispatch("free",big,0);t1964_cut("final");assert(!lift_heap_stats_on);puts("PASS_T1964_REAL_PROVIDER_FAST_AND_HLE");return 0;
}
