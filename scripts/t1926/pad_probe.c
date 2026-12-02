#include "lift_hle_io.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
static unsigned provider_calls;
#ifndef ABSENT_PROVIDER
uint32_t me1_pad_get_buttons(void) { ++provider_calls; return 0; }
#endif
static uint8_t guest[4096];
static uint64_t call(const char *name, uint64_t x, uint64_t y, uint64_t z) {
 uint64_t a[16]={0},ret=~0ull; a[5]=x;a[4]=y;a[3]=z;
 if(!me1_io_hle(name,a,guest,sizeof guest,&ret)) abort(); return ret;
}
int main(void) {
 setbuf(stdout,NULL);
 puts("T1926 isolated IO fixture; no corpus, traversal or sampling");
 me1_io_set_pad_sampler(NULL); me1_io_set_strict(1); me1_io_reset();
 if(call("scePadInit",0,0,0)||call("scePadOpen",0x10000001,0,0)!=1) return 2;
 uint32_t last=~0u; unsigned transitions=0; const uint32_t expected[]={0,0x4010,0,0x2040,0};
 struct timespec start,now; clock_gettime(CLOCK_MONOTONIC,&start);
 for(;;) {
  if(call("scePadRead",1,256,1)!=1) return 3;
  uint32_t buttons;memcpy(&buttons,guest+256,4);
  if(guest[256+76]!=1 || guest[260]!=128) return 4;
  clock_gettime(CLOCK_MONOTONIC,&now);
  double t=now.tv_sec-start.tv_sec+(now.tv_nsec-start.tv_nsec)/1e9;
  if(buttons!=last) {
   printf("SCE_PAD_READ t=%.3f mask=0x%x provider_calls=%u\n",t,buttons,provider_calls);
   if(transitions>=5 || buttons!=expected[transitions]) return 5;
   ++transitions;last=buttons;
  }
  if(t>2.5) break;
  struct timespec wait={0,10000000};nanosleep(&wait,NULL);
 }
#ifndef ABSENT_PROVIDER
 if(getenv("ME1_PAD_SCRIPT") && (transitions!=5 || !provider_calls)) return 6;
 printf("PASS transitions=%u calls=%u\n",transitions,provider_calls);
#else
 if(transitions!=1 || provider_calls) return 7;
 puts("PASS absent provider blocks script");
#endif
 return 0;
}
