#pragma once
#include <stdint.h>
#include <string.h>
#ifdef T1087_COVERAGE
void check_read(uint64_t,unsigned);
void check_write(uint64_t,unsigned);
void trace_cpp_write(uint64_t,unsigned,uint64_t);
#define CHECK_R(a,n) check_read(a,n)
#define CHECK_W(a,n) check_write(a,n)
#define TRACE_W(a,n,v) trace_cpp_write(a,n,v)
#else
#define CHECK_R(a,n) ((void)0)
#define CHECK_W(a,n) ((void)0)
#define TRACE_W(a,n,v) ((void)0)
#endif
/* Guest accesses retain acquire loads and release stores, including unaligned
 * accesses. Conservative DMB fallback matches the original cross-granule path.
 * Volatile asm prevents folding, widening or eliminating consumed accesses. */
static inline uint64_t rd(unsigned char *m,uint64_t a,unsigned n){
 CHECK_R(a,n); uint64_t v=0; void *p=m+a;
 switch(n){
 case 1: asm volatile("ldrb %w0,[%1]\ndmb ishld":"=r"(v):"r"(p):"memory");break;
 case 2: asm volatile("ldrh %w0,[%1]\ndmb ishld":"=r"(v):"r"(p):"memory");break;
 case 4: asm volatile("ldr %w0,[%1]\ndmb ishld":"=r"(v):"r"(p):"memory");break;
 case 8: asm volatile("ldr %0,[%1]\ndmb ishld":"=r"(v):"r"(p):"memory");break;
 default: __builtin_trap();
 } return v;
}
static inline void wr(unsigned char *m,uint64_t a,unsigned n,uint64_t v){
 CHECK_W(a,n);TRACE_W(a,n,v);void *p=m+a;
 switch(n){
 case 2:asm volatile("dmb ish\nstrh %w0,[%1]"::"r"(v),"r"(p):"memory");break;
 case 4:asm volatile("dmb ish\nstr %w0,[%1]"::"r"(v),"r"(p):"memory");break;
 default:__builtin_trap();
 }
}
extern "C" uint64_t lift_cpp_core_605120(uint64_t*,unsigned char*,unsigned char*);
extern "C" void arm_core(uint64_t*,unsigned char*);

#ifdef T1087_COVERAGE
extern uint64_t coverage[186];
#define COVER(i) (++coverage[i])
#else
#define COVER(i) ((void)0)
#endif
