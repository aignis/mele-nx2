#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include "switch.h"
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
#include "../../runtime/switch/source/lift_session.c"
#include "../../runtime/switch/source/lift_nro_io.c"

#include <assert.h>
extern void t149_vulkan_failure(void);
int main(int argc,char **argv){
 assert(argc==2);numbers[0]=0x11;numbers[1]=0x22;
 assert(!lift_diag_enabled());lift_log_open_sd("sdmc:/diagnostic149.log");
 assert(!lift_diag_enabled());assert(lift_session_directory());
 puts(lift_session_directory());fflush(stdout);
 if(!strcmp(argv[1],"fatal")){
  /* These are the actual logging/sample locks, all held across SIGABRT. */
  ring_lock();flush_lock();lock(&profile_lock);lock(&sample_lock);
  t149_vulkan_failure();return 99;
 }
 const char*names[]={"sdmc:/me1/t8-upstream.log","sdmc:/me1/t8-oom.log","sdmc:/me1/t8-fatal.log","sdmc:/diagnostic149.partial","sdmc:/me1/t8-gc-trace.bin","sdmc:/me1/t8b-two-writers.probe","sdmc:/me1/t8-vma/snapshot.json"};
 for(unsigned i=0;i<sizeof(names)/sizeof(*names);i++){FILE*f=fopen(names[i],"a");assert(f);assert(fputs("ROUTED\n",f)>=0);assert(!fclose(f));}
 int fd=open("sdmc:/me1/t8-open.log",O_WRONLY|O_CREAT|O_APPEND,0666);assert(fd>=0);assert(write(fd,"OPEN\n",5)==5);close(fd);
 assert(lift_profile_sample(123,0));assert(lift_session_mark("normal_end"));
 char large[2048];memset(large,'x',sizeof large);memcpy(large+sizeof(large)-10,"LONG_DONE",10);assert(lift_session_mark(large));
 return 0;
}
