#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#include "hle_call.h"
#include "import_map.h"
uint8_t *guest;
int me1_current_slot(void);
void lift_hle_enter(void); void lift_hle_leave(void); unsigned fixture_depth(void);
void me1_time_yield(uint64_t a){(void)a;}
void _shim_unresolved_stub(void){}
const Me1Import me1_import_map[]={{0x1000,0,0,0,"x","x","scePthreadGetthreadid","_shim_unresolved_stub"}};
const size_t me1_import_map_count=1;
const Me1Import *me1_import_by_entry(uint64_t s){return s==0x1000?me1_import_map:0;}
const char *me1_name_for(uint64_t s){return s==0x1000?"scePthreadGetthreadid":0;}
const char *me1_name_for_nid(const char *n){return "scePthreadGetthreadid";}
typedef struct{uint64_t vaddr;uint32_t type;void(*fn)(void);const char*name;} import_slot;
const import_slot import_slots[]={{0x1000,0,_shim_unresolved_stub,"scePthreadGetthreadid"}}; const unsigned import_slots_len=1;
typedef struct{const char*name;void*fn;} shim_entry;
const shim_entry shim_table[]={{"scePthreadGetthreadid",_shim_unresolved_stub}}; const unsigned shim_table_len=1;
typedef struct{uint64_t vaddr;const char*name;} obj_slot;
const obj_slot me1_object_slots[1]={0};const unsigned me1_object_slot_count=0;
uint64_t me1_identity_for(uint64_t a){return a;}
int me1_apply_function_imports(uint8_t*g,size_t n){return 0;}
void lift_trace(const char*k,const char*n,uint64_t a,uint64_t b){}
void lift_trace_hle(const char*n,uint64_t s,const uint64_t*a,uint64_t r){}
void lift_stub_hit(const char*n){abort();}
uint64_t test_enter_trampoline(uint8_t*,uint64_t,uint64_t,uint64_t,uint64_t);
extern unsigned lift_fast_hle_enabled;
extern uintptr_t lift_fast_tbl[];
extern uint64_t lift_fast_plt_base,lift_fast_tbl_count;
extern uint64_t lift_fast_threadid(uint8_t*,uint64_t,uint64_t,uint64_t);

#include <assert.h>
#include <errno.h>
#include <sys/mman.h>
#include <pthread.h>
#include "guest_context.h"
extern unsigned lift_fast_hle_calls,lift_hle_calls,lift_fast_trace_left,lift_hle_limit,lift_fast_diag_block;
extern unsigned hle_guard_hits;
extern unsigned long long lift_tier2_counts[7];
extern int *lift_fast_heap_stats_ptr;
extern int lift_terminal_init(const char*,const char*,const char*);
extern void lift_terminal_record(const char*,const void*,size_t);
static unsigned locks,unlocks,tests,reentry_request,reentries;
extern uint64_t call_guest_cb(void*,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t);
extern void callback_memcmp(void);
int __real_pthread_mutex_lock(pthread_mutex_t*);
int __real_pthread_mutex_unlock(pthread_mutex_t*);
int __wrap_pthread_mutex_lock(pthread_mutex_t *m){locks++;if(reentry_request){reentry_request=0;assert(fixture_depth()==1);lift_fast_hle_enabled=1;assert(call_guest_cb(callback_memcmp,(uintptr_t)guest,0x777,0x900,0x40,0x50,1)==(uint64_t)(0x100+me1_current_slot()));lift_fast_hle_enabled=0;reentries++;assert(fixture_depth()==1);}return __real_pthread_mutex_lock(m);}
int __wrap_pthread_mutex_unlock(pthread_mutex_t *m){unlocks++;return __real_pthread_mutex_unlock(m);}

#include "lifecycle.c"
extern uint64_t lift_fast_threadid(uint8_t*,uint64_t,uint64_t,uint64_t);
static pthread_mutex_t banklock=PTHREAD_MUTEX_INITIALIZER;
static pthread_barrier_t owners;
static unsigned count;
static void check(unsigned mode){
 lift_fast_hle_enabled=mode;lift_fast_trace_left=0;
 unsigned f=lift_fast_hle_calls,sl=lift_hle_calls,l=locks,u=unlocks;unsigned long long tc=lift_tier2_counts[0];
 uint8_t before[4096];memcpy(before,guest,4096);uint64_t want=(uint64_t)(0x100+me1_current_slot());
 for(unsigned k=0;k<4;k++){
 uint64_t r=test_enter_trampoline(guest,0x1000,k?UINT64_MAX:0,k?0xe0000000:77,UINT64_MAX);
 assert(r==want);assert(!memcmp(before,guest,4096));count++;
 }
 assert(lift_fast_hle_calls==f+4*mode && lift_hle_calls==sl+4*!mode);
 assert(locks==l+4*!mode && unlocks==u+4*!mode);assert(lift_tier2_counts[0]==tc+4*mode);
 for(unsigned j=1;j<7;j++)assert(!lift_tier2_counts[j]);assert(!fixture_depth());
}
static void pair(void){check(0);check(1);}
static void *worker(void *arg){int slot=(int)(uintptr_t)arg;assert(me1_current_slot()==-1);assert(!me1_threads_bind_current(slot));assert(me1_current_slot()==slot);assert(me1_threads_bind_current(slot)==-1);
 pthread_barrier_wait(&owners);pthread_mutex_lock(&banklock);pair();assert(me1_terminal_generation()==1);me1_threads_complete_current(0x55);assert(me1_current_slot()==-1 && !lift_guest_context_current());pthread_mutex_unlock(&banklock);return NULL;}
int main(int argc,char**argv){assert(argc==2 && lift_terminal_init(argv[1],"T1836","threadid"));guest=calloc(1,4096);assert(guest);lift_fast_plt_base=0x1000;lift_fast_tbl_count=1;lift_fast_tbl[0]=(uintptr_t)lift_fast_threadid|1;
 me1_threads_activate_main();assert(me1_current_slot()==-1);pair();
 for(int j=0;j<3;j++){int slot=(int[]){0,18,47}[j];fixture_prepare(slot);assert(!me1_threads_bind_current(slot));assert(me1_current_slot()==slot);assert(me1_threads_bind_current(1)==-1);pair();
 lift_hle_enter();assert(me1_threads_bind_current(1)==-1);lift_hle_leave();me1_threads_complete_current(0x77);assert(me1_current_slot()==-1 && !lift_guest_context_current());assert(g_threads[slot].result==0x77);assert(me1_threads_bind_current(slot)==-1);}
 fixture_prepare(18);assert(!me1_threads_bind_current(18));assert(me1_terminal_generation()==2);pair();me1_threads_complete_current(9);
 me1_threads_activate_main();for(unsigned mode=0;mode<2;mode++){lift_fast_hle_enabled=mode;assert(call_guest_cb(callback_memcmp,(uintptr_t)guest,0x777,0x800,0,UINT64_MAX,77)==0xff);}
 lift_fast_hle_enabled=0;reentry_request=1;assert(test_enter_trampoline(guest,0x1000,0,0,0)==0xff);assert(reentries==1 && !fixture_depth());
 int stats=0;lift_fast_heap_stats_ptr=&stats;
 for(unsigned g=0;g<5;g++){lift_fast_hle_enabled=1;lift_fast_trace_left=lift_hle_limit=lift_fast_diag_block=stats=0;
 if(g==0)lift_fast_hle_enabled=0;if(g==1)lift_fast_trace_left=1;if(g==2)lift_hle_limit=UINT32_MAX;if(g==3)lift_fast_diag_block=1;if(g==4)stats=1;
 unsigned f=lift_fast_hle_calls,sl=lift_hle_calls;assert(test_enter_trampoline(guest,0x1000,0,0,0)==0xff);assert(lift_fast_hle_calls==f && lift_hle_calls==sl+1);}
 lift_fast_trace_left=lift_hle_limit=lift_fast_diag_block=stats=0;
 fixture_prepare(1);fixture_prepare(2);pthread_barrier_init(&owners,0,3);pthread_t a,b;assert(!pthread_create(&a,0,worker,(void*)1));assert(!pthread_create(&b,0,worker,(void*)2));pthread_barrier_wait(&owners);pthread_mutex_lock(&banklock);assert(me1_current_slot()==-1);pair();pthread_mutex_unlock(&banklock);pthread_join(a,0);pthread_join(b,0);
 printf("THREADID_PARTIAL_PASS calls=%u principal255 workers256/274/303 bind_complete_rebind generation2 simultaneous_TLS_owners3 callbacks2 nested1 gates5 ABI_probe\n",count);return 0;}
