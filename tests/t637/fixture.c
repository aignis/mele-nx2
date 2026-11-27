#define _GNU_SOURCE
#include "switch.h"
#include "lift_session.h"
#include <assert.h>
#include <pthread.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>
extern void __wrap_abort(void) __attribute__((noreturn));
static const char *mode;static int fatal_started,reentered;
Result svcQueryMemory(MemoryInfo *mi,u32 *pi,u64 address){(void)address;*pi=0;mi->addr=0;mi->size=UINT64_MAX;return !strcmp(mode,"queryfail")?99:0;}
Result svcGetThreadId(u64 *tid,u32 h){(void)h;*tid=(u64)syscall(SYS_gettid);return !strcmp(mode,"tidfail")?88:0;}
int svcGetCurrentProcessorNumber(void){return 2;}
Thread *threadGetSelf(void){static _Thread_local Thread self;self.handle=(u32)syscall(SYS_gettid);return &self;}
void svcOutputDebugString(const char *s,size_t n){(void)s;(void)n;}
void svcSleepThread(int64_t ns){(void)ns;}
void svcExitProcess(void){_exit(90);}
void __real_abort(void){syscall(SYS_write,2,"REAL_ABORT\n",11);raise(SIGABRT);_exit(91);}
ssize_t __real_write(int,const void*,size_t);
ssize_t __wrap_write(int fd,const void *buf,size_t n){
 ssize_t result=__real_write(fd,buf,n);
 if(fatal_started && !strcmp(mode,"reentry") && !reentered && n>10 && !memcmp(buf,"LIFT_ABORT",10)){reentered=1;__wrap_abort();}
 return result;
}
void *__real_malloc(size_t);void *__wrap_malloc(size_t n){if(fatal_started)_exit(98);return __real_malloc(n);}
void *__real_calloc(size_t,size_t);void *__wrap_calloc(size_t n,size_t s){if(fatal_started)_exit(98);return __real_calloc(n,s);}
void *__real_realloc(void*,size_t);void *__wrap_realloc(void *p,size_t n){if(fatal_started)_exit(98);return __real_realloc(p,n);}
__attribute__((noinline,noreturn)) static void abort_site(void){fatal_started=1;
#ifdef __aarch64__
 __asm__ volatile("mov x0,#0x637\nmov x1,#0x55\nmov x9,#0x99\nmov x28,#0x128\nbl __wrap_abort" ::: "x0","x1","x9","x28","x30","memory");
 __builtin_unreachable();
#else
 __wrap_abort();__asm__ volatile("" ::: "memory");
#endif
}
static void *secondary(void *p){(void)p;abort_site();}
int main(int argc,char **argv){
 assert(argc==3);mode=argv[1];dprintf(1,"MAIN_TID=%ld\n",syscall(SYS_gettid));
 assert(lift_session_reserve(argv[2],"6ce8e394edf46e624df8f7c986215b3c",1,2));
 /* Tests preserve an earlier hook's actual cause; abort must only append. */
 if(!strcmp(mode,"prior"))assert(lift_session_failure("assert","original_assert",123,0,-1,0));
 if(!strcmp(mode,"thread")){pthread_t t;assert(!pthread_create(&t,0,secondary,0));pthread_join(t,0);return 99;}
 abort_site();
}
