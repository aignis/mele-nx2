#include <signal.h>
#include <execinfo.h>
#include <unistd.h>
#include <stdint.h>
#include <stdio.h>
extern void __libc_free(void*);
static __thread __attribute__((tls_model("initial-exec"))) void* last_free;
void free(void* p){last_free=p;__libc_free(p);}
static void fail(int s){char line[128];int n=snprintf(line,sizeof line,"T588_FREE pointer=%p signal=%d\n",last_free,s);write(2,line,n);void* p[32];n=backtrace(p,32);backtrace_symbols_fd(p,n,2);_exit(128+s);}
__attribute__((constructor)) static void init(){signal(SIGSEGV,fail);signal(SIGABRT,fail);}
