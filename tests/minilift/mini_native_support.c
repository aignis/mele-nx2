/* Native mini has no profiler or terminal file sink; scheduling/sync stay real. */
#include <stdint.h>
#include <stdio.h>
#include "profiler.h"
void pf_event(unsigned kind,uint64_t fn,uintptr_t sp){(void)kind;(void)fn;(void)sp;}
void pf_activate(void *identity,uint64_t thread){(void)identity;(void)thread;}
void pf_reset(void *identity){(void)identity;}
void lift_terminal_values(const char *event,uint64_t a,uint64_t b,uint64_t c,uint64_t d){
 fprintf(stderr,"MINI_TERMINAL event=%s a=%llx b=%llx c=%llx d=%llx\n",event,
 (unsigned long long)a,(unsigned long long)b,(unsigned long long)c,(unsigned long long)d);
}
