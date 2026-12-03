/* Native replay diagnostics only. No guest access, allocation, GPU calls or waits. */
#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
uint64_t lift_terminal_clock_ns(void) {
 int saved=errno;struct timespec t;int rc=clock_gettime(CLOCK_MONOTONIC,&t);errno=saved;
 return rc?0:(uint64_t)t.tv_sec*1000000000ull+(uint64_t)t.tv_nsec;
}
static int emit(const char *p,size_t n) {
 ssize_t k;do{k=write(STDERR_FILENO,p,n);}while(k<0 && errno==EINTR);
 return k==(ssize_t)n?0:-(k<0?errno:EIO);
}
void lift_terminal_record(const char *event,const void *payload,size_t length) {
 int saved=errno;char b[768];size_t e=event?strnlen(event,96):0;
 int n=snprintf(b,sizeof b,"R0_TERMINAL ns=%llu event=%.*s payload=",(unsigned long long)lift_terminal_clock_ns(),(int)e,event?event:"");
 if(n>0 && (size_t)n<sizeof b-1){size_t z=length<sizeof b-2-(size_t)n?length:sizeof b-2-(size_t)n;if(!payload)z=0;memcpy(b+n,payload?payload:"",z);b[n+z]='\n';(void)emit(b,(size_t)n+z+1);}errno=saved;
}
int t272_mark(const char *stage,const char *reason,uintptr_t scheduler,int32_t result,uint64_t tick,uintptr_t caller) {
 int saved=errno;char b[768];int n=snprintf(b,sizeof b,"T272_NATIVE ns=%llu stage=%.96s reason=%.96s scheduler=0x%llx result=%d tick=%llu caller=0x%llx\n",(unsigned long long)lift_terminal_clock_ns(),stage?stage:"",reason?reason:"",(unsigned long long)scheduler,result,(unsigned long long)tick,(unsigned long long)caller);
 int rc=n>0 && (size_t)n<sizeof b?emit(b,(size_t)n):-EOVERFLOW;errno=saved;return rc;
}
