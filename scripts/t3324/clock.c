#define _GNU_SOURCE
#include <time.h>
#include <stdio.h>
#include <stdint.h>
#include <unistd.h>
#include <sys/syscall.h>
static uint64_t ns(struct timespec t){return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static uint64_t clk(clockid_t id,int direct){struct timespec t;int rc=direct?syscall(SYS_clock_gettime,id,&t):clock_gettime(id,&t);if(rc)_exit(2);return ns(t);}
int main(){for(int direct=0;direct<2;direct++)for(int size=0;size<3;size++){unsigned bad=0;uint64_t worst=0,totalc=0,totalw=0;for(int i=0;i<10000;i++){uint64_t w0=clk(CLOCK_MONOTONIC,direct),c0=clk(CLOCK_THREAD_CPUTIME_ID,direct);volatile unsigned n=0;for(unsigned j=0;j<(size==0?0:size==1?1000:100000);j++)n+=j;uint64_t c1=clk(CLOCK_THREAD_CPUTIME_ID,direct),w1=clk(CLOCK_MONOTONIC,direct);uint64_t dc=c1-c0,dw=w1-w0;totalc+=dc;totalw+=dw;if(dc>dw){if(!bad)fprintf(stderr,"first mismatch direct=%d size=%d sample=%d wall_before=%llu cpu_begin=%llu cpu_end=%llu wall_after=%llu\n",direct,size,i,(unsigned long long)w0,(unsigned long long)c0,(unsigned long long)c1,(unsigned long long)w1);bad++;if(dc-dw>worst)worst=dc-dw;}}printf("{\"direct_syscall\":%d,\"size\":%d,\"samples\":10000,\"cpu_exceeds_bounds\":%u,\"worst_excess_ns\":%llu,\"cpu_sum\":%llu,\"wall_sum\":%llu}\n",direct,size,bad,(unsigned long long)worst,(unsigned long long)totalc,(unsigned long long)totalw);}}
