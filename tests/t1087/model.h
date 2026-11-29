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
static inline uint64_t rd(unsigned char *m,uint64_t a,unsigned n){CHECK_R(a,n);uint64_t v=0;memcpy(&v,m+a,n);return v;}
static inline void wr(unsigned char *m,uint64_t a,unsigned n,uint64_t v){CHECK_W(a,n);TRACE_W(a,n,v);memcpy(m+a,&v,n);}
extern "C" uint64_t cpp_core(uint64_t*,unsigned char*,unsigned char*);
extern "C" void arm_core(uint64_t*,unsigned char*);

#ifdef T1087_COVERAGE
extern uint64_t coverage[186];
#define COVER(i) (++coverage[i])
#else
#define COVER(i) ((void)0)
#endif
