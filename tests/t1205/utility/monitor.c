#define _GNU_SOURCE
#include "profiler.h"
#include <pthread.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <time.h>
#include <sys/syscall.h>
#include <errno.h>
static _Atomic uint64_t flip,post;
static uint64_t start;static unsigned hz;static int on;
static _Thread_local uint64_t first_unknown;
static _Atomic unsigned unknown_count;
static struct {uint64_t tid,fn;} unknown[64];
static uint64_t ns(clockid_t id){struct timespec t;clock_gettime(id,&t);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
extern void __real_pf_event(unsigned,uint64_t,uintptr_t);
void __wrap_pf_event(unsigned k,uint64_t f,uintptr_t sp){int e=errno;if(k==PF_UNKNOWN&&!first_unknown){first_unknown=f;unsigned i=atomic_fetch_add(&unknown_count,1);if(i<64){unknown[i].tid=syscall(SYS_gettid);unknown[i].fn=f;}}__real_pf_event(k,f,sp);errno=e;}
extern void __real_lift_guest_context_activate(void*);
void __wrap_lift_guest_context_activate(void*p){pf_activate(p,syscall(SYS_gettid));__real_lift_guest_context_activate(p);}
extern void __real_lift_guest_context_reset(void*);
void __wrap_lift_guest_context_reset(void*p){pf_reset(p);__real_lift_guest_context_reset(p);}
extern uint64_t __real_call_guest_prologue(void*,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t);
uint64_t __wrap_call_guest_prologue(void*a,uint64_t b,uint64_t c,uint64_t d,uint64_t e,uint64_t f){printf("PF_PRINCIPAL tid=%ld\n",syscall(SYS_gettid));pf_event(PF_ROOT,0,0);uint64_t v=__real_call_guest_prologue(a,b,c,d,e,f);pf_event(PF_END,0,0);return v;}
extern uint64_t __real_call_guest_thread(uint64_t,uint64_t,uint64_t,uint64_t,uint64_t);
uint64_t __wrap_call_guest_thread(uint64_t a,uint64_t b,uint64_t c,uint64_t d,uint64_t e){pf_event(PF_ROOT,0,0);uint64_t v=__real_call_guest_thread(a,b,c,d,e);pf_event(PF_END,0,0);return v;}
extern uint64_t base_hle(const char*,const uint64_t*,void*);
uint64_t __wrap_hle_dispatch_frame(const char*n,const uint64_t*a,void*r){pf_event(PF_HLE_IN,0,0);uint64_t v=base_hle(n,a,r);pf_event(PF_HLE_OUT,0,0);return v;}
extern void base_flip(uint64_t);
void t899_flip(uint64_t f){uint64_t w=ns(CLOCK_MONOTONIC),c=ns(CLOCK_THREAD_CPUTIME_ID);atomic_store(&flip,f);if(f==150)atomic_store(&post,w);printf("PF_FLIP f=%llu w=%llu c=%llu tid=%ld\n",(unsigned long long)f,(unsigned long long)w,(unsigned long long)c,syscall(SYS_gettid));base_flip(f);}
static void*sampler(void*p){(void)p;uint64_t ticks=0,full=0;for(;;){struct timespec t={1/hz,(1000000000/hz)%1000000000};if(nanosleep(&t,0)&&errno!=EINTR)abort();uint64_t w=ns(CLOCK_MONOTONIC);pf_sample(w);ticks++;const PfSample*s;size_t n=pf_records(&s);if(n==PF_RECORDS&&!full)full=w;uint64_t end=atomic_load(&post);if((end&&w-end>=31000000000ull)||w-start>=120000000000ull){FILE*f=fopen("samples.bin","wb");uint64_t h[]={0x31324650,72,n,pf_lost()};fwrite(h,sizeof h,1,f);fwrite(s,72,n,f);fclose(f);f=fopen("sampler.txt","w");fprintf(f,"start=%llu end=%llu ticks=%llu hz=%u full=%llu lost=%llu flip=%llu on=%d\n",(unsigned long long)start,(unsigned long long)w,(unsigned long long)ticks,hz,(unsigned long long)full,(unsigned long long)pf_lost(),(unsigned long long)atomic_load(&flip),on);unsigned count=atomic_load(&unknown_count);for(unsigned i=0;i<count&&i<64;i++)fprintf(f,"UNKNOWN tid=%llu fn=%llx\n",(unsigned long long)unknown[i].tid,(unsigned long long)unknown[i].fn);fclose(f);fflush(stdout);_exit(0);}}}
extern int __real_main(int,char**);
int __wrap_main(int n,char**v){on=getenv("PF_ON")?atoi(getenv("PF_ON")):0;hz=getenv("PF_HZ")?atoi(getenv("PF_HZ")):1;if(hz!=1&&hz!=100)abort();if(pf_configure(on))abort();start=ns(CLOCK_MONOTONIC);pthread_t t;if(pthread_create(&t,0,sampler,0))abort();return __real_main(n,v);}
