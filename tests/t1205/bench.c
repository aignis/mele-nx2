#include "profiler.h"
#include <pthread.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
static int context;
static atomic_int stop;
void fixture_sample(void){}
void fixture_escape(void){abort();}
extern void fixture_run(void);
static uint64_t ns(int clock){struct timespec t;clock_gettime(clock,&t);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static void *sampler(void *unused){(void)unused;uint64_t next=ns(CLOCK_MONOTONIC);while(!atomic_load(&stop)){uint64_t now=ns(CLOCK_MONOTONIC);if(now>=next){pf_sample(now);next=now+1000000000;}struct timespec pause={0,10000000};nanosleep(&pause,0);}return 0;}
int main(int argc,char **argv){int enabled=argc>1?atoi(argv[1]):0;if(pf_configure(enabled))return 2;pf_activate(&context,1);pthread_t t;pthread_create(&t,0,sampler,0);
 unsigned iterations=5000000;
 uint64_t wall=ns(CLOCK_MONOTONIC),cpu=ns(CLOCK_THREAD_CPUTIME_ID);
 for(unsigned i=0;i<iterations;i++){pf_event(PF_ROOT,0,0);fixture_run();pf_event(PF_END,0,0);}
 cpu=ns(CLOCK_THREAD_CPUTIME_ID)-cpu;wall=ns(CLOCK_MONOTONIC)-wall;atomic_store(&stop,1);pthread_join(t,0);
 const PfSample *s;size_t n=pf_records(&s);unsigned valid=0;for(size_t i=0;i<n;i++)valid+=s[i].coverage==PF_VALID;
 if(argc>2){FILE *f=fopen(argv[2],"wb");if(!f)return 3;uint64_t header[4]={0x31324650,sizeof(PfSample),n,pf_lost()};fwrite(header,sizeof header,1,f);fwrite(s,sizeof *s,n,f);fclose(f);}
 printf("{\"enabled\":%d,\"iterations\":%u,\"wall_ns\":%llu,\"cpu_ns\":%llu,\"samples\":%zu,\"valid\":%u,\"lost\":%llu}\n",enabled,iterations,(unsigned long long)wall,(unsigned long long)cpu,n,valid,(unsigned long long)pf_lost());return 0;}
