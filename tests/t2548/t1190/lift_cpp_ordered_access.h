#pragma once
#include <stdint.h>
/* Published once before guest threads. 0=DMB reference,1=baseline LDAR/STLR,
 * 2=LDAPR only with a verified platform capability, otherwise LDAR/STLR.
 * Ordinary guest arena only; no native typed/atomic lvalues or restrict.
 * Fixed DMB and six stack sites always retain their existing access sequence.
 * Unaligned fallback orders accesses but does not guarantee non-tearing.
 */
#ifdef __cplusplus
extern "C" {
#endif
extern unsigned lift_cpp_access_mode;
extern const unsigned lift_cpp_rcpc_available;
#ifdef __cplusplus
}
#include "lift_cpp_core_model.h"
#ifndef LIFT_CPP_SITE_EVENT
#define LIFT_CPP_SITE_EVENT(k) ((void)0)
#endif
template<uint64_t Site> static inline __attribute__((always_inline)) uint64_t rd_site(unsigned char*m,uint64_t a,unsigned n){
 constexpr bool fixed=Site==0x6051a7||Site==0x6051bf||Site==0x60525d;
 constexpr bool stack=Site==0x60514c||Site==0x605255||Site==0x605262||Site==0x60536b||Site==0x60537b||Site==0x605382;
 if(!fixed&&!stack&&lift_cpp_access_mode&&!(uintptr_t(m+a)&(n-1))){
  CHECK_R(a,n);uint64_t v;void*p=m+a;LIFT_CPP_SITE_EVENT(0);
  if(n==1){
   if(lift_cpp_access_mode==2&&lift_cpp_rcpc_available)asm volatile("ldaprb %w0,[%1]":"=r"(v):"r"(p):"memory");
   else asm volatile("ldarb %w0,[%1]":"=r"(v):"r"(p):"memory");
  }else if(n==4){
   if(lift_cpp_access_mode==2&&lift_cpp_rcpc_available)asm volatile("ldapr %w0,[%1]":"=r"(v):"r"(p):"memory");
   else asm volatile("ldar %w0,[%1]":"=r"(v):"r"(p):"memory");
  }else if(n==8){
   if(lift_cpp_access_mode==2&&lift_cpp_rcpc_available)asm volatile("ldapr %0,[%1]":"=r"(v):"r"(p):"memory");
   else asm volatile("ldar %0,[%1]":"=r"(v):"r"(p):"memory");
  }else __builtin_trap();
  return v;
 }
 LIFT_CPP_SITE_EVENT(2);return rd(m,a,n);
}
template<uint64_t Site> static inline __attribute__((always_inline)) void wr_site(unsigned char*m,uint64_t a,unsigned n,uint64_t v){
 if(lift_cpp_access_mode&&!(uintptr_t(m+a)&(n-1))){
  CHECK_W(a,n);TRACE_W(a,n,v);void*p=m+a;LIFT_CPP_SITE_EVENT(1);
  if(n==2)asm volatile("stlrh %w0,[%1]"::"r"(v),"r"(p):"memory");
  else if(n==4)asm volatile("stlr %w0,[%1]"::"r"(v),"r"(p):"memory");
  else if(n==8)asm volatile("stlr %0,[%1]"::"r"(v),"r"(p):"memory");
  else __builtin_trap();
  return;
 }
 LIFT_CPP_SITE_EVENT(3);wr(m,a,n,v);
}
#endif
