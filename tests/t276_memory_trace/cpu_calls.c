#include "lift_memory_trace.h"
#include "lift_session.h"
#include <stdlib.h>
#include <string.h>
#include <assert.h>
#include <malloc.h>
#include <errno.h>
#include <sys/resource.h>
static const char* mode;
void* t276_test_malloc(size_t n){if(!strcmp(mode,"abort"))abort();if(!strcmp(mode,"oom")){errno=ENOMEM;return NULL;}return malloc(n);}
void* __real_calloc(size_t n,size_t z){return calloc(n,z);}void* __real_realloc(void*p,size_t n){return realloc(p,n);}
void* __real_memalign(size_t a,size_t n){return memalign(a,n);}void* __real_aligned_alloc(size_t a,size_t n){return aligned_alloc(a,n);}
extern void* __wrap_malloc(size_t);
int main(int c,char**v){assert(c==3);struct rlimit limit={0,0};setrlimit(RLIMIT_CORE,&limit);mode=v[2];assert(lift_session_reserve(v[1],"00000000000000000000000000000276",1,2));void*p=__wrap_malloc(32768);assert((p!=NULL)==!strcmp(mode,"success"));free(p);lift_session_end();}
