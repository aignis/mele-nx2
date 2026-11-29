#define _GNU_SOURCE
#include <time.h>
#include <stdio.h>
#include <stdint.h>
#include <sys/resource.h>
#include <sched.h>
#include <unistd.h>
static uint64_t now(clockid_t c){struct timespec t;if(clock_gettime(c,&t))return 0;return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
int main(void){uint64_t begin=now(CLOCK_THREAD_CPUTIME_ID),max=0,sum=0,min=~0ull;FILE *f=fopen("/dev/null","w");
 for(int i=0;i<10000;i++){uint64_t b=now(CLOCK_MONOTONIC),c=now(CLOCK_THREAD_CPUTIME_ID),w=now(CLOCK_MONOTONIC);struct rusage r;getrusage(RUSAGE_THREAD,&r);uint64_t p=now(CLOCK_PROCESS_CPUTIME_ID),a=now(CLOCK_MONOTONIC),d=a-b;sum+=d;if(d>max)max=d;if(d<min)min=d;fprintf(f,"%llu %llu %llu %d\n",(unsigned long long)c,(unsigned long long)w,(unsigned long long)p,sched_getcpu());}
 printf("iterations=10000 mean_bracket_ns=%llu min_bracket_ns=%llu max_bracket_ns=%llu cpu_total_ns=%llu tid=%d\n",(unsigned long long)(sum/10000),(unsigned long long)min,(unsigned long long)max,(unsigned long long)(now(CLOCK_THREAD_CPUTIME_ID)-begin),getpid());fclose(f);return 0;}
