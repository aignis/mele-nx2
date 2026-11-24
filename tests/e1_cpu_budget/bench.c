#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdio.h>
#include <time.h>
#include "lift_cpu_budget_impl.h"
static volatile uint64_t checksum;
static __attribute__((noinline)) uint64_t guest_work(uint64_t x){for(unsigned k=0;k<32;k++)x=x*6364136223846793005ull+1;return x;}
static __attribute__((noinline)) uint64_t hle_work(uint64_t x){for(unsigned k=0;k<8;k++)x=x*2862933555777941757ull+3037000493u;return x;}
static uint64_t now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return(uint64_t)t.tv_sec*1000000000ull+t.tv_nsec;}
int main(void){uint64_t x=7,start=now();
 for(unsigned i=0;i<4000000;i++){
  x=guest_work(x);
#ifdef LIFT_CPU_BUDGET
  LiftCpuBudgetFrame f;lift_cpu_budget_enter(-1,&f);
#endif
  x=hle_work(x);
#ifdef LIFT_CPU_BUDGET
  lift_cpu_budget_leave(&f);
#endif
 }
 checksum=x;uint64_t elapsed=now()-start;
 printf("{\"ns\":%llu,\"checksum\":%llu",(unsigned long long)elapsed,(unsigned long long)checksum);
#ifdef LIFT_CPU_BUDGET
 LiftCpuBudgetSnapshot v;if(lift_cpu_budget_read(-1,&v))printf(",\"sampled_calls\":%llu,\"clock_reads\":%llu",(unsigned long long)v.sampled_calls,(unsigned long long)v.clock_reads);
#endif
 puts("}");return 0;}
