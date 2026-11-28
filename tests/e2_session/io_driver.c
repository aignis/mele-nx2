#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include "switch.h"
/* This session-only fixture performs no HLE crossing. */
unsigned lift_hle_calls;
static uint64_t numbers[2];static unsigned index_number;
uint64_t randomGet64(void) { return numbers[index_number++]; }
uint64_t armGetSystemTick(void) {struct timespec t; clock_gettime(CLOCK_MONOTONIC,&t);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
uint64_t armTicksToNs(uint64_t x) {return x;}
Result threadWaitForExit(Thread *t) {(void)t;return 0;}
void threadClose(Thread *t) {(void)t;}
Result fsdevMountSdmc(void) { return 0; }
void svcSleepThread(int64_t ns) { (void)ns; }
void svcOutputDebugString(const char *s,size_t n) { (void)s;(void)n; }
extern void lift_log_open_sd(const char *);
extern int lift_diag_enabled(void);
int main(int argc,char **argv) {
    if(argc!=4) return 90;
    numbers[0]=strtoull(argv[1],0,16);numbers[1]=strtoull(argv[2],0,16);
    if(lift_diag_enabled()) return 94;
    lift_log_open_sd("sdmc:/test-session.log");
    if(lift_diag_enabled()) return 95;
    if(!strcmp(argv[3],"incomplete")) _exit(0);
    return 0;
}
