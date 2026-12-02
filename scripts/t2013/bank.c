#define _GNU_SOURCE
#include <stdint.h>
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
uint8_t *guest; unsigned char context[4096] __attribute__((aligned(16)));
unsigned lift_fast_hle_enabled=1,lift_hle_limit,lift_fast_trace_left,lift_fast_diag_block,lift_fast_hle_calls,hle_guard_hits;
int *lift_fast_heap_stats_ptr; uintptr_t lift_fast_tbl[7];uint64_t lift_fast_plt_base=0x1000,lift_fast_tbl_count=7;
static unsigned slow;static uint64_t ea,eb,ec,site;
void lift_terminal_fast_enter(){} void lift_terminal_fast_leave(){} void lift_fast_count_local(){}
void me1_dispatch_external_c(){abort();}void lift_stub_common(){abort();}
void host_shim_hit(uint64_t a,uint64_t s,uint64_t*f){assert(s==site&&f[3]==ec&&f[4]==eb&&f[5]==ea&&f[7]==0x100);slow++;f[38]=12345;}
uint64_t me1_heap_top(void){return 0x10001000;}
int me1_current_slot(void){return 7;} void lift_hle_enter(){}void lift_hle_leave(){}void me1_time_yield(uint64_t v){}
extern uint64_t test_enter_trampoline(uint8_t*,uint64_t,uint64_t,uint64_t,uint64_t);
#define DECL(n) extern uint64_t lift_fast_##n(uint8_t*,uint64_t,uint64_t,uint64_t);
DECL(memcmp) DECL(strlen) DECL(wcslen) DECL(heap_realloc) DECL(heap_calloc) DECL(threadid) DECL(timecounter)
extern int lift_heap_dispatch(const char*,const uint64_t*,uint64_t*);extern int lift_heap_enabled,lift_heap_stats_on;
static uint64_t call(unsigned i,uint64_t a,uint64_t b,uint64_t c){ea=a;eb=b;ec=c;site=0x1000+16*i;return test_enter_trampoline(guest,site,a,b,c);}
int main(void){guest=mmap(0,0xe0001000ULL,3,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);assert(guest!=MAP_FAILED);assert(!mprotect(guest+0xe0000000ULL,4096,PROT_NONE));
 uintptr_t f[]={ (uintptr_t)lift_fast_memcmp,(uintptr_t)lift_fast_strlen|1,(uintptr_t)lift_fast_wcslen,(uintptr_t)lift_fast_heap_realloc|1,(uintptr_t)lift_fast_heap_calloc|1,(uintptr_t)lift_fast_threadid|1,(uintptr_t)lift_fast_timecounter|1};memcpy(lift_fast_tbl,f,sizeof f);
 guest[0x2000]=4;guest[0x3000]=5;assert(call(0,0x2000,0x3000,1)==UINT64_MAX&&slow==0);
 memcpy(guest+0x2000,"abcd",5);assert(call(1,0x2000,0,0)==4);guest[0x2000]=65;guest[0x2001]=0;guest[0x2002]=0;guest[0x2003]=0;assert(call(2,0x2000,0,0)==1);
 guest[0xdfffffff]=42;assert(call(1,0xdfffffff,0,0)==12345&&slow==1);
 assert(call(3,0,24,0)==12345&&slow==2);assert(call(4,2,24,0)==12345&&slow==3);
 uint64_t a[8]={0},r;a[5]=32;assert(lift_heap_dispatch("malloc",a,&r)&&r);uint64_t p=call(4,4,8,0);assert(p&&p!=UINT64_MAX);for(int i=0;i<32;i++)assert(!guest[p+i]);memset(guest+p,0x35,32);uint64_t q=call(3,p,96,0);assert(q&&q!=UINT64_MAX);for(int i=0;i<32;i++)assert(guest[q+i]==0x35);
 assert(call(4,UINT64_MAX,2,0)==0);assert(call(3,42,96,0)==12345&&slow==4);
 assert(call(5,0,0,0)==0x107);assert(call(6,0,0,0)>0);
 unsigned *v[]={&lift_fast_hle_enabled,&lift_hle_limit,&lift_fast_trace_left,&lift_fast_diag_block};for(unsigned i=0;i<4;i++){*v[i]=i?1:0;unsigned before=slow;assert(call(0,0x2000,0x3000,1)==12345&&slow==before+1);*v[i]=i?0:1;}
 lift_fast_heap_stats_ptr=&lift_heap_stats_on;lift_heap_stats_on=1;assert(call(4,2,4,0)==12345);lift_heap_stats_on=0;
 puts("PASS seven routes, registers/NZCV/SP, exact negative result, heap effects, sentinel fallback and diagnostic vetoes");}

