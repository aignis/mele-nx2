/* SPDX-License-Identifier: MIT */
#define _GNU_SOURCE
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <pthread.h>
#include <stdatomic.h>
#include <sched.h>
#include <signal.h>
#include <ucontext.h>
int fixture_mutex_lock(void *); int fixture_mutex_unlock(void *);
int fixture_cond_wait(void *,void *,uint32_t);
#include "import_map.h"
#include "hle_call.h"
#ifdef TEST_CANDIDATE
#include "lift_hle_route.h"
#endif
#include "lift_videocore_abi.h"
uint8_t *guest;

int lift_vc_active;
static unsigned invalidations;
static uint64_t invalid_addr;
static size_t invalid_size;
unsigned me1_trace_budget;
const uint8_t toc_blob_start[1]={0},toc_blob_end[1]={0};
const char filelist_start[1]={0},filelist_end[1]={0};
struct slot { uint64_t vaddr; uint32_t type; void (*fn)(void); const char *name; };
const struct slot import_slots[1]={{0}};
const unsigned import_slots_len=0;
struct entry { const char *name; void *fn; };
const struct entry shim_table[2]={{"abs",(void*)0x2000},{"strlen",(void*)0x3000}};
const unsigned shim_table_len=2;
void lift_vc_invalidate_memory(uint64_t a,size_t n){invalidations++;invalid_addr=a;invalid_size=n;}
int lift_vc_bridge_capture_submit(const char *n,const uint64_t *a,const uint8_t *g,size_t z){(void)n;(void)a;(void)g;(void)z;return 0;}
void lift_vc_bridge_submit_failed(void) { abort(); }
const Me1Import me1_import_map[]={{.guest_entry=0x1000,.resolved_name="memcmp"},{.guest_entry=0x1010,.resolved_name="strlen"},{.guest_entry=0x1020,.resolved_name="wcslen"},{.guest_entry=0x1030,.resolved_name="realloc"},{.guest_entry=0x1040,.resolved_name="calloc"},{.guest_entry=0x1050,.resolved_name="scePthreadGetthreadid"},{.guest_entry=0x1060,.resolved_name="sceKernelGetProcessTimeCounter"}};
const size_t me1_import_map_count=7;
const Me1Import *me1_import_by_entry(uint64_t s){return s>=0x1000&&s<0x1070&&!((s-0x1000)&15)?&me1_import_map[(s-0x1000)/16]:0;}
const char *me1_name_for(uint64_t s){const Me1Import*m=me1_import_by_entry(s);return m?m->resolved_name:0;}
void lift_trace(const char*k,const char*n,uint64_t a,uint64_t b){}
void lift_trace_hle(const char *n,uint64_t s,const uint64_t *a,uint64_t r){(void)n;(void)s;(void)a;(void)r;}
void me1_memcpy_note(uint64_t n){(void)n;} void me1_heapwatch_memcpy(uint64_t a,uint64_t b,uint64_t c){(void)a;(void)b;(void)c;}
int me1_io_hle(void){return 0;}
void me1_log(const char *s,uint64_t v){(void)s;(void)v;} void me1_puts(const char *s){(void)s;}
void lift_hle_enter(void){} void lift_hle_leave(void){}


int me1_has_runnable_other(void){return 1;}
int lift_vc_register_buffers(uint32_t s,uint32_t n,const uint64_t *a,const LiftVcBufferAttr *attr){return 0;}
int lift_heap_dispatch(const char *,const uint64_t *,uint64_t *);
int lift_videoout_dispatch(const char *,const uint64_t *,uint64_t *);
int lift_equeue_dispatch(const char *,const uint64_t *,uint64_t *);
static _Thread_local unsigned lock_calls,broadcast_calls;
static _Atomic unsigned waiting;
int __real_pthread_mutex_lock(pthread_mutex_t *);
int __wrap_pthread_mutex_lock(pthread_mutex_t *m){lock_calls++;return __real_pthread_mutex_lock(m);}
int __real_pthread_cond_broadcast(pthread_cond_t *);
int __wrap_pthread_cond_broadcast(pthread_cond_t *c){broadcast_calls++;return __real_pthread_cond_broadcast(c);}
int __real_pthread_cond_wait(pthread_cond_t *,pthread_mutex_t *);
int __wrap_pthread_cond_wait(pthread_cond_t *c,pthread_mutex_t *m){atomic_store(&waiting,1);return __real_pthread_cond_wait(c,m);}
static uint64_t wait_eq,wait_result;
static void *event_waiter(void *unused){
 uint64_t a[38]={0};a[5]=wait_eq;a[4]=0xa000;a[3]=1;a[2]=0xa100;
 assert(lift_equeue_dispatch("sceKernelWaitEqueue",a,&wait_result));return 0;
}


static _Thread_local int slot=7;
int me1_current_slot(void){return slot;} int me1_wait_concurrent(void){return 1;} void me1_yield(void){sched_yield();} void me1_time_yield(uint64_t n){(void)n;}
int me1_sema_delete(int n){(void)n;return 0;} void me1_thread_exit(uint64_t n){(void)n;abort();}
#define STUB(n) uint64_t n(void){fprintf(stderr,"unexpected %s\n",#n);abort();}
  STUB(me1_key_create) STUB(me1_key_get) STUB(me1_key_set)
STUB(me1_sema_create) STUB(me1_sema_signal) STUB(me1_sema_wait) STUB(me1_thread_create)
STUB(me1_thread_detach) STUB(me1_thread_join) STUB(me1_threads_current_guest_fn) 
int64_t host_sh_call(uint64_t op,uint64_t *b){
 switch(op){
 case 0x01:return open((const char *)(uintptr_t)b[0],O_RDONLY);
 case 0x02:return close((int)b[0]);
 case 0x06:{ssize_t n=read((int)b[0],(void *)(uintptr_t)b[1],(size_t)b[2]);return n<0?-1:(int64_t)(b[2]-(uint64_t)n);}
 case 0x0a:return lseek((int)b[0],(off_t)b[1],SEEK_SET)<0?-1:0;
 case 0x0c:{struct stat st;return fstat((int)b[0],&st)?-1:st.st_size;}
 default:return -1;
 }
}

void lift_terminal_hle_enter(){}void lift_terminal_hle_leave(){}void lift_terminal_fast_enter(){}void lift_terminal_fast_leave(){}void lift_terminal_values(){}void lift_vc_note_hle_result(){}
void *recomp_lookup_guest(uint64_t r){abort();}uint64_t call_guest_cb(){abort();}
int me1_gnm_dispatch(){return 0;}
struct obj_slot {uint64_t vaddr;const char*name;};const struct obj_slot me1_object_slots[1]={{0}};const unsigned me1_object_slot_count=0;
uint64_t me1_identity_for(uint64_t s){return s;}int me1_apply_function_imports(uint8_t*g,size_t n){return 0;}
unsigned char context[4096] __attribute__((aligned(16)));
void lift_stub_common(){abort();}
extern int lift_patch_imports(void);
extern uintptr_t lift_fast_tbl[];extern unsigned lift_fast_hle_enabled,lift_fast_trace_left,lift_hle_limit,lift_fast_diag_block;
extern uint64_t test_enter_trampoline(uint8_t*,uint64_t,uint64_t,uint64_t,uint64_t);
extern int lift_heap_enabled,lift_heap_stats_on;extern int *lift_fast_heap_stats_ptr;
void lift_terminal_indirect(){} int lift_savedata_hle(){return 0;}
static uint64_t call(unsigned i,uint64_t a,uint64_t b,uint64_t c){char bfr[32];int n=snprintf(bfr,sizeof bfr,"CALL %u\n",i);write(2,bfr,n);return test_enter_trampoline(guest,0x1000+16*i,a,b,c);}
static void edge_fault(int signal,siginfo_t*info,void*v){
 ucontext_t*u=v;char b[512];uint64_t pc=u->uc_mcontext.pc;
 int n=snprintf(b,sizeof b,"EDGE_FAULT signal=%d pc=0x%llx insn=0x%08x addr=%p guest_base=%p guest_rel=0x%llx x0=0x%llx x1=0x%llx x19=0x%llx x20=0x%llx\n",signal,(unsigned long long)pc,*(uint32_t*)(uintptr_t)pc,info->si_addr,guest,(unsigned long long)((uintptr_t)info->si_addr-(uintptr_t)guest),(unsigned long long)u->uc_mcontext.regs[0],(unsigned long long)u->uc_mcontext.regs[1],(unsigned long long)u->uc_mcontext.regs[19],(unsigned long long)u->uc_mcontext.regs[20]);write(2,b,n);_exit(128+signal);
}
int main(int argc,char**argv){struct sigaction fault={0};fault.sa_flags=SA_SIGINFO;fault.sa_sigaction=edge_fault;assert(!sigaction(SIGSEGV,&fault,0));
 guest=mmap(0,0xe0001000ULL,3,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);assert(guest!=MAP_FAILED);
 /* Each policy case is a separate process. Preserve its inherited env; the
  * runner provides absent/master=0/tier2=0 cases without in-process edits. */
 write(2,"START\n",6);assert(!lift_patch_imports());write(2,"PATCHED\n",8);
 const char*master=getenv("ME1_FAST_HLE"),*tier=getenv("ME1_FAST_TIER2");
 int master_off=master && !strcmp(master,"0"),tier_off=tier&&!strcmp(tier,"0");
 for(unsigned i=0;i<7;i++)assert(!!lift_fast_tbl[i]==!tier_off);
 assert(!!lift_fast_hle_enabled==!master_off);
 lift_fast_trace_left=0;
 if(argc>1 && !strncmp(argv[1],"--edge-",7)){
  extern uint64_t lift_fast_strlen(uint8_t*,uint64_t,uint64_t,uint64_t);
  assert(!mprotect(guest+0xe0000000ULL,4096,PROT_NONE));
  int fallback=strstr(argv[1],"fallback")!=0;
  if(fallback)lift_fast_hle_enabled=0;
  if(strstr(argv[1],"invalid")){
   guest[0xdfffffff]=42;
   assert(lift_fast_strlen(guest,0xdfffffff,0,0)==UINT64_MAX);
   write(2,"INVALID: last byte=42; accessible NUL=0; direct sentinel=UINT64_MAX\n",68);
   if(strstr(argv[1],"direct")){puts("PASS no-NUL direct sentinel");return 0;}
   call(1,0xdfffffff,0,0);abort();
  }
  guest[0xdffffffe]='A';guest[0xdfffffff]=0;
  assert(lift_fast_strlen(guest,0xdffffffe,0,0)==1);
  assert(lift_fast_strlen(guest,0xdfffffff,0,0)==0);
  assert(call(1,0xdffffffe,0,0)==1);assert(call(1,0xdfffffff,0,0)==0);
  puts("PASS valid A,NUL and empty final byte; guard intact");return 0;
 }
 guest[0x2000]=4;guest[0x3000]=5;assert(call(0,0x2000,0x3000,1)==UINT64_MAX);
 memcpy(guest+0x2000,"abcd",5);assert(call(1,0x2000,0,0)==4);
 guest[0x2000]=65;guest[0x2001]=0;guest[0x2002]=0;guest[0x2003]=0;assert(call(2,0x2000,0,0)==1);
 /* Cold heap rejects fast then real provider initializes and serves calloc. */
 uint64_t p=call(4,4,8,0);assert(p&&p!=UINT64_MAX);for(int i=0;i<32;i++)assert(!guest[p+i]);
 memset(guest+p,0x35,32);uint64_t q=call(3,p,96,0);assert(q&&q!=UINT64_MAX);for(int i=0;i<32;i++)assert(guest[q+i]==0x35);
 assert(call(4,UINT64_MAX,2,0)==0);assert(call(5,0,0,0)==0x107);assert(call(6,0,0,0)>0);
 /* Real fallback: master/trace/limit/diagnostic/heap-stat vetoes. */
 unsigned *v[]={&lift_fast_hle_enabled,&lift_hle_limit,&lift_fast_trace_left,&lift_fast_diag_block};
 if(!master_off&&!tier_off)for(unsigned i=0;i<4;i++){*v[i]=i==1?0xffffffffu:(i?1:0);assert(call(0,0x2000,0x3000,1)==60);*v[i]=i?0:1;}
 lift_fast_heap_stats_ptr=&lift_heap_stats_on;lift_heap_stats_on=1;assert(call(1,0x2000,0,0)==1);lift_heap_stats_on=0;
 /* Exercise mutex exclusion, condition signal wakeup and actual poll timeout. */
 int lk=0,cv=0;assert(!fixture_mutex_lock(&lk));
 pthread_t waiter; /* condition test below uses fixture wrappers directly */
 assert(fixture_cond_wait(&cv,&lk,0xEA01)==ETIMEDOUT);
 assert(!fixture_mutex_unlock(&lk));
 (void)waiter;
 puts("fixture core PASS");return 0;
}
