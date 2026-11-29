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
/* Thor-only T1134. No compiler-native atomics or typed guest lvalues:
 * guest access stays volatile ASM + memory clobber to retain aliasing, width,
 * access order and overlap. Capability is frozen before any test threads.
 * Match original acquire/release sites only. Never remove the three explicit
 * DMB load sites or the baseline C++ stack barriers. Unaligned accesses retain
 * the DMB fallback, including 16-byte/cacheline/page crossing limitations:
 * fences order accesses but do not promise cross-boundary non-tearing.
 * See FEXCore/docs/MemoryModelEmulation.md, FEAT_LRCPC + unaligned fallback.
 */
extern "C" const unsigned t1134_rcpc;
#ifndef T1134_AUDIT_PREFIX
#define T1134_AUDIT_PREFIX "t1134_f_site_"
#endif
#ifdef T1134_EVENTS
void t1134_event(unsigned);
#define EVENT(k) t1134_event(k)
#else
#define EVENT(k) ((void)0)
#endif
#define ACCESS(kind,op) ".global " T1134_AUDIT_PREFIX kind "_%c2_%=\n" T1134_AUDIT_PREFIX kind "_%c2_%=:" op
#define MARK_SITE asm volatile(".global " T1134_AUDIT_PREFIX "%c0_%=\n" T1134_AUDIT_PREFIX "%c0_%=:" :: "i"(Site):"memory")
template<uint64_t Site> static inline __attribute__((always_inline)) uint64_t rd_site(unsigned char *m,uint64_t a,unsigned n){
 MARK_SITE;CHECK_R(a,n);uint64_t v=0;void *p=m+a;
 constexpr bool fixed=Site==0x6051a7||Site==0x6051bf||Site==0x60525d;
 constexpr bool stack=Site==0x60514c||Site==0x605255||Site==0x605262||Site==0x60536b||Site==0x60537b||Site==0x605382;
 if(!fixed&&!stack&&t1134_rcpc&&!(uintptr_t(p)&(n-1))){
  if(n==1){EVENT(0);asm volatile(ACCESS("fast_read","ldaprb %w0,[%1]"):"=r"(v):"r"(p),"i"(Site):"memory");return v;}
  if(n==4){EVENT(0);asm volatile(ACCESS("fast_read","ldapr %w0,[%1]"):"=r"(v):"r"(p),"i"(Site):"memory");return v;}
 }
 EVENT(2);
 switch(n){
 case 1:asm volatile(ACCESS("fallback_read","ldrb %w0,[%1]\ndmb ishld"):"=r"(v):"r"(p),"i"(Site):"memory");break;
 case 2:asm volatile(ACCESS("fallback_read","ldrh %w0,[%1]\ndmb ishld"):"=r"(v):"r"(p),"i"(Site):"memory");break;
 case 4:asm volatile(ACCESS("fallback_read","ldr %w0,[%1]\ndmb ishld"):"=r"(v):"r"(p),"i"(Site):"memory");break;
 case 8:asm volatile(ACCESS("fallback_read","ldr %0,[%1]\ndmb ishld"):"=r"(v):"r"(p),"i"(Site):"memory");break;
 default:__builtin_trap();
 }return v;
}
template<uint64_t Site> static inline __attribute__((always_inline)) void wr_site(unsigned char *m,uint64_t a,unsigned n,uint64_t v){
 MARK_SITE;CHECK_W(a,n);TRACE_W(a,n,v);void *p=m+a;
 if(t1134_rcpc&&!(uintptr_t(p)&(n-1))){
  if(n==2){EVENT(1);asm volatile(ACCESS("fast_write","stlrh %w0,[%1]")::"r"(v),"r"(p),"i"(Site):"memory");return;}
  if(n==4){EVENT(1);asm volatile(ACCESS("fast_write","stlr %w0,[%1]")::"r"(v),"r"(p),"i"(Site):"memory");return;}
 }
 EVENT(3);
 switch(n){
 case 2:asm volatile(ACCESS("fallback_write","dmb ish\nstrh %w0,[%1]")::"r"(v),"r"(p),"i"(Site):"memory");break;
 case 4:asm volatile(ACCESS("fallback_write","dmb ish\nstr %w0,[%1]")::"r"(v),"r"(p),"i"(Site):"memory");break;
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
