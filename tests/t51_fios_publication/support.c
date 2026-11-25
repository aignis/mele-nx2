#define _GNU_SOURCE
#include "support.h"
#include "hle_call.h"
#include "lift_sync.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/stat.h>
#include <stdatomic.h>
uint8_t *t51_guest;
unsigned me1_trace_budget;
unsigned t51_read_calls,t51_seek_calls;
uint64_t t51_last_request,t51_read_cap,t51_patch_logs;
int t51_fail_seek,t51_fail_read,t51_fail_alloc;
static _Atomic size_t live_allocations,peak_allocations;
static int last_fd=-1;
uint64_t t51_backend_position(void){return last_fd<0?UINT64_MAX:(uint64_t)lseek(last_fd,0,SEEK_CUR);}
int t51_token_live(void) __attribute__((weak));
#define CHECK(x) do{if(!(x)){fprintf(stderr,"SUPPORT_FAIL %d %s\n",__LINE__,#x);abort();}}while(0)
void *t51_malloc(size_t n){
 CHECK(!t51_token_live||!t51_token_live());if(t51_fail_alloc)return 0;
 uint8_t*p=malloc(n+16);if(!p)return 0;memcpy(p,&n,sizeof n);
 size_t count=atomic_fetch_add(&live_allocations,1)+1,old=atomic_load(&peak_allocations);while(old<count&&!atomic_compare_exchange_weak(&peak_allocations,&old,count)){}
 return p+16;
}
void t51_free(void*p){CHECK(!t51_token_live||!t51_token_live());if(!p)return;CHECK(atomic_fetch_sub(&live_allocations,1)>0);free((uint8_t*)p-16);}
size_t t51_live_allocations(void){return atomic_load(&live_allocations);}size_t t51_peak_allocations(void){return atomic_load(&peak_allocations);}
void t51_reset_io(void){t51_read_calls=t51_seek_calls=0;t51_last_request=t51_read_cap=0;t51_fail_seek=t51_fail_read=t51_fail_alloc=0;}
int64_t host_sh_call(uint64_t op,uint64_t*b){
 CHECK(lift_sync_depth==1&&lift_sync_stack[0]->rank==LIFT_LOCK_SERVICE);
 switch(op){
 case 0x01:last_fd=open((const char*)(uintptr_t)b[0],O_RDONLY);return last_fd;
 case 0x02:return close((int)b[0]);
 case 0x0c:{struct stat s;return fstat((int)b[0],&s)?-1:s.st_size;}
 case 0x0a:++t51_seek_calls;if(t51_fail_seek)return -1;return lseek((int)b[0],(off_t)b[1],SEEK_SET)<0?-1:0;
 case 0x06:{++t51_read_calls;t51_last_request=b[2];if(t51_fail_read)return -1;size_t n=b[2];if(t51_read_cap&&n>t51_read_cap)n=t51_read_cap;ssize_t got=read((int)b[0],(void*)(uintptr_t)b[1],n);return got<0?-1:(int64_t)(b[2]-(uint64_t)got);}
 default:abort();
 }
}
void me1_log(const char*s,uint64_t v){(void)v;if(strstr(s,"[cfg]"))++t51_patch_logs;}
void me1_puts(const char*s){(void)s;}void me1_memcpy_note(uint64_t n){(void)n;}void me1_heapwatch_memcpy(uint64_t a,uint64_t b,uint64_t c){(void)a;(void)b;(void)c;}
uint64_t me1_threads_current_guest_fn(void){return 0;}int me1_current_slot(void){return 0;}
void me1_yield(void){abort();}void me1_time_yield(uint64_t n){(void)n;abort();}
int me1_math_dispatch_frame(const char*n,const uint64_t*a,uint64_t*r,uint64_t z,LiftHleResult*f){(void)n;(void)a;(void)r;(void)z;(void)f;return 0;}
#define STUB(n) uint64_t n(void){fprintf(stderr,"UNEXPECTED %s\n",#n);abort();}
STUB(me1_key_create) STUB(me1_key_get) STUB(me1_key_set) STUB(me1_sema_create) STUB(me1_sema_signal) STUB(me1_sema_wait) STUB(me1_thread_create) STUB(me1_thread_detach) STUB(me1_thread_join) STUB(call_guest_cb) STUB(me1_gnm_dispatch) STUB(recomp_lookup_guest) STUB(me1_switch_to)
extern uint64_t hle_dispatch(const char*,const uint64_t*);
uint64_t t51_call(const char*n,uint64_t d,uint64_t s,uint64_t x,uint64_t c,uint64_t e){uint64_t a[38]={0};a[7]=0x2f000;a[5]=d;a[4]=s;a[3]=x;a[2]=c;a[10]=e;return hle_dispatch(n,a);}
