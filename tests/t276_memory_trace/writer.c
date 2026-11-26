#include "lift_memory_trace.h"
#include "lift_session.h"
#include <assert.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <time.h>
#include <stdio.h>
#include <sys/resource.h>
static uint64_t now(){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return (uint64_t)t.tv_sec*1000000000ull+t.tv_nsec;}
int main(int argc,char**argv){assert(argc==3);struct rlimit limit={0,0};setrlimit(RLIMIT_CORE,&limit);
 assert(lift_session_reserve(argv[1],"00000000000000000000000000000276",1,2));
 size_t request=!strcmp(argv[2],"oom")?(size_t)-4096:4096;
 errno=42;LiftMemoryAttempt a=lift_memory_begin("CPU.test",request,0,0,-1,0,0,"unknown",0);assert(errno==42&&a.id);
 if(!strcmp(argv[2],"abort"))abort();
 if(!strcmp(argv[2],"oom")){
  volatile size_t impossible=request;void*p=malloc(impossible);assert(!p);int error=errno;
  assert(lift_memory_end(a,"CPU.test",-error,0,0,-1,0,0,"unknown",0));
 }else{
  void*p=malloc(request);assert(p);LiftMemoryAttempt b=lift_memory_begin("nested",16,32,1,2,65536,1,"test_limit",7);assert(b.parent==a.id);assert(lift_memory_current()==b.id);
  assert(lift_memory_end(b,"nested",0,32,1,2,65536,1,"test_limit",7));assert(lift_memory_current()==a.id);
  assert(lift_memory_end(a,"CPU.test",0,4096,1,-1,0,0,"unknown",0));free(p);
 }
 assert(!lift_memory_current()&&!lift_memory_trace_error());
 uint64_t samples[100];
 for(unsigned i=0;i<100;i++){uint64_t t=now();a=lift_memory_begin("bench",32,32,1,-1,0,0,"none",0);assert(lift_memory_end(a,"bench",0,32,1,-1,0,0,"none",0));samples[i]=now()-t;}
 for(unsigned i=0;i<100;i++)for(unsigned j=i+1;j<100;j++)if(samples[j]<samples[i]){uint64_t v=samples[i];samples[i]=samples[j];samples[j]=v;}
 printf("pair_ns median=%llu p95=%llu max=%llu\n",(unsigned long long)samples[50],(unsigned long long)samples[95],(unsigned long long)samples[99]);lift_session_end();
}
