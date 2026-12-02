#define _GNU_SOURCE
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <ucontext.h>
uint8_t *guest;
unsigned long long lift_tier2_counts[7];
uint64_t me1_heap_top(void){return 0x10001000;}
extern int lift_heap_dispatch(const char*,const uint64_t*,uint64_t*);
extern int t1964_task_event(unsigned,void*);
extern void t1964_task_dump(const char*,int);
static uint64_t dispatch(const char*n,uint64_t p){uint64_t a[8]={0},r;a[5]=p;assert(lift_heap_dispatch(n,a,&r));return r;}
static void put(uint64_t a,uint64_t v){memcpy(guest+a,&v,8);}
static void ev(unsigned pc,ucontext_t*u){ucontext_t old=*u;assert(t1964_task_event(pc,u));assert(!memcmp(&old,u,sizeof old));}
int main(void){
 guest=mmap(0,0x80000000ull,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);assert(guest!=MAP_FAILED);
 uint64_t p=dispatch("malloc",8192);assert(p);put(0x2777038,0x5000);put(0x5010,1);put(0x5030,2);put(0x5008,0x6000);put(0x6000,0x2000);
 put(0x2020,p);put(0x2028,16384ull|(8192ull<<32));put(0x2038,0x3000);put(0x2040,1);
 ucontext_t u={0};u.uc_mcontext.regs[19]=0x2000;u.uc_mcontext.pstate=0xa0000000;ev(0x6dd580,&u);t1964_task_dump("test_queued",0);
 u.uc_mcontext.regs[24]=0x2000;ev(0x6de8e1,&u);ev(0x769ae1,&u);t1964_task_dump("test_running",0);
 u.uc_mcontext.regs[19]=1;ev(0x769cf8,&u);ev(0x6de904,&u);ev(0x6de9e3,&u);t1964_task_dump("test_consumed_not_freed",0);
 dispatch("free",p);t1964_task_dump("test_freed",0);
 assert(!t1964_task_event(0x1234,&u));puts("PASS_T1964_TASK_CONTRACT");return 0;
}
