#pragma once
#include <stdint.h>
static inline uint64_t cpp_scale_tsc(uint64_t ticks,uint64_t frequency){
 // F4 code_006.s: integer quotient + remainder at 2,130,000,000 Hz.
 return (ticks/frequency)*2130000000ULL+((ticks%frequency)*2130000000ULL)/frequency;
}
#ifdef T2920_INJECT
extern "C" uint64_t cpp_guest_tsc();
#else
#if !defined(__aarch64__)
#include <time.h>
#endif
static inline uint64_t cpp_guest_tsc(){
#if defined(__aarch64__)
 uint64_t t,f;__asm__ volatile("mrs %0, cntpct_el0":"=r"(t));__asm__ volatile("mrs %0, cntfrq_el0":"=r"(f));return cpp_scale_tsc(t,f);
#else
 struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return uint64_t(t.tv_sec)*2130000000ULL+uint64_t(t.tv_nsec)*2130000000ULL/1000000000ULL;
#endif
}
#endif
